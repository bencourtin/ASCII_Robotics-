# Brazo Cañón ASCII — Memoria del proyecto

## Qué es
Render 3D en tiempo real de un antebrazo y mano derechos cibernéticos, dibujado con
caracteres ASCII en una ventana de pygame sobre fondo negro. Estética cyberpunk,
**diseño 100 % original** (inspirado en el universo de Cyberpunk 2077, pero sin
copiar diseños, logos ni elementos concretos de CD Projekt RED; las referencias de
CDPR se usan solo como inspiración general).

## Cómo ejecutarlo
```
pip install pygame numpy pillow
python main.py
python main.py --segundos 8 --fps 25 --escala 0.75   # opciones del GIF
```

### Controles
| Acción | Efecto |
|---|---|
| Clic izquierdo corto | Abre el cañón si está cerrado; dispara si ya está desplegado |
| Clic derecho | Cierra el cañón |
| Mantener `Espacio` | Ráfaga continua (un disparo cada 0.35 s) |
| Clic y arrastrar | Gira el brazo manualmente (al soltar vuelve a girar solo) |
| `G` | Graba un GIF de N segundos (N = `--segundos`) |
| `Esc` / `Q` | Salir |

## Estructura de archivos
| Archivo | Contenido |
|---|---|
| `geometria.py` | Todas las formas y su movimiento: antebrazo (con tensión muscular), trampilla, cavidad, engranajes, cables, mano articulada, circuitos, cañón y pistones. `construir()` crea el modelo; `armar_escena(modelo, a_puertas, a_canon, a_mano, tension)` lo posiciona en cada fotograma. |
| `render.py` | `Renderizador` (cámara, luz, proyección, z-buffer, caracteres y colores) y `GrabadorGif`. |
| `efectos.py` | Clase `Disparos`: retroceso, fogonazo, proyectiles con estela y chispas. |
| `main.py` | Ventana, controles, fases de la animación y luces animadas (función `luces`). |
| `MEMORIA.md` | Este archivo. |

Regla de trabajo: al cambiar algo, se entrega el **archivo completo** afectado, no fragmentos.

### Repositorio (GitHub)
- Agregar un `.gitignore` con `brazo_*.gif` y `__pycache__/` para no subir los GIF
  grabados ni archivos temporales de Python.
- Opcional: un `requirements.txt` con `pygame`, `numpy` y `pillow`.

## Cómo funciona el render
- Cada pieza es una **nube de puntos** con: posición, normal, material, detalle
  (multiplicador de brillo para ranuras y costuras) y tipo de luz propia.
  La clase `Partes` acumula piezas y `juntar()` las concatena.
- Por fotograma: rotar (giro Y + inclinación X) → iluminar (luz fija desde
  arriba-izquierda-frente) → proyectar en perspectiva → **z-buffer** por celda de
  texto → el brillo elige el carácter (`.,-~:;=!*#$@`) y el material el color.
- Las caras traseras se invierten y oscurecen (sirve para superficies delgadas).
- **Orden de la escena:** circuitos primero (tienen prioridad de profundidad:
  sesgo de 0.08 y se ocultan si miran hacia atrás), luego el resto, y los efectos
  del disparo al final.
- Luces propias: `main.py → luces()` sobrescribe el brillo de la cavidad, la boca
  del cañón, los circuitos (`lum[:n_circ]`) y los efectos (`lum[-n_ef:]`).
- Se corrige la proporción de los caracteres con `alto_c / ancho_c`.

## Convenciones de coordenadas
- Eje **x**: a lo largo del brazo. Codo en `x = -3.2`, muñeca en `x = 0`,
  puntas de los dedos en `x ≈ 2.5`. Todo se desplaza `+0.33` para centrarlo.
- Eje **y**: arriba (dorso de la mano). Palma hacia abajo.
- Eje **z**: lado del pulgar en `+z` (mano derecha).
- Antebrazo paramétrico `seccion(U, V)`:
  - `U` de 0 (codo) a 1 (muñeca).
  - `V` alrededor del brazo: `0` = pulgar, `π/2` = dorso, `π` = meñique, `3π/2` = cara palmar.
