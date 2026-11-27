"""Antebrazo y mano derecha anatómicos en ASCII 3D (versión base, sin implantes).
Arrastrar: girar · Esc: salir"""
import math
import numpy as np
import pygame

COLUMNAS, FILAS = 130, 44
TAM_FUENTE = 12
CARACTERES = ".,-~:;=!*#$@"
FONDO = (0, 0, 0)
DISTANCIA = 9.0
COLOR_PIEL = [(35, 20, 15), (245, 205, 175)]
X_CODO = -3.2

partes = []  # (puntos, normales)

def agregar(P, N):
    partes.append((P.reshape(3, -1), N.reshape(3, -1)))


# ---------- Utilidades geométricas ----------
def normales_malla(P, ref):
    """Normales de una malla (3, nu, nv) cerrada en v, orientadas hacia afuera de ref."""
    du = np.gradient(P, axis=1)
    dv = (np.roll(P, -1, axis=2) - np.roll(P, 1, axis=2)) / 2
    N = np.cross(du, dv, axis=0)
    N /= np.linalg.norm(N, axis=0) + 1e-9
    signo = np.sign(np.sum(N * (P - ref), axis=0))
    signo[signo == 0] = 1
    return N * signo

def elipsoide(centro, radios, nu=12, nv=18):
    U, V = np.meshgrid(np.linspace(0, np.pi, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False))
    e = np.stack([np.sin(U) * np.cos(V), np.sin(U) * np.sin(V), np.cos(U)])
    r = np.array(radios, float)[:, None, None]
    N = e / r
    return np.array(centro, float)[:, None, None] + e * r, N / np.linalg.norm(N, axis=0)

def tubo(p0, p1, r0, r1, nu=16, nv=24):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a = p1 - p0
    largo = np.linalg.norm(a)
    a /= largo
    aux = np.array([0.0, 1.0, 0.0]) if abs(a[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(a, aux)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1)
    U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False))
    radial = np.cos(V)[None] * e1[:, None, None] + np.sin(V)[None] * e2[:, None, None]
    P = p0[:, None, None] + a[:, None, None] * (U * largo)[None] + (r0 + (r1 - r0) * U)[None] * radial
    return P, radial

def superelipsoide(centro, radios, e_vert, e_horiz, nu=40, nv=80):
    f = lambda w, e: np.sign(w) * np.abs(w) ** e
    U, V = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, nu),
                       np.linspace(-np.pi, np.pi, nv, endpoint=False), indexing="ij")
    a, b, c = radios
    P = np.stack([a * f(np.cos(U), e_vert) * f(np.cos(V), e_horiz),
                  b * f(np.sin(U), e_vert),
                  c * f(np.cos(U), e_vert) * f(np.sin(V), e_horiz)])
    P += np.array(centro, float)[:, None, None]
    ref = np.broadcast_to(np.array(centro, float)[:, None, None], P.shape)
    return P, normales_malla(P, ref)


