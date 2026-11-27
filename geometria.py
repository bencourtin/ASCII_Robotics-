"""Geometría del brazo: antebrazo con trampilla, mano articulada con circuitos, cañón y mecánica interna."""
import math
import numpy as np

# Materiales (sus colores están en render.py)
PIEL, METAL, ROJO, BRILLO, CIRCUITO = range(5)
# Tipos de luz propia
SIN_LUZ, LUZ_CAVIDAD, LUZ_BOCA = range(3)

X_CODO = -3.2
U0, U1 = 0.42, 0.95                 # extensión de la trampilla (0 = codo, 1 = muñeca)
DV = 0.6                            # medio ancho angular de la trampilla
RHO_PISO = 0.45                     # profundidad del piso de la cavidad
ANGULO_PUERTAS = math.radians(105)
LARGO_TUBO, R_TUBO = 1.5, 0.11
ANCLAS = np.array([[0.3 * LARGO_TUBO, 0.8 * LARGO_TUBO], [-R_TUBO, -R_TUBO], [0.0, 0.0]])
DESPLAZAMIENTO_X = 0.33             # centra el conjunto en pantalla

# Mecánica interna de la cavidad
TREN_ENGRANAJES = [(-1.600, 0.070, 1), (-1.485, 0.045, -1), (-1.380, 0.060, 1)]  # (x, radio, sentido)
Y_ENGRANAJES, Z_ENGRANAJES = 0.355, 0.22
X_BASE_CABLES = -1.80
CABLES = [(-0.05, METAL, 0.55), (0.0, ROJO, 1.0), (0.05, CIRCUITO, 0.9)]       # (z, material, detalle)

# Mano: base, largos de falanges, radios, flexión relajada, flexión en puño, apertura
DEDOS = [
    ((1.25, 0.02, 0.45), (0.55, 0.33, 0.25), ((0.135, 0.125), (0.122, 0.110), (0.108, 0.090)), (12, 22, 14), (80, 95, 60), 6),
    ((1.28, 0.02, 0.15), (0.60, 0.38, 0.27), ((0.140, 0.130), (0.127, 0.115), (0.112, 0.093)), (14, 24, 15), (82, 98, 62), 1),
    ((1.25, 0.02, -0.15), (0.56, 0.35, 0.26), ((0.132, 0.122), (0.120, 0.108), (0.105, 0.088)), (16, 26, 16), (85, 100, 62), -4),
    ((1.15, 0.00, -0.42), (0.43, 0.27, 0.22), ((0.115, 0.105), (0.102, 0.092), (0.090, 0.076)), (20, 28, 18), (88, 100, 60), -11),
]
PULGAR_BASE = (0.55, -0.12, 0.62)
PULGAR = [  # dirección relajada, dirección en puño, largo, radio inicio, radio fin
    ((0.65, -0.25, 0.50), (0.60, -0.75, 0.00), 0.50, 0.160, 0.150),
    ((0.85, -0.35, 0.25), (0.35, -0.60, -0.70), 0.38, 0.150, 0.140),
    ((0.90, -0.40, 0.00), (0.00, -0.30, -0.95), 0.30, 0.135, 0.110),
]
DORSO_PULGAR = ((0.0, 0.75, 0.66), (0.6, -0.8, 0.0))   # hacia dónde mira la uña: relajado, en puño