- Cámara: distancia 9; los objetos no deben alejarse más de ~8.4 del centro
  (por eso `ALCANCE = 8` en los proyectiles).

## Materiales
| ID | Nombre | Uso |
|---|---|---|
| 0 | PIEL | Antebrazo, mano, cara exterior de las compuertas |
| 1 | METAL | Forro de compuertas, cavidad, engranajes, cañón, pistones, cable oscuro |
| 2 | ROJO | Franjas de luz del piso de la cavidad, cable rojo |
| 3 | BRILLO | Boca del cañón, fogonazo, proyectil, chispas |
| 4 | CIRCUITO | Trazas cian de dedos y dorso, cable cian |

Los colores están en `render.py → MATERIALES` (mismo orden que los IDs).

## Partes del modelo
### Antebrazo
- Sección elíptica: ancho cerca del codo (máximo en `U ≈ 0.3`) y estrechamiento
  marcado en la muñeca (`cintura`).
- Relieves (`_bulto`, `_vena`): braquiorradial, extensores, flexores, surco del cúbito,
  tendones del dorso y dos venas.
- **Tensión** (`campo_tension`): al apretar el puño se hinchan flexores y
  braquiorradial, se marca una vena y aparecen tendones en la cara palmar de la
  muñeca. Se precalcula un desplazamiento por punto y se suma `tension × desplazamiento`.
  Se anula cerca de la trampilla para que la piel calce con las compuertas.

### Mano derecha
- Fija (`mano_fija`): palma superelipsoide (angosta en la muñeca, ancha en los
  nudillos), relieves del pulgar y del meñique, nudillos y pistas del dorso.
- Móvil (`dedos(a_mano)`, se reconstruye cada fotograma): 4 dedos de 3 falanges y
  pulgar de 3 segmentos. Cada dedo interpola entre flexión relajada y flexión en
  puño (tabla `DEDOS`); el pulgar interpola direcciones (`PULGAR`) y la orientación
  de la uña (`DORSO_PULGAR`).

### Circuitos
- Trazas de 3 hilos sobre el dorso de cada falange, con nodos en las articulaciones;
  se mueven con los dedos.
- En el dorso de la mano: pistas tipo placa (recto → quiebre a 45° → bus paralelo)
  con vías en los quiebres; se **desvanecen antes de la muñeca**.
- La cantidad de puntos es constante en cada fotograma (necesario para `circ_s` y `circ_f`).
- Pulsos de luz viajan de la punta de los dedos hacia la muñeca; más rápidos e
  intensos con el cañón activo.

### Mecanismo del cañón
- Trampilla en el dorso (`U0 = 0.42` a `U1 = 0.95`, ancho `±DV = 0.6` rad), con
  costuras visibles aun cerrada.
- Dos compuertas laterales giran 105° sobre su borde exterior (cada "rebanada" gira
  sobre su propio punto de bisagra). Piel por fuera, forro metálico por dentro.
- Cavidad: piso con franjas rojas pulsantes y paredes metálicas.
- **Engranajes**: a cada lado, tren de 3 (`TREN_ENGRANAJES`), con dientes y ventanas
  caladas; giran al abrir y más rápido al subir el cañón, cada uno al revés que su
  vecino y con velocidad inversa a su radio.
- **Cables**: 3 (oscuro, rojo, cian) desde el fondo de la cavidad a la parte trasera
  del cañón, como curvas de Bézier que cuelgan más mientras más se estiran.
- Cañón: tubo con ranuras, collar, boca luminosa y tapa trasera. Sube y luego
  avanza hasta que la boca queda sobre el **inicio de la palma**.
- Dos pistones telescópicos entre el piso y el cañón.

