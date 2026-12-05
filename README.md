# Cutest Puppy — Drawn Entirely in Code

[![make.fun — Draw the Cutest Puppy](https://img.shields.io/badge/make.fun-Draw%20the%20Cutest%20Puppy-blue)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Entry for the make.fun bounty
**[Draw the Cutest Puppy](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)** —
a program that draws ONE image of the cutest puppy, entirely with code,
and writes it to `/output/entry.png`.

![The cutest puppy](https://raw.githubusercontent.com/HasanAsgap/cutest-puppy-draw/main/entry.png)

## The puppy

A cream-and-caramel puppy with a giant tilted head, huge glossy eyes,
floppy ears and a little coral bow, sitting on a soft rug against a warm
peach sky with bokeh, floating hearts and tiny paw prints. Built to make
the viewer say "aww" at first glance. See [STRATEGY.md](STRATEGY.md) for
the design thinking behind every choice.

## How it works

`main.py` is a small procedural rasteriser written from scratch in pure
Python (standard library only — no Pillow, no network, no randomness, no
clock):

- ellipses, polygons and thick polylines drawn as scanline spans into a
  2048×2048 buffer, then supersampled down to 1024×1024 for smooth curves;
- warm gradient background, pre-blended bokeh, soft layered shadows;
- a hand-built PNG encoder (`struct` + `zlib`).

## Run it

```sh
python3 main.py
# writes /output/entry.png (1024x1024, about 53 KB)
```

Deterministic: repeated runs produce byte-identical output.

## License

MIT — see [LICENSE](LICENSE).