# ---------- Utilidades ----------
def suave(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def lerp(a, b, t):
    return a + (b - a) * t

def unitario(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)

def rot_z(th):
    c, s = math.cos(th), math.sin(th)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def _vec(x, n):
    return np.full(n, x) if np.ndim(x) == 0 else np.asarray(x).reshape(-1)

def juntar(items):
    return tuple(np.concatenate([it[i] for it in items], axis=-1) for i in range(5))

class Partes:
    """Acumula piezas como (puntos, normales, material, detalle, luz propia)."""
    def __init__(self):
        self.items = []

    def agregar(self, P, N, mat=PIEL, det=1.0, emi=SIN_LUZ):
        P = np.asarray(P, float).reshape(3, -1)
        n = P.shape[1]
        self.items.append((P, np.asarray(N, float).reshape(3, -1), _vec(mat, n).astype(int),
                           _vec(det, n).astype(float), _vec(emi, n).astype(int)))

    def juntar(self):
        return juntar(self.items)


# ---------- Primitivas ----------
def normales_malla(P, ref):
    """Malla (3, nu, nv) cerrada en v; normales hacia afuera de ref."""
    du = np.gradient(P, axis=1)
    dv = (np.roll(P, -1, axis=2) - np.roll(P, 1, axis=2)) / 2
    N = np.cross(du, dv, axis=0)
    N /= np.linalg.norm(N, axis=0) + 1e-9
    signo = np.sign(np.sum(N * (P - ref), axis=0))
    signo[signo == 0] = 1
    return N * signo

def normales_parche(P, objetivo):
    """Malla abierta (3, nu, nv); normales apuntando hacia 'objetivo'."""
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=2), axis=0)
    N /= np.linalg.norm(N, axis=0) + 1e-9
    signo = np.sign(np.sum(N * (objetivo - P), axis=0))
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

def disco_x(x, radio, normal, nr=8, nt=36):
    R, T = np.meshgrid(np.linspace(0, radio, nr), np.linspace(0, 2 * np.pi, nt, endpoint=False))
    P = np.stack([np.full_like(R, x), R * np.cos(T), R * np.sin(T)])
    N = np.zeros_like(P)
    N[0] = normal
    return P, N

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

def engranaje_local(radio, grosor=0.03):
    """Engranaje centrado en el origen con eje en z: caras caladas, dientes y eje."""
    piezas = Partes()
    dientes = max(6, int(round(radio * 120)))
    theta = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    borde = radio * np.where(np.sin(theta * dientes) > 0, 1.0, 0.82)

    T, Q = np.meshgrid(theta, np.linspace(0.2, 1.0, 7))
    R = Q * borde
    ventana = (Q > 0.38) & (Q < 0.72) & (np.sin(3 * T) > 0.35)
    for zf, nz in ((grosor / 2, 1.0), (-grosor / 2, -1.0)):
        P = np.stack([R * np.cos(T), R * np.sin(T), np.full_like(R, zf)])[:, ~ventana]
        N = np.zeros_like(P)
        N[2] = nz
        piezas.agregar(P, N, METAL, 0.9)

    Tc, Zc = np.meshgrid(theta, np.linspace(-grosor / 2, grosor / 2, 3))
    Rc = np.broadcast_to(borde, Tc.shape)
    P = np.stack([Rc * np.cos(Tc), Rc * np.sin(Tc), Zc])
    N = np.stack([np.cos(Tc), np.sin(Tc), np.zeros_like(Tc)])
    piezas.agregar(P, N, METAL, 0.75)

    piezas.agregar(*tubo((0, 0, -0.04), (0, 0, 0.04), radio * 0.2, radio * 0.2, 4, 10), METAL)
    P, N, _, det, _ = piezas.juntar()
    return P, N, det

def cable(A, B, cA, cB, radio, n=28, m=8):
    """Tubo flexible a lo largo de una curva de Bézier de A a B (cA y cB le dan la curvatura)."""
    s = np.linspace(0, 1, n)[:, None]
    C = (1 - s) ** 3 * A + 3 * (1 - s) ** 2 * s * cA + 3 * (1 - s) * s ** 2 * cB + s ** 3 * B
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    e1 = np.cross(T, np.array([0.0, 0.0, 1.0]))
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-9
    e2 = np.cross(T, e1)
    ang = np.linspace(0, 2 * np.pi, m, endpoint=False)
    radial = np.cos(ang)[None, :, None] * e1[:, None, :] + np.sin(ang)[None, :, None] * e2[:, None, :]
    P = C[:, None, :] + radio * radial
    return P.reshape(-1, 3).T, radial.reshape(-1, 3).T


# ---------- Antebrazo ----------
# V: 0 = lado del pulgar, π/2 = dorso, π = lado del meñique, 3π/2 = cara palmar
def _bulto(U, V, uc, vc, amp, su, sv):
    dv = (V - vc + np.pi) % (2 * np.pi) - np.pi
    return amp * np.exp(-((U - uc) / su) ** 2 - (dv / sv) ** 2)