# ---------- Antebrazo ----------
# V alrededor del brazo: 0 = lado del pulgar, π/2 = dorso (arriba),
# π = lado del meñique, 3π/2 = cara palmar (abajo)
def antebrazo(nu=120, nv=170):
    U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij")

    def bulto(uc, vc, amp, su, sv):
        dv = (V - vc + np.pi) % (2 * np.pi) - np.pi
        return amp * np.exp(-((U - uc) / su) ** 2 - (dv / sv) ** 2)

    def vena(trayecto, amp, grosor, centro_u, extension_u):
        dv = (V - trayecto + np.pi) % (2 * np.pi) - np.pi
        return amp * np.exp(-((U - centro_u) / extension_u) ** 2) * np.exp(-(dv / grosor) ** 2)

    # Perfil base: algo más grueso bajo el codo, estrechándose hacia una muñeca fina
    musculo = np.exp(-((U - 0.3) / 0.3) ** 2)
    cintura = np.exp(-((U - 1) / 0.12) ** 2)
    ancho = 0.58 + 0.12 * (1 - U) ** 1.5 + 0.14 * musculo - 0.12 * cintura
    alto = 0.38 + 0.14 * (1 - U) ** 1.3 + 0.18 * musculo - 0.07 * cintura

    m = np.ones_like(U)
    m += bulto(0.25, 0.5, 0.08, 0.22, 0.55)    # braquiorradial
    m += bulto(0.35, 1.9, 0.06, 0.25, 0.45)    # extensores
    m += bulto(0.32, 4.4, 0.07, 0.28, 0.70)    # flexores
    m += bulto(0.55, 2.7, -0.05, 0.45, 0.12)   # surco del cúbito
    for vc in (1.2, 1.45, 1.7, 1.95):          # tendones en el dorso de la muñeca
        m += bulto(0.88, vc, 0.035, 0.12, 0.06)
    m += vena(0.75 + 0.25 * np.sin(U * 6), 0.035, 0.08, 0.6, 0.35)
    m += vena(1.35 + 0.20 * np.sin(U * 5 + 2), 0.03, 0.07, 0.75, 0.25)

    X = X_CODO * (1 - U)
    P = np.stack([X, alto * m * np.sin(V), ancho * m * np.cos(V)])
    agregar(P, normales_malla(P, np.stack([X, 0 * X, 0 * X])))

    # Tapa plana en el codo
    anillo = P[:, 0, :]
    c = np.array([X_CODO, 0.0, 0.0])
    R = np.linspace(0, 1, 14)
    Pt = c[:, None, None] + R[None, :, None] * (anillo - c[:, None])[:, None, :]
    agregar(Pt, np.broadcast_to(np.array([-1.0, 0, 0])[:, None, None], Pt.shape))


# ---------- Mano derecha (palma hacia abajo, pulgar hacia +z) ----------
def cadena(base, segmentos):
    """segmentos: lista de (dirección, largo, radio_inicio, radio_fin)."""
    p = np.array(base, float)
    for direccion, largo, r0, r1 in segmentos:
        d = np.array(direccion, float)
        d /= np.linalg.norm(d)
        q = p + d * largo
        agregar(*tubo(p, q, r0, r1))
        agregar(*elipsoide(p, (r0, r0, r0)))
        p = q
    agregar(*elipsoide(p, (r1, r1, r1)))

def dedo(base, largos, radios, flexiones, apertura):
    psi, phi = math.radians(apertura), 0.0
    segmentos = []
    for largo, (r0, r1), flex in zip(largos, radios, flexiones):
        phi += math.radians(flex)
        segmentos.append(((math.cos(phi) * math.cos(psi), -math.sin(phi), math.cos(phi) * math.sin(psi)),
                          largo, r0, r1))
    cadena(base, segmentos)

def mano():
    # Palma: angosta en la muñeca y ancha en los nudillos
    P, _ = superelipsoide((0.66, 0.0, 0.03), (0.68, 0.27, 0.66), 0.8, 0.5)
    t = np.clip((P[0] + 0.02) / 0.9, 0, 1)
    P[2] = 0.03 + (P[2] - 0.03) * (0.72 + 0.28 * t)
    agregar(P, normales_malla(P, np.broadcast_to(np.array([0.66, 0.0, 0.03])[:, None, None], P.shape)))
    agregar(*elipsoide((0.55, -0.10, 0.40), (0.38, 0.19, 0.26)))   # base del pulgar
    agregar(*elipsoide((0.62, -0.08, -0.44), (0.40, 0.15, 0.16)))  # borde del meñique

    dedos = [  # base, largos de falanges, radios, flexión por articulación, apertura
        ((1.25, 0.02, 0.45), (0.55, 0.33, 0.25), ((0.135, 0.125), (0.122, 0.110), (0.108, 0.090)), (12, 22, 14), 6),
        ((1.28, 0.02, 0.15), (0.60, 0.38, 0.27), ((0.140, 0.130), (0.127, 0.115), (0.112, 0.093)), (14, 24, 15), 1),
        ((1.25, 0.02, -0.15), (0.56, 0.35, 0.26), ((0.132, 0.122), (0.120, 0.108), (0.105, 0.088)), (16, 26, 16), -4),
        ((1.15, 0.00, -0.42), (0.43, 0.27, 0.22), ((0.115, 0.105), (0.102, 0.092), (0.090, 0.076)), (20, 28, 18), -11),
    ]
    for base, largos, radios, flexiones, apertura in dedos:
        agregar(*elipsoide((base[0], 0.13, base[2]), (0.17, 0.15, 0.13)))  # nudillo
        dedo(base, largos, radios, flexiones, apertura)

    cadena((0.55, -0.12, 0.62), [
        ((0.65, -0.25, 0.50), 0.50, 0.160, 0.150),
        ((0.85, -0.35, 0.25), 0.38, 0.150, 0.140),
        ((0.90, -0.40, 0.00), 0.30, 0.135, 0.110),
    ])