### Disparo (`efectos.py`)
- Solo dispara con el cañón totalmente desplegado; enfriamiento de 0.35 s.
- **Retroceso**: todo el brazo se va hacia atrás (`RETROCESO_X`) y la boca se levanta
  (`RETROCESO_ANGULO`), pivotando en el codo. Golpe rápido y regreso suave.
- **Fogonazo**: cono de fuego + estrella de 6 rayos pegados a la boca; además
  ilumina todo el brazo un instante.
- **Proyectil**: núcleo incandescente con estela; sigue su trayectoria en el mundo
  aunque el brazo se mueva.
- **Chispas**: 40 por disparo, en cono, con gravedad.
- Los efectos son puntos aleatorios regenerados cada fotograma (parpadean como fuego).
- Con cada disparo el puño se aprieta un poco más y la tensión del antebrazo da un pico.

### Fases de la animación (`progreso` de 0 a 1, duración 2.2 s)
| Fase | Rango de progreso |
|---|---|
| Puño y tensión | 0 → 0.35 |
| Compuertas | 0 → 0.4 |
| Cañón (subir y luego avanzar) | 0.3 → 0.85 |
| Brillo de la boca | 0.75 → 1 |

Al cerrar ocurre en orden inverso. El giro automático se frena un 60 % cuando está abierto.

## Grabación GIF
- Captura antes de dibujar los textos (el indicador REC no sale en el GIF).
- Usar 25 fps o menos (los GIF miden en centésimas de segundo).
- `--escala 0.5` reduce mucho el peso del archivo.
- Archivo: `brazo_AAAAMMDD_HHMMSS.gif` en la carpeta del script.

## Idea en diseño: controlar el brazo con la mano real (webcam)
Replicar en tiempo real el movimiento de la mano del usuario usando la cámara del
computador. Todo local, sin enviar video a ningún lado.

### Herramienta
- **MediaPipe** (Google) + OpenCV: detecta la mano y entrega **21 puntos 3D**
  (muñeca, nudillos y articulaciones de cada dedo). Corre en CPU.
- ⚠️ La forma de usar MediaPipe ha cambiado entre versiones: **revisar la
  documentación de la versión actual antes de escribir el código.**

### Qué se replicaría
- **Flexión de cada dedo por separado:** ángulo real de cada articulación a partir de
  los 21 puntos. Requiere que `geometria.dedos()` acepte una flexión por dedo
  (hoy todos interpolan juntos con `a_mano`).
- **Orientación de la mano:** con la muñeca y los nudillos del índice y del meñique se
  obtiene hacia dónde apunta la mano y hacia dónde mira la palma → reemplaza el giro
  con el mouse.
- **Tensión del antebrazo:** según qué tan cerrado está el puño.
- **Gestos para el cañón** (propuesta inicial, por definir con el usuario):
  - Puño cerrado sostenido un momento → desplegar.
  - Movimiento brusco hacia adelante, o juntar índice y pulgar → disparar.
  - Mano abierta durante ~1 s → guardar.

### Cuidados técnicos
- **Hilo aparte** para cámara + detección; el render usa la última lectura disponible
  y nunca espera a la webcam.
- **Suavizado** de los puntos (filtro) para evitar que el brazo tiemble.
- **Espejo y lateralidad:** la cámara invierte la imagen y MediaPipe distingue mano
  izquierda/derecha; ajustar ejes para que la mano derecha real mueva el brazo derecho
  de forma natural.
- **Gestos sin falsos positivos:** umbrales y tiempos mínimos.

### Integración planeada
- Archivo nuevo `seguimiento.py`: maneja la cámara y entrega valores limpios
  (flexión por dedo, orientación, tensión, gestos detectados).
- `main.py`: usa esos valores en vez del mouse cuando la cámara está activa
  (tecla para alternar entre mouse y cámara).
- `geometria.py`: aceptar flexiones por dedo.
- `seguimiento.py` se podría reutilizar tal cual al pasar a raylib.
- Dependencias extra: `mediapipe`, `opencv-python`.

### Pendiente
- Definir los gestos definitivos para abrir, disparar y cerrar.