def _vena(U, V, trayecto, amp, grosor, cu, eu):
    dv = (V - trayecto + np.pi) % (2 * np.pi) - np.pi
    return amp * np.exp(-((U - cu) / eu) ** 2) * np.exp(-(dv / grosor) ** 2)

def seccion(U, V):
    U, V = np.asarray(U, float), np.asarray(V, float)
    musculo = np.exp(-((U - 0.3) / 0.3) ** 2)
    cintura = np.exp(-((U - 1) / 0.12) ** 2)
    ancho = 0.58 + 0.12 * (1 - U) ** 1.5 + 0.14 * musculo - 0.12 * cintura
    alto = 0.38 + 0.14 * (1 - U) ** 1.3 + 0.18 * musculo - 0.07 * cintura

    m = 1.0
    m = m + _bulto(U, V, 0.25, 0.5, 0.08, 0.22, 0.55)     # braquiorradial
    m = m + _bulto(U, V, 0.35, 1.9, 0.06, 0.25, 0.45)     # extensores
    m = m + _bulto(U, V, 0.32, 4.4, 0.07, 0.28, 0.70)     # flexores
    m = m + _bulto(U, V, 0.55, 2.7, -0.05, 0.45, 0.12)    # surco del cúbito
    for vc in (1.2, 1.45, 1.7, 1.95):                     # tendones del dorso
        m = m + _bulto(U, V, 0.88, vc, 0.035, 0.12, 0.06)
    m = m + _vena(U, V, 0.75 + 0.25 * np.sin(U * 6), 0.035, 0.08, 0.6, 0.35)
    m = m + _vena(U, V, 1.35 + 0.20 * np.sin(U * 5 + 2), 0.03, 0.07, 0.75, 0.25)

    return X_CODO * (1 - U), alto * m * np.sin(V), ancho * m * np.cos(V)

def campo_tension(U, V):
    """Cuánto se hincha cada zona del antebrazo al apretar el puño."""
    t = _bulto(U, V, 0.32, 4.4, 0.06, 0.28, 0.70)          # flexores
    t = t + _bulto(U, V, 0.25, 0.5, 0.05, 0.22, 0.55)      # braquiorradial
    for vc in (4.45, 4.7, 4.95):                           # tendones de la cara palmar
        t = t + _bulto(U, V, 0.85, vc, 0.03, 0.14, 0.05)
    t = t + _vena(U, V, 0.75 + 0.25 * np.sin(U * 6), 0.025, 0.08, 0.6, 0.35)
    # No mover el borde de la trampilla, para que calce con las compuertas
    lejos = np.clip((np.abs(V - np.pi / 2) - DV) / 0.3, 0, 1)
    en_tramo = (U > U0 - 0.05) & (U < U1 + 0.05)
    return t * np.where(en_tramo, lejos, 1.0)

def antebrazo(nu=120, nv=170):
    """Devuelve la piel (sin la trampilla), su desplazamiento por tensión y las compuertas."""
    U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij")
    X, Y, Z = seccion(U, V)
    P = np.stack([X, Y, Z])
    N = normales_malla(P, np.stack([X, 0 * X, 0 * X]))
    desplazamiento = N * (campo_tension(U, V) * np.hypot(Y, Z))[None]

    # Región de la trampilla y sus costuras
    trampilla = (U >= U0) & (U <= U1) & (np.abs(V - np.pi / 2) <= DV)
    fuera = np.zeros_like(trampilla)
    dentro = np.zeros_like(trampilla)
    for eje in (0, 1):
        for paso in (1, -1):
            r = np.roll(trampilla, paso, axis=eje)
            fuera |= ~r
            dentro |= r
    borde = (trampilla & fuera) | (~trampilla & dentro)
    centro = trampilla & (np.abs(V - np.pi / 2) < (2 * np.pi / nv) * 0.55)
    det = np.where(borde | centro, 0.3, 1.0)

    piel = Partes()
    piel.agregar(P[:, ~trampilla], N[:, ~trampilla], PIEL, det[~trampilla])

    # Compuertas: piel por fuera, forro metálico por dentro, bisagra en su borde exterior
    puertas = []
    for lado, v_bisagra, signo in ((V < np.pi / 2, np.pi / 2 - DV, -1.0),
                                   (V >= np.pi / 2, np.pi / 2 + DV, 1.0)):
        mask = trampilla & lado
        k = int(mask.sum())
        _, hy, hz = seccion(U[mask], np.full(k, v_bisagra))
        Pe, Ne = P[:, mask], N[:, mask]
        Pi = np.stack([Pe[0], Pe[1] * 0.94, Pe[2] * 0.94])
        puertas.append({
            "P": np.concatenate([Pe, Pi], axis=1),
            "N": np.concatenate([Ne, -Ne], axis=1),
            "mat": np.concatenate([np.full(k, PIEL), np.full(k, METAL)]),
            "det": np.concatenate([det[mask], np.full(k, 0.85)]),
            "emi": np.zeros(2 * k, dtype=int),
            "hy": np.tile(hy, 2), "hz": np.tile(hz, 2), "signo": signo,
        })
    return piel.juntar(), desplazamiento[:, ~trampilla], puertas

