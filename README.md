# Fallen Town

Third-person shooter prototype: a modeled, rigged player with an M4A1,
animated by the Motion Director with real clip data, holding a fallen
town's main street against waves of profession zombies.

Built for Android, Windows, and gamepad. This repo is for full PC testing
before any public drop — the game itself is one self-contained file.

## Test on PC (Windows / Linux / macOS)

The game is one self-contained `index.html` (about 5.5 MB: engine,
model, clips, textures). It ships in this repo as `dist/` parts
(GitHub upload size limit) — reassemble it once after cloning:

```powershell
py tools\assemble.py   # Windows
python3 tools/assemble.py   # Linux / macOS
```

That writes `index.html` next to this README. No other build step.

### Option A — just open it

Double-click `index.html`, or drag it into Chrome/Edge. It runs offline.

### Option B — serve it (recommended for mouse capture)

Pointer lock (true mouse capture) is happiest on `http://localhost`:

```powershell
# Windows PowerShell, in this folder:
py -m http.server 8000
# then open http://localhost:8000 in Chrome/Edge
```

```bash
# Linux / macOS:
python3 -m http.server 8000
```

No Python? `npx serve .` works too.

### Mouse capture / true mouse aim

1. Click the game canvas once — the mouse is captured (pointer lock).
   The first click only captures; it does not fire.
2. Mouse movement now aims. Shots leave the crosshair centre exactly;
   the tracer draws muzzle → crosshair hit.
3. **Esc** releases the mouse. Click again to recapture.
4. If capture is ever blocked, the game falls back to mouse-move/drag
   aim automatically and the hint pill says which mode you're in.
   (The Muse preview panel blocks capture; a real browser tab does not.)

## Controls

| Action | Keyboard / mouse | Gamepad | Touch |
|---|---|---|---|
| Move | WASD | Left stick | Left stick |
| Run | Shift | LB / L3 | RUN toggle |
| Aim / look | Mouse (captured) | Right stick | Drag |
| ADS | Right mouse (hold) | LT | ADS toggle |
| Fire (hip or ADS) | Left mouse | RT | FIRE (hold) |
| Crouch (can shoot crouched) | C / Ctrl | B | CROUCH toggle |
| Melee (butt strike) | V / F | RB | MELEE |
| Reload | R | X | RLD |

Demo buttons along the bottom jump straight to idle/walk/run/strafe/
turn/ADS/fire/crouch/melee/reload states for animation checks.

## What's in the game

- OTS 3rd-person camera; ADS pulls in over the shoulder, hip fire stays
  loose with more spread/recoil; crouch blends with ADS and hip fire.
- Approved two-hand rifle grip held by IK in every state; reload hand
  stays at the front of the belt.
- Fallen town: dusk main street, shopfronts, wrecked cars, barriers,
  rubble, lamps, colliders, barricaded ends.
- Enemies: Director bodies with real walk clips, profession tints
  (cop/medic/worker/cook/clerk/driver), health bars, separation,
  swipe attacks, staggered wave spawns (waves scale 4→8).
- LIFE bar, ammo 30/120, wave/kills, hitmarker, damage vignette,
  death/respawn, ammo/health drops, synth SFX.
- 60 fps draw gate, DPR ≤ 1.25, no shadows (fan-friendly).

## Repo layout

- `dist/index.html.part*` — the playable game, split for upload;
  `tools/assemble.py` joins it into `index.html` (single file, offline).
- `source/template.html` — game source before assets are inlined.
- `tools/` — clip bake/retarget/audit scripts and the retarget report
  (Blender-side; not needed to play or test).
- `CREDITS.md` — clip/model credits and licenses.

Binary working files (`.blend`, `.glb`, plates) are intentionally not in
this repo: `index.html` already carries everything needed to play, and
the repo stays light to clone.

## Status

Prototype for playtesting. Numbers are proposals. Not published.
