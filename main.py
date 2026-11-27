"""Brazo cañón ASCII.
Clic: abrir / disparar · Clic derecho: cerrar · Espacio: ráfaga · Arrastrar: girar · G: GIF · Esc: salir"""
import argparse
import math
import numpy as np
import pygame

import geometria as geo
from efectos import Disparos
from render import Renderizador, GrabadorGif

COLUMNAS, FILAS, TAM_FUENTE = 130, 44, 12
DURACION = 2.2          # segundos que tarda en abrirse o cerrarse
VELOCIDAD_GIRO = 0.6


def main():
    parser = argparse.ArgumentParser(description="Brazo cañón ASCII")
    parser.add_argument("--segundos", type=float, default=5.0, help="duración de la grabación GIF")
    parser.add_argument("--fps", type=int, default=25, help="cuadros por segundo del GIF")
    parser.add_argument("--escala", type=float, default=1.0, help="tamaño del GIF respecto a la ventana")
    args = parser.parse_args()

    pygame.init()
    render = Renderizador(COLUMNAS, FILAS, TAM_FUENTE)
    pantalla = pygame.display.set_mode(render.tamano)
    pygame.display.set_caption("Brazo cañón ASCII")
    reloj = pygame.time.Clock()
    gif = GrabadorGif(args.segundos, args.fps, args.escala)
    disparos = Disparos()

    modelo = geo.construir()
    n_circ = modelo["n_circ"]
    circ_s, circ_f = modelo["circ_s"], modelo["circ_f"]

    pista = render.fuente.render(
        "clic: abrir / disparar    clic der.: cerrar    espacio: ráfaga    arrastrar: girar    G: GIF",
        True, (70, 70, 70))
    angulo, inclinacion = 0.0, -0.35
    progreso, objetivo = 0.0, 0.0
    presionado, movido = False, 0
    aviso, t_aviso = "", 0.0
    corriendo = True

    while corriendo:
        dt = reloj.tick(60) / 1000
        t = pygame.time.get_ticks() / 1000
        quiere_disparar = False

        # --- Controles ---
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_ESCAPE, pygame.K_q):
                    corriendo = False
                elif evento.key == pygame.K_g:
                    gif.iniciar()
            elif evento.type == pygame.MOUSEBUTTONDOWN:
                if evento.button == 1:
                    presionado, movido = True, 0
                elif evento.button == 3:
                    objetivo = 0.0
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                if movido <= 4:
                    if objetivo == 0.0:
                        objetivo = 1.0
                    else:
                        quiere_disparar = True
                presionado = False
            elif evento.type == pygame.MOUSEMOTION and presionado:
                movido += abs(evento.rel[0]) + abs(evento.rel[1])
                if movido > 4:
                    angulo += evento.rel[0] * 0.01
                    inclinacion = max(-1.5, min(1.5, inclinacion + evento.rel[1] * 0.01))

        if pygame.key.get_pressed()[pygame.K_SPACE]:
            quiere_disparar = True

        if not presionado:
            angulo += dt * VELOCIDAD_GIRO * (1 - 0.6 * progreso)

        # --- Animación ---
        paso = dt / DURACION
        progreso = min(progreso + paso, objetivo) if objetivo > progreso else max(progreso - paso, objetivo)
        a_mano = geo.suave(progreso / 0.35)          # la mano se cierra mientras se abren las compuertas
        a_puertas = geo.suave(progreso / 0.4)
        a_canon = geo.suave((progreso - 0.3) / 0.55)
        a_brillo = geo.suave((progreso - 0.75) / 0.25)

        # --- Disparo ---
        retro = disparos.retroceso(t)
        boca, direccion = disparos.boca(a_canon, retro)
        if quiere_disparar and progreso >= 1.0 and objetivo == 1.0 and disparos.puede_disparar(t):
            disparos.disparar(t, boca, direccion)
            retro = disparos.retroceso(t)

        # Con cada disparo el puño se aprieta un poco más y la tensión da un pico
        apriete = a_mano + 0.06 * retro * a_mano
        tension = a_mano + 0.4 * retro

        # --- Escena ---
        P, N, MAT, DET, EMI = geo.armar_escena(modelo, a_puertas, a_canon, apriete, tension)
        if retro > 0:
            disparos.aplicar_retroceso(P, N, retro)

        n_ef, intensidad = 0, None
        ef = disparos.efectos(t, boca, direccion)
        if ef is not None:
            Pe, intensidad = ef
            n_ef = intensidad.size
            P = np.concatenate([P, Pe], axis=1)
            N = np.concatenate([N, np.zeros((3, n_ef))], axis=1)
            MAT = np.concatenate([MAT, np.full(n_ef, geo.BRILLO)])
            DET = np.concatenate([DET, np.ones(n_ef)])
            EMI = np.concatenate([EMI, np.zeros(n_ef, dtype=int)])
        destello = disparos.destello(t)

        def luces(lum, P, EMI):
            e1 = EMI == geo.LUZ_CAVIDAD
            lum[e1] = 0.12 + 0.75 * a_puertas * (0.55 + 0.45 * np.sin(t * 6 - P[0, e1] * 8))
            e2 = EMI == geo.LUZ_BOCA
            lum[e2] = 0.25 + 0.75 * a_brillo * (0.75 + 0.25 * math.sin(t * 9))
            onda = (0.5 + 0.5 * np.sin(circ_s * 7 - t * (2.5 + 6 * progreso))) ** 6
            lum[:n_circ] = (0.4 + 0.2 * progreso + 0.6 * onda) * circ_f
            if destello > 0:
                lum += 0.3 * destello          # el fogonazo ilumina todo el brazo
            if n_ef:
                lum[-n_ef:] = intensidad       # los efectos brillan con luz propia

        render.dibujar(pantalla, (P, N, MAT, DET, EMI), angulo, inclinacion, luces, n_circ)

        # --- GIF (se captura antes de dibujar los textos) ---
        if gif.capturar(pantalla, dt):
            pantalla.blit(render.fuente.render("Guardando GIF...", True, (255, 200, 80)), (10, 10))
            pygame.display.flip()
            aviso, t_aviso = f"GIF guardado: {gif.guardar()}", t

        # --- Textos ---
        pantalla.blit(pista, (10, render.tamano[1] - render.alto_c - 6))
        if gif.activo:
            pygame.draw.circle(pantalla, (220, 30, 30), (18, 18), 6)
            pantalla.blit(render.fuente.render(f"REC {gif.restante:4.1f}s", True, (220, 30, 30)), (30, 11))
        elif aviso and t - t_aviso < 3:
            pantalla.blit(render.fuente.render(aviso, True, (120, 200, 120)), (10, 10))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()