def cavidad(partes):
    def parche(Ug, Vg, Rg, mat, det=1.0, emi=SIN_LUZ):
        X, Y, Z = seccion(Ug, Vg)
        P = np.stack([X, Y * Rg, Z * Rg])
        Uc = np.clip(Ug, U0 + 0.03, U1 - 0.03)
        Xc, Yc, Zc = seccion(Uc, np.full_like(Uc, np.pi / 2))
        objetivo = np.stack([Xc, Yc * 0.75, Zc * 0.75])
        partes.agregar(P, normales_parche(P, objetivo), mat, det, emi)

    v_min, v_max = np.pi / 2 - DV, np.pi / 2 + DV

    Ug, Vg = np.meshgrid(np.linspace(U0, U1, 70), np.linspace(v_min, v_max, 34), indexing="ij")
    franja = np.sin(seccion(Ug, Vg)[0] * 22) > 0.75
    parche(Ug, Vg, np.full_like(Ug, RHO_PISO),
           np.where(franja, ROJO, METAL), 1.0, np.where(franja, LUZ_CAVIDAD, SIN_LUZ))

    for v0 in (v_min, v_max):
        Ug, Rg = np.meshgrid(np.linspace(U0, U1, 70), np.linspace(RHO_PISO, 0.99, 10), indexing="ij")
        parche(Ug, np.full_like(Ug, v0), Rg, METAL, 0.8)
    for u0 in (U0, U1):
        Vg, Rg = np.meshgrid(np.linspace(v_min, v_max, 34), np.linspace(RHO_PISO, 0.99, 10), indexing="ij")
        parche(np.full_like(Vg, u0), Vg, Rg, METAL, 0.8)


# ---------- Mano derecha y circuitos ----------
def cadena(partes, circuitos, base, segmentos, dorso=None):
    """Dedo como cadena de falanges. Si se da 'dorso', dibuja circuitos encima."""
    p = np.array(base, float)
    largo_total = sum(s[1] for s in segmentos)
    recorrido = 0.0
    for direccion, largo, r0, r1 in segmentos:
        d = unitario(direccion)
        q = p + d * largo
        partes.agregar(*tubo(p, q, r0, r1))
        partes.agregar(*elipsoide(p, (r0, r0, r0)))

        if dorso is not None:
            arriba = np.array(dorso, float)
            arriba -= np.dot(arriba, d) * d
            if np.linalg.norm(arriba) < 1e-3:
                arriba = np.cross(d, [0.0, 0.0, 1.0])
            arriba /= np.linalg.norm(arriba)
            lado = np.cross(d, arriba)
            u = np.linspace(0.15, 0.85, 30)
            for ang in (-0.12, 0.0, 0.12):
                radial = math.cos(ang) * arriba + math.sin(ang) * lado
                pts = p[:, None] + d[:, None] * (u * largo) + (r0 + (r1 - r0) * u + 0.012) * radial[:, None]
                circuitos.append((pts, largo_total - (recorrido + u * largo), np.ones(u.size)))
            nodo, _ = elipsoide(p + arriba * (r0 + 0.01), (0.035, 0.035, 0.035), 6, 8)
            nodo = nodo.reshape(3, -1)
            circuitos.append((nodo, np.full(nodo.shape[1], largo_total - recorrido), np.ones(nodo.shape[1])))

        recorrido += largo
        p = q
    partes.agregar(*elipsoide(p, (r1, r1, r1)))
    return largo_total

