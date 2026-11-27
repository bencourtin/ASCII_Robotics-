"""Dibujo ASCII de la escena y grabación a GIF."""
import math
import time
import numpy as np
import pygame
from PIL import Image

CARACTERES = ".,-~:;=!*#$@"
FONDO = (0, 0, 0)
DISTANCIA = 9.0
MATERIALES = [  # en el mismo orden que PIEL, METAL, ROJO, BRILLO, CIRCUITO
    [(35, 20, 15), (245, 205, 175)],   # piel
    [(22, 26, 34), (175, 190, 205)],   # metal
    [(50, 0, 0), (255, 70, 50)],       # luz roja
    [(110, 30, 0), (255, 225, 160)],   # brillo de la boca del cañón
    [(0, 35, 40), (150, 255, 240)],    # circuitos
]
LUZ = np.array([-0.5, 0.7, -0.6])
LUZ /= np.linalg.norm(LUZ)


class Renderizador:
    def __init__(self, columnas, filas, tam_fuente):
        self.columnas, self.filas = columnas, filas
        self.fuente = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew,monospace", tam_fuente)
        self.ancho_c, self.alto_c = self.fuente.size("@")
        self.proporcion = self.alto_c / self.ancho_c
        self.tamano = (columnas * self.ancho_c, filas * self.alto_c)
        self.K = columnas * 0.42 * DISTANCIA / 3.1
        n = len(CARACTERES)
        self.glifos = [[self.fuente.render(c, True, tuple(int(a + (b - a) * i / (n - 1)) for a, b in zip(*m)))
                        for i, c in enumerate(CARACTERES)] for m in MATERIALES]

    def dibujar(self, pantalla, escena, angulo, inclinacion, luces=None, n_prioridad=0):
        """luces(lum, P, EMI) puede modificar el brillo de las piezas con luz propia.
        Los primeros n_prioridad puntos (detalles finos) ganan frente a la superficie que tienen debajo."""
        P, N, MAT, DET, EMI = escena

        ca, sa = math.cos(angulo), math.sin(angulo)
        ci, si = math.cos(inclinacion), math.sin(inclinacion)
        rot = np.array([[1, 0, 0], [0, ci, -si], [0, si, ci]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
        Pv, Nv = rot @ P, rot @ N

        # Iluminación
        atras = Nv[2] > 0
        Nv[:, atras] *= -1
        lum = np.clip(LUZ @ Nv, 0, None) * 0.8 + 0.12
        lum[atras] *= 0.55
        lum *= DET
        if luces:
            luces(lum, P, EMI)
        niveles = (np.clip(lum, 0, 0.999) * len(CARACTERES)).astype(int)

        # Proyección y z-buffer
        z = Pv[2] + DISTANCIA
        sx = (self.columnas / 2 + self.K * Pv[0] / z).astype(int)
        sy = (self.filas / 2 - self.K * Pv[1] / z / self.proporcion).astype(int)
        ok = (sx >= 0) & (sx < self.columnas) & (sy >= 0) & (sy < self.filas)
        ok[:n_prioridad] &= ~atras[:n_prioridad]
        profundidad = z.copy()
        profundidad[:n_prioridad] -= 0.08
        celdas = sy[ok] * self.columnas + sx[ok]
        orden = np.argsort(-profundidad[ok])     # de lejos a cerca: lo cercano se escribe al final
        total = self.columnas * self.filas
        buf_mat = np.full(total, -1)
        buf_niv = np.zeros(total, dtype=int)
        buf_mat[celdas[orden]] = MAT[ok][orden]
        buf_niv[celdas[orden]] = niveles[ok][orden]

        pantalla.fill(FONDO)
        visibles = np.flatnonzero(buf_mat >= 0)
        for c, m, n in zip(visibles.tolist(), buf_mat[visibles].tolist(), buf_niv[visibles].tolist()):
            pantalla.blit(self.glifos[m][n], ((c % self.columnas) * self.ancho_c, (c // self.columnas) * self.alto_c))


class GrabadorGif:
    def __init__(self, segundos, fps, escala):
        self.segundos, self.fps, self.escala = segundos, fps, escala
        self.activo = False
        self.cuadros = []
        self.tiempo = self.acumulado = 0.0
        self._a_bytes = getattr(pygame.image, "tobytes", None) or pygame.image.tostring

    @property
    def restante(self):
        return max(0.0, self.segundos - self.tiempo)

    def iniciar(self):
        if not self.activo:
            self.activo, self.cuadros = True, []
            self.tiempo, self.acumulado = 0.0, 1 / self.fps   # captura el primer cuadro de inmediato

    def capturar(self, pantalla, dt):
        """Captura según el fps pedido. Devuelve True cuando se cumplió el tiempo."""
        if not self.activo:
            return False
        self.tiempo += dt
        self.acumulado += dt
        intervalo = 1 / self.fps
        if self.acumulado >= intervalo:
            cuadro = self._imagen(pantalla)
            while self.acumulado >= intervalo:   # si el programa va lento, repite cuadros
                self.cuadros.append(cuadro)
                self.acumulado -= intervalo
        return self.tiempo >= self.segundos

    def guardar(self):
        self.activo = False
        nombre = time.strftime("brazo_%Y%m%d_%H%M%S.gif")
        self.cuadros[0].save(nombre, save_all=True, append_images=self.cuadros[1:],
                             duration=round(1000 / self.fps), loop=0, disposal=1)
        self.cuadros = []
        return nombre

    def _imagen(self, superficie):
        ancho, alto = superficie.get_size()
        img = Image.frombytes("RGB", (ancho, alto), self._a_bytes(superficie, "RGB"))
        if self.escala != 1.0:
            img = img.resize((int(ancho * self.escala), int(alto * self.escala)), Image.LANCZOS)
        return img.convert("P", palette=Image.ADAPTIVE, colors=256)