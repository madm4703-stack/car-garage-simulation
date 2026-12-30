# Car Garage Simulation

A 3D parking garage you drive from the keyboard, written in Python with pygame and OpenGL. Ten numbered spots, one aisle, a barrier that opens and closes by itself, and cars that cannot pass through each other or through a closed barrier.

![Ten cars parked](shots/overview.png)

Computer Graphics course project. The `tkinter-2d` folder holds the first version of the same assignment, a single Tkinter file that draws the garage on a 2D canvas with its own rotation and scaling maths.

## What it does

- Press `N` and a new car drives up to the barrier, waits for it to lift, and takes the first free numbered spot
- Press `1`-`0` or click a car to send that one out; it reverses off its own line, turns in the aisle and leaves through the exit barrier
- The barrier arm only lifts when a car is close and only closes after the whole car is through
- Every car is a rotated rectangle: a move is refused if the rectangle would touch another car, and a car eases off when its own forward path would touch one
- One car in the aisle at a time, so two cars can never meet nose to nose
- Camera orbits with a drag, zooms with the wheel, `V` cycles four set views, `F` follows the leaving car, `R` shows or hides the roof
- On-screen panel shows how many spots are filled and how many cars are still on the road

## Stack

- Python 3.10+
- pygame for the window, keyboard and mouse
- PyOpenGL for the 3D drawing; no game engine and no modelling files, every shape is built from boxes and cylinders in code
- `config.py` holds every tunable number (speeds, spot count, garage size, gate positions)

## How it works

The two files worth reading are `geom.py` and `scene.py`.

`geom.py` treats a car as a rectangle with its real length and width, free to be rotated, and compares two rectangles with the separating-axis test, which is exact at any angle. `scene.py` uses that for two checks: whether the space a car wants is free, and how far a car can drive along its own steering before its rectangle would touch another car. Drawing uses OpenGL's depth buffer with a few fixed lights, and the HUD is drawn flat on top with the depth mask off.

## Run it

```
pip install -r requirements.txt
python main.py
```

On Windows, `run.bat` installs the two libraries and starts it, falling back to `pygame-ce` if there is no prebuilt `pygame` for that Python version.

## Tests

`simtest.py` runs the simulation with no window and measures what happened:

```
xvfb-run -s "-screen 0 1280x720x24" python3 simtest.py
```

Last run: ten cars let in, 10/10 parked, smallest gap between any two cars 0.30 m, zero frames with a car under a closed barrier, then a leave-and-arrive round, a busy round, and `OK`.

`proof_ten.py` does the same over ten arrivals and saves a picture after each one, plus `proof/ten-cars-report.json` and `proof/ten-cars-timeline.csv` with the per-frame numbers. `render_shots.py` regenerates the screenshots without sitting in front of the program.

## The 2D version

`tkinter-2d/main.py` is the earlier version: one file, Tkinter only, no OpenGL. The car is drawn on a canvas and moved with hand-written translation, rotation and scaling, which is what the course asked for. Run it with `python tkinter-2d/main.py`. It is kept here as the starting point, not as the finished project.

## What is not real yet

- The garage is one fixed building with ten spots; nothing is loaded from a file
- No sound, no reversing lights, no damage model
- Cars always take the first free spot rather than choosing one
- The proof numbers come from the simulation itself, not from a physics engine

## What I would improve

- Let the garage layout come from a small config file or a drawing, instead of constants
- Add a second aisle so more than one car can move inside at a time
- Add a shadow pass and anti-aliasing so the cars read better from the top view
- Add a replay that plays back a recorded run from the timeline CSV

---

نسخة عربية من الشرح: [README.ar.md](README.ar.md)