def dedo(partes, circuitos, base, largos, radios, flexiones, apertura):
    psi, phi = math.radians(apertura), 0.0
    segmentos = []
    for largo, (r0, r1), flex in zip(largos, radios, flexiones):
        phi += math.radians(flex)
        segmentos.append(((math.cos(phi) * math.cos(psi), -math.sin(phi), math.cos(phi) * math.sin(psi)),
                          largo, r0, r1))
    return cadena(partes, circuitos, base, segmentos, dorso=(0.0, 1.0, 0.0))

def altura_palma(x, z):
    """Altura de la superficie superior de la palma en (x, z)."""
    t = np.clip((x + 0.02) / 0.9, 0, 1)
    z0 = (z - 0.03) / (0.72 + 0.28 * t)
    q = (np.abs((x - 0.66) / 0.68) ** 4 + np.abs(z0 / 0.66) ** 4) ** 0.625
    return 0.27 * np.clip(1 - q, 0, None) ** 0.4

def circuito_palma(circuitos, z_dedo, s_inicio):
    """Pista desde el nudillo hacia la muñeca, con quiebres a 45° y vías en cada quiebre."""
    z_bus = 0.32 * z_dedo + 0.01
    vertices = [(1.05, z_dedo), (0.78, z_dedo), (0.50, z_bus), (0.0, z_bus)]
    xs, zs, ss = [], [], []
    acumulado = s_inicio
    for i, ((ax, az), (bx, bz)) in enumerate(zip(vertices[:-1], vertices[1:])):
        dx, dz = bx - ax, bz - az
        largo = math.hypot(dx, dz)
        f = np.linspace(0, 1, max(2, int(largo / 0.008)), endpoint=False)
        px, pz = -dz / largo, dx / largo
        for off in (-0.012, 0.0, 0.012):
            xs.append(ax + dx * f + px * off)
            zs.append(az + dz * f + pz * off)
            ss.append(acumulado + f * largo)
        if i > 0:
            R, T = np.meshgrid(np.linspace(0, 0.03, 4), np.linspace(0, 2 * np.pi, 14, endpoint=False))
            xs.append((ax + R * np.cos(T)).ravel())
            zs.append((az + R * np.sin(T)).ravel())
            ss.append(np.full(R.size, acumulado))
        acumulado += largo
    x, z, s = (np.concatenate(v) for v in (xs, zs, ss))
    desvanecer = np.clip((x - 0.08) / 0.45, 0, 1)   # se apaga antes de la muñeca
    k = desvanecer > 0.05
    P = np.stack([x[k], altura_palma(x[k], z[k]) + 0.012, z[k]])
    circuitos.append((P, s[k], desvanecer[k]))

def mano_fija(partes, circuitos):
    """Partes de la mano que no se mueven: palma, relieves, nudillos y pistas del dorso."""
    P, _ = superelipsoide((0.66, 0.0, 0.03), (0.68, 0.27, 0.66), 0.8, 0.5)
    t = np.clip((P[0] + 0.02) / 0.9, 0, 1)
    P[2] = 0.03 + (P[2] - 0.03) * (0.72 + 0.28 * t)
    partes.agregar(P, normales_malla(P, np.broadcast_to(np.array([0.66, 0.0, 0.03])[:, None, None], P.shape)))
    partes.agregar(*elipsoide((0.55, -0.10, 0.40), (0.38, 0.19, 0.26)))   # base del pulgar
    partes.agregar(*elipsoide((0.62, -0.08, -0.44), (0.40, 0.15, 0.16)))  # borde del meñique

    for base, largos, *_ in DEDOS:
        partes.agregar(*elipsoide((base[0], 0.13, base[2]), (0.17, 0.15, 0.13)))  # nudillo
        circuito_palma(circuitos, base[2], sum(largos))

