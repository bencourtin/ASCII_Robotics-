"""Efectos del disparo: retroceso del brazo, fogonazo, proyectil y chispas."""
import math
import numpy as np

import geometria as geo

VELOCIDAD_PROYECTIL = 14.0
ALCANCE = 8.0                  # más lejos podría quedar detrás de la cámara
ENFRIAMIENTO = 0.35            # segundos mínimos entre disparos
DURACION_FOGONAZO = 0.15
VIDA_CHISPAS = 0.5
GRAVEDAD = np.array([[0.0], [-6.0], [0.0]])
RETROCESO_X = 0.22             # cuánto se va el brazo hacia atrás
RETROCESO_ANGULO = math.radians(4)   # cuánto se levanta la boca


def base_ortogonal(d):
    aux = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(d, aux)
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(d, e1)


class Disparos:
    def __init__(self):
        self.rng = np.random.default_rng()
        self.t_ultimo = -10.0
        self.proyectiles = []   # (origen, dirección, momento)
        self.rafagas = []       # chispas: (posición inicial, velocidades, momento)

    # ---------- Tiempos ----------
    def puede_disparar(self, t):
        return t - self.t_ultimo >= ENFRIAMIENTO

    def retroceso(self, t):
        """0 en reposo, 1 en el golpe máximo. Golpe rápido y regreso suave."""
        tau = t - self.t_ultimo
        if tau < 0 or tau > 1.5:
            return 0.0
        return tau / 0.03 if tau < 0.03 else math.exp(-(tau - 0.03) / 0.15)

    def destello(self, t):
        tau = t - self.t_ultimo
        return math.exp(-tau / 0.05) if 0 <= tau < DURACION_FOGONAZO else 0.0

    # ---------- Retroceso ----------
    def _mover(self, P, r):
        """Lleva el brazo hacia atrás y lo gira levantando la boca, con pivote en el codo."""
        th = RETROCESO_ANGULO * r
        c, s = math.cos(th), math.sin(th)
        px = geo.X_CODO + geo.DESPLAZAMIENTO_X
        x, y = P[0] - px, P[1].copy()
        P[0] = px + x * c - y * s - RETROCESO_X * r
        P[1] = x * s + y * c

    def aplicar_retroceso(self, P, N, r):
        self._mover(P, r)
        th = RETROCESO_ANGULO * r
        c, s = math.cos(th), math.sin(th)
        nx, ny = N[0].copy(), N[1].copy()
        N[0] = nx * c - ny * s
        N[1] = nx * s + ny * c

    def boca(self, a_canon, r):
        """Posición y dirección actuales de la boca del cañón."""
        x, y, th = geo.pose_canon(a_canon)
        punta = geo.ubicar(np.array([[geo.LARGO_TUBO + 0.02], [0.0], [0.0]]), x, y, th)
        punta[0] += geo.DESPLAZAMIENTO_X
        d = geo.rot_z(th)[:, :1].copy()
        if r > 0:
            self._mover(punta, r)
            d = geo.rot_z(RETROCESO_ANGULO * r) @ d
        return punta[:, 0], d[:, 0]

    # ---------- Disparo ----------
    def disparar(self, t, boca, d):
        self.t_ultimo = t
        self.proyectiles.append((boca.copy(), d.copy(), t))
        n = 40
        dirs = d[:, None] + self.rng.normal(0, 0.45, (3, n))
        dirs /= np.linalg.norm(dirs, axis=0)
        self.rafagas.append((boca[:, None].copy(), dirs * self.rng.uniform(2.0, 6.0, n), t))

    def efectos(self, t, boca, d):
        """Puntos luminosos de este fotograma y su intensidad, o None si no hay nada."""
        P_lista, I_lista = [], []

        f = self.destello(t)
        if f > 0.02:
            P, I = self._fogonazo(boca, d, f)
            P_lista.append(P)
            I_lista.append(I)

        vivos = []
        for origen, dirp, t0 in self.proyectiles:
            recorrido = VELOCIDAD_PROYECTIL * (t - t0)
            if recorrido <= ALCANCE:
                vivos.append((origen, dirp, t0))
                P, I = self._proyectil(origen, dirp, recorrido)
                P_lista.append(P)
                I_lista.append(I)
        self.proyectiles = vivos

        vivas = []
        for pos0, vel, t0 in self.rafagas:
            tau = t - t0
            if tau <= VIDA_CHISPAS:
                vivas.append((pos0, vel, t0))
                P_lista.append(pos0 + vel * tau + 0.5 * GRAVEDAD * tau ** 2)
                I_lista.append(np.full(vel.shape[1], 0.9 * (1 - tau / VIDA_CHISPAS)))
        self.rafagas = vivas

        if not P_lista:
            return None
        return np.concatenate(P_lista, axis=1), np.concatenate(I_lista)

    def _fogonazo(self, boca, d, f):
        e1, e2 = base_ortogonal(d)

        # Cono de fuego hacia adelante
        n = 300
        largo = 0.7 * f
        s = self.rng.random(n) ** 1.5 * largo
        ang = self.rng.uniform(0, 2 * np.pi, n)
        radio = (0.06 + 0.5 * s) * np.sqrt(self.rng.random(n))
        P = boca[:, None] + d[:, None] * s + (e1[:, None] * np.cos(ang) + e2[:, None] * np.sin(ang)) * radio
        I = f * (1.0 - 0.6 * s / (largo + 1e-6))

        # Seis rayos en estrella alrededor de la boca
        k = np.repeat(np.arange(6), 20)
        a = k * np.pi / 3 + self.rng.uniform(-0.2, 0.2, 6)[k]
        u = np.tile(np.linspace(0, 1, 20), 6)
        Pr = (boca[:, None] + d[:, None] * (0.08 * u)
              + (e1[:, None] * np.cos(a) + e2[:, None] * np.sin(a)) * (0.35 * f * u))
        Ir = f * (1 - 0.7 * u)

        return np.concatenate([P, Pr], axis=1), np.concatenate([I, Ir])

    def _proyectil(self, origen, d, recorrido):
        pos = origen + d * recorrido
        e1, e2 = base_ortogonal(d)

        # Núcleo alargado
        n = 60
        s = self.rng.uniform(-0.12, 0.12, n)
        ang = self.rng.uniform(0, 2 * np.pi, n)
        r = 0.05 * np.sqrt(self.rng.random(n))
        nucleo = pos[:, None] + d[:, None] * s + (e1[:, None] * np.cos(ang) + e2[:, None] * np.sin(ang)) * r
        In = 0.9 + 0.1 * self.rng.random(n)

        # Estela que se apaga hacia atrás
        m = 80
        s2 = self.rng.random(m) * min(1.2, recorrido)
        ang2 = self.rng.uniform(0, 2 * np.pi, m)
        r2 = 0.035 * np.sqrt(self.rng.random(m))
        estela = pos[:, None] - d[:, None] * s2 + (e1[:, None] * np.cos(ang2) + e2[:, None] * np.sin(ang2)) * r2
        Ie = 0.8 * (1 - s2 / 1.2) ** 1.5

        return np.concatenate([nucleo, estela], axis=1), np.concatenate([In, Ie])