# ---------- Programa ----------
def main():
    antebrazo()
    mano()
    P0 = np.concatenate([p[0] for p in partes], axis=1)
    N0 = np.concatenate([p[1] for p in partes], axis=1)
    P0[0] += 0.33  # centrar el conjunto

    pygame.init()
    fuente = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew,monospace", TAM_FUENTE)
    ancho_c, alto_c = fuente.size("@")
    proporcion = alto_c / ancho_c
    pantalla = pygame.display.set_mode((COLUMNAS * ancho_c, FILAS * alto_c))
    pygame.display.set_caption("Antebrazo ASCII  (arrastra para girar)")
    reloj = pygame.time.Clock()

    NC = len(CARACTERES)
    a, b = COLOR_PIEL
    glifos = [fuente.render(c, True, tuple(int(a[k] + (b[k] - a[k]) * i / (NC - 1)) for k in range(3)))
              for i, c in enumerate(CARACTERES)]

    K = COLUMNAS * 0.42 * DISTANCIA / 3.1
    luz = np.array([-0.5, 0.7, -0.6])
    luz /= np.linalg.norm(luz)

    angulo, inclinacion = 0.0, -0.35
    arrastrando = False
    corriendo = True

    while corriendo:
        dt = reloj.tick(60) / 1000

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            elif evento.type == pygame.KEYDOWN and evento.key in (pygame.K_ESCAPE, pygame.K_q):
                corriendo = False
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                arrastrando = True
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                arrastrando = False
            elif evento.type == pygame.MOUSEMOTION and arrastrando:
                angulo += evento.rel[0] * 0.01
                inclinacion = max(-1.5, min(1.5, inclinacion + evento.rel[1] * 0.01))

        if not arrastrando:
            angulo += dt * 0.6

        # Rotación de cámara
        ca, sa = math.cos(angulo), math.sin(angulo)
        ci, si = math.cos(inclinacion), math.sin(inclinacion)
        rot = np.array([[1, 0, 0], [0, ci, -si], [0, si, ci]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
        Pv, Nv = rot @ P0, rot @ N0

        # Iluminación
        atras = Nv[2] > 0
        Nv[:, atras] *= -1
        lum = np.clip(luz @ Nv, 0, None) * 0.8 + 0.12
        lum[atras] *= 0.55
        niveles = (np.clip(lum, 0, 0.999) * NC).astype(int)

        # Proyección y z-buffer
        z = Pv[2] + DISTANCIA
        sx = (COLUMNAS / 2 + K * Pv[0] / z).astype(int)
        sy = (FILAS / 2 - K * Pv[1] / z / proporcion).astype(int)
        ok = (sx >= 0) & (sx < COLUMNAS) & (sy >= 0) & (sy < FILAS)
        celdas = sy[ok] * COLUMNAS + sx[ok]
        orden = np.argsort(-z[ok])           # de lejos a cerca: lo cercano se escribe al final
        buffer = np.full(COLUMNAS * FILAS, -1)
        buffer[celdas[orden]] = niveles[ok][orden]

        # Dibujar
        pantalla.fill(FONDO)
        visibles = np.flatnonzero(buffer >= 0)
        for c, n in zip(visibles.tolist(), buffer[visibles].tolist()):
            pantalla.blit(glifos[n], ((c % COLUMNAS) * ancho_c, (c // COLUMNAS) * alto_c))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()