def dedos(a_mano):
    """Dedos y pulgar en la pose actual: 0 = relajada, 1 = puño cerrado."""
    partes, circuitos = Partes(), []
    for base, largos, radios, flex_relajada, flex_puno, apertura in DEDOS:
        flexiones = [lerp(a, b, a_mano) for a, b in zip(flex_relajada, flex_puno)]
        dedo(partes, circuitos, base, largos, radios, flexiones, lerp(apertura, apertura * 0.2, a_mano))

    segmentos = [(lerp(unitario(d_rel), unitario(d_puno), a_mano), largo, r0, r1)
                 for d_rel, d_puno, largo, r0, r1 in PULGAR]
    dorso = lerp(unitario(DORSO_PULGAR[0]), unitario(DORSO_PULGAR[1]), a_mano)
    cadena(partes, circuitos, PULGAR_BASE, segmentos, dorso=dorso)

    return (partes.juntar(),
            np.concatenate([c[0] for c in circuitos], axis=1),
            np.concatenate([c[1] for c in circuitos]),
            np.concatenate([c[2] for c in circuitos]))


# ---------- Cañón (coordenadas locales: eje a lo largo de +x) ----------
def canon(partes):
    P, N = tubo((0, 0, 0), (LARGO_TUBO, 0, 0), R_TUBO, R_TUBO, 45, 36)
    partes.agregar(P, N, METAL, np.where((P[0] % 0.3) < 0.035, 0.4, 1.0))
    partes.agregar(*tubo((LARGO_TUBO - 0.2, 0, 0), (LARGO_TUBO, 0, 0), 0.135, 0.135, 8, 40), METAL)
    partes.agregar(*disco_x(LARGO_TUBO, 0.135, 1.0), BRILLO, 1.0, LUZ_BOCA)
    partes.agregar(*elipsoide((0, 0, 0), (0.07, R_TUBO, R_TUBO)), METAL)

def pose_canon(a):
    """Primero sube, luego avanza hacia la palma. Devuelve (x, y, inclinación)."""
    subir, avanzar = suave(a * 2), suave(a * 2 - 1)
    return (lerp(-1.75, -1.50, avanzar), lerp(0.30, 0.78, subir),
            lerp(math.radians(-6), math.radians(-5), a))

def ubicar(P, x, y, th):
    return rot_z(th) @ P + np.array([[x], [y], [0.0]])

def girar_puerta(pu, angulo):
    th = pu["signo"] * angulo
    c, s = math.cos(th), math.sin(th)
    P, N = pu["P"].copy(), pu["N"].copy()
    dz, dy = P[2] - pu["hz"], P[1] - pu["hy"]
    P[2] = pu["hz"] + dz * c - dy * s
    P[1] = pu["hy"] + dz * s + dy * c
    nz, ny = N[2].copy(), N[1].copy()
    N[2] = nz * c - ny * s
    N[1] = nz * s + ny * c
    return P, N

def varillas(bases, anclas):
    """Pistones telescópicos entre el piso de la cavidad y el cañón."""
    v = Partes()
    for i in range(bases.shape[1]):
        base, punta = bases[:, i], anclas[:, i]
        d = punta - base
        largo = np.linalg.norm(d)
        if largo > 0.02:
            v.agregar(*tubo(base, base + d / largo * min(0.22, largo), 0.045, 0.045, 6, 12), METAL)
            v.agregar(*tubo(base, punta, 0.028, 0.028, 10, 12), METAL, 0.9)
        v.agregar(*elipsoide(punta, (0.045, 0.045, 0.045), 8, 10), METAL)
    return v.juntar()


# ---------- Mecánica de la cavidad ----------
def engranajes(modelo, giro):
    """Gira cada engranaje según su radio y sentido (los vecinos giran al revés)."""
    v = Partes()
    for e in modelo["engranajes"]:
        R = rot_z(giro * e["vel"])
        v.agregar(R @ e["P"] + e["centro"], R @ e["N"], METAL, e["det"])
    return v.juntar()