## Historial
1. Animaciones ASCII en consola → oleaje que sigue al mouse (curses).
2. Paso a ventana propia con pygame + numpy.
3. Versión "Blackwall": muro rojo con glitches, desgarros y mensajes.
4. Primer brazo cañón (descartado, se decidió diseñar uno propio desde cero).
5. Antebrazo + mano anatómicos; ajustes de proporción (codo menos grueso, muñeca más fina).
6. Mecanismo: trampilla de dos compuertas, cavidad, cañón con pistones.
7. Grabación a GIF con parámetros por línea de comandos.
8. Circuitos luminosos en falanges y dorso que se desvanecen antes de la muñeca.
9. Arreglo de visibilidad de circuitos (prioridad en z-buffer) y separación en archivos.
10. Disparo: fogonazo, retroceso, proyectil con estela y chispas (`efectos.py`).
11. Engranajes y cables en la cavidad.
12. Mano que cierra el puño y antebrazo que se tensa al activar el cañón.
13. Diseño de la idea de control con webcam (seguimiento de mano con MediaPipe).

## Ideas pendientes
- **Control con la mano real por webcam** (ver sección "Idea en diseño").
- Modo fondo de pantalla: pantalla completa o ventana sin bordes.
- Paletas alternativas (neón, metálico, rojo Blackwall).
- Más reacciones: dedos que se crispan al disparar, vapor al cerrar la trampilla.

## Plan a futuro: 3D real
- **Recomendado primero:** raylib para Python (`pip install raylib`, se usa como `pyray`).
  Permite pasar a triángulos, luces y shaders reutilizando la geometría actual (numpy).
- **Después:** C++ con raylib (casi las mismas llamadas), o OpenGL puro (GLFW + GLAD
  + GLM) si se quiere control total.
- Claves del traspaso:
  - Las piezas ya son grillas `U × V` → cada celda son dos triángulos; las normales ya existen.
  - La lógica de animación (bisagras, poses, retroceso, efectos) se traduce casi directo.
  - Hay que cuidar que los bordes calcen (palma recortada, paredes de la cavidad).
  - El estilo ASCII puede ser un **shader de posprocesado** (render normal → cada
    bloque de píxeles se convierte en carácter según su brillo), alternable con una tecla.
  - Pulido visual: metal especular, emisivos con bloom, sombras.
- Si se va directo a C++: repasar lo básico primero (1–2 semanas), por ejemplo
  reescribiendo el oleaje ASCII de consola.

## Ajustes rápidos más usados
| Qué | Dónde |
|---|---|
| Tamaño de ventana / detalle | `main.py → COLUMNAS, FILAS, TAM_FUENTE` |
| Duración de la transformación | `main.py → DURACION` |
| Velocidad de giro | `main.py → VELOCIDAD_GIRO` |
| Rapidez del puño / pico de tensión al disparar | `main.py → a_mano`, `tension` |
| Musculatura base | `geometria.py → seccion()`, intensidades de cada `_bulto` |
| Musculatura en tensión | `geometria.py → campo_tension()` |
| Poses de los dedos | `geometria.py → DEDOS` (relajada y puño), `PULGAR` |
| Tamaño y ubicación de la trampilla | `geometria.py → U0, U1, DV` |
| Recorrido del cañón | `geometria.py → pose_canon()` |
| Engranajes | `geometria.py → TREN_ENGRANAJES, Y_ENGRANAJES, Z_ENGRANAJES`, línea `giro` |
| Cables | `geometria.py → CABLES` |
| Fundido de los circuitos | `geometria.py → circuito_palma()`, `desvanecer` |
| Ritmo de los pulsos | `main.py → luces()`, línea `onda` |
| Cadencia, retroceso, velocidad de la bala | `efectos.py → ENFRIAMIENTO, RETROCESO_X, RETROCESO_ANGULO, VELOCIDAD_PROYECTIL` |
| Colores | `render.py → MATERIALES` |