# ASCII Arm Cannon

A real-time 3D cybernetic arm rendered entirely with ASCII characters in Python.
A muscular right forearm hides a cannon under a hatch on its back: click to deploy it,
click again to fire.

Cyberpunk-inspired, original design.

## Features
- Software 3D renderer: point clouds, perspective projection, z-buffer and lighting,
  drawn as colored ASCII characters with pygame
- Anatomical forearm and hand with muscles, veins and tendons
- Two-door hatch that opens to reveal a glowing cavity, spinning gears and hanging cables
- Cannon that rises on telescopic pistons and slides into place over the hand
- Hand clenches into a fist and the forearm tenses when the cannon deploys
- Glowing circuit traces on the fingers with light pulses flowing toward the wrist
- Firing with muzzle flash, recoil, a projectile with a trail, and sparks
- Built-in GIF recording

![Demo](content/gifs/brazo_20261127_144513.gif)

## Requirements
- Python 3.9+
- `pygame`, `numpy`, `pillow`

```
pip install -r requirements.txt
```

## Usage
```
python main.py
```

| Control | Action |
|---|---|
| Left click | Deploy the cannon / fire when deployed |
| Right click | Retract the cannon |
| Hold `Space` | Rapid fire |
| Click and drag | Rotate the arm |
| `G` | Record a GIF |
| `Esc` / `Q` | Quit |

### GIF options
```
python main.py --segundos 8 --fps 25 --escala 0.75
```
| Option | Default | Meaning |
|---|---|---|
| `--segundos` | 5 | Recording length in seconds |
| `--fps` | 25 | GIF frame rate (25 or lower recommended) |
| `--escala` | 1.0 | GIF size relative to the window (`0.5` shrinks the file a lot) |

GIFs are saved in the project folder as `brazo_YYYYMMDD_HHMMSS.gif` (ignored by git).
Demo GIFs live in `content/gifs/`.

## Project structure
| File | Purpose |
|---|---|
| `main.py` | Window, controls and animation timing |
| `geometria.py` | All shapes and their motion (arm, hand, hatch, cannon, gears, cables) |
| `render.py` | ASCII renderer and GIF recorder |
| `efectos.py` | Firing effects: recoil, muzzle flash, projectiles, sparks |
| `content/gifs/` | Demo GIFs |

## Roadmap
- Control the arm with your real hand through the webcam (MediaPipe hand tracking)
- Fullscreen / wallpaper mode
- Real-time 3D version with raylib, keeping the ASCII look as a post-processing shader