def cables(modelo, x, y, th, a_canon):
    """Cables desde el fondo de la cavidad hasta la parte trasera del cañón."""
    v = Partes()
    for (dz, mat, det), A in zip(CABLES, modelo["bases_cables"]):
        B = ubicar(np.array([[0.06], [-0.07], [dz]]), x, y, th)[:, 0]
        cA = A + np.array([0.3, 0.02, 0.0])
        cB = B + np.array([-0.1 - 0.25 * a_canon, -0.05 - 0.25 * a_canon, 0.0])
        v.agregar(*cable(A, B, cA, cB, 0.022), mat, det)
    return v.juntar()


# ---------- Modelo completo ----------
def construir():
    fijo, piezas_canon, circ_palma = Partes(), Partes(), []
    piel, tension, puertas = antebrazo()
    cavidad(fijo)
    mano_fija(fijo, circ_palma)
    canon(piezas_canon)

    lista_engranajes = []
    radio_ref = TREN_ENGRANAJES[0][1]
    for lado in (1.0, -1.0):
        for gx, radio, sentido in TREN_ENGRANAJES:
            P, N, det = engranaje_local(radio)
            lista_engranajes.append({
                "P": P, "N": N, "det": det,
                "centro": np.array([[gx], [Y_ENGRANAJES], [lado * Z_ENGRANAJES]]),
                "vel": sentido * radio_ref / radio,
            })

    u_cables = 1 - X_BASE_CABLES / X_CODO
    y_piso = seccion(u_cables, np.pi / 2)[1] * RHO_PISO + 0.01
    bases_cables = [np.array([X_BASE_CABLES, float(y_piso), dz]) for dz, _, _ in CABLES]

    # Circuitos: los de los dedos se recalculan en cada fotograma (siempre la misma cantidad),
    # los del dorso de la mano son fijos.
    _, _, s_dedos, f_dedos = dedos(0.0)
    P_palma = np.concatenate([c[0] for c in circ_palma], axis=1)
    circ_s = np.concatenate([s_dedos] + [c[1] for c in circ_palma])
    circ_f = np.concatenate([f_dedos] + [c[2] for c in circ_palma])
    n = circ_s.size

    return {
        "fijo": fijo.juntar(),
        "piel": piel,
        "tension": tension,
        "puertas": puertas,
        "canon": piezas_canon.juntar(),
        "circ_palma": P_palma,
        "circ_s": circ_s,
        "circ_f": circ_f,
        "n_circ": n,
        "circ_atributos": (np.tile([[0.0], [1.0], [0.0]], (1, n)), np.full(n, CIRCUITO),
                           np.ones(n), np.zeros(n, dtype=int)),
        "bases": ubicar(ANCLAS, *pose_canon(0.0)) - np.array([[0.0], [0.04], [0.0]]),
        "engranajes": lista_engranajes,
        "bases_cables": bases_cables,
    }

def armar_escena(modelo, a_puertas, a_canon, a_mano=0.0, tension=0.0):
    """Junta todas las piezas en su posición actual. Los circuitos van primero."""
    solidos_dedos, circ_dedos, _, _ = dedos(a_mano)
    N_c, M_c, D_c, E_c = modelo["circ_atributos"]
    comps = [(np.concatenate([circ_dedos, modelo["circ_palma"]], axis=1), N_c, M_c, D_c, E_c),
             modelo["fijo"], solidos_dedos]

    pP, pN, pM, pD, pE = modelo["piel"]
    comps.append((pP + tension * modelo["tension"], pN, pM, pD, pE))

    for pu in modelo["puertas"]:
        P, N = girar_puerta(pu, a_puertas * ANGULO_PUERTAS)
        comps.append((P, N, pu["mat"], pu["det"], pu["emi"]))

    x, y, th = pose_canon(a_canon)
    c = modelo["canon"]
    comps.append((ubicar(c[0], x, y, th), rot_z(th) @ c[1], c[2], c[3], c[4]))
    comps.append(varillas(modelo["bases"], ubicar(ANCLAS, x, y, th)))

    giro = a_puertas * math.pi + a_canon * 4 * math.pi   # los engranajes "empujan" al cañón
    comps.append(engranajes(modelo, giro))
    comps.append(cables(modelo, x, y, th, a_canon))

    P, N, MAT, DET, EMI = juntar(comps)
    P[0] += DESPLAZAMIENTO_X
    return P, N, MAT, DET, EMI