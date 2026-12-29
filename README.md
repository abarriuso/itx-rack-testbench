# 6" rack ITX test bench with an ATX PSU inside, plus mini racks E (10" and 6")

**A 3D-printed test bench for a mini-ITX board, with a full ATX power supply inside and a 6" rack on the front.** Its walls
were designed by topology optimisation. The repository also has two closed mini racks (10" and 6"). Everything is
generated with Python and sliced for a Bambu Lab A1 mini (180 x 180 bed).

**[→ Print it from MakerWorld](https://makerworld.com/es/models/3769215)** · [STL](makerworld/stl) · [3MF](makerworld/3mf) · [Sizes and print times](#the-test-bench) · [How it was designed](#how-the-side-walls-were-designed) · [Notas en español](LEEME.md)

<p align="center">
  <img src="makerworld/imagenes/20_real_3U_three_quarter.jpg" width="60%" alt="The printed 3U bench, three-quarter view"><br>
  <img src="makerworld/imagenes/21_real_3U_front.jpg" width="49%" alt="The printed 3U bench from the front, with rack panels">
  <img src="makerworld/imagenes/23_real_3U_back_ATX_PSU.jpg" width="49%" alt="The printed 3U bench from the back, with the ATX power supply">
</p>

<sub>The 3U version, printed and in use: three-quarter view, front, and back with the ATX PSU.</sub>

## What's here

- **[`makerworld/3mf`](makerworld/3mf), [`makerworld/stl`](makerworld/stl)**: the ITX test bench, 2U and 3U, closed or open sides.
  170 x 170 mm footprint, one piece, no supports. Same as the
  [MakerWorld listing](https://makerworld.com/es/models/3769215).
- **`itx_testbench_atx_*.3mf`**: the same benches as Bambu Studio projects (Spanish names: `abierto` = open sides).
- **[`rack_E_imprimir/`](rack_E_imprimir)**: [rack E](#rack-e), a closed 10" and 6" mini rack.
- **[`makerworld/texto_makerworld.md`](makerworld/texto_makerworld.md)**: the full listing text (English and Spanish):
  features, bill of materials, printing notes.
- **[`src/`](src)**: the generators ([see below](#regenerating)).
- **`*.png`, `*.jpg`, [`makerworld/imagenes/`](makerworld/imagenes)**: renders, design studies and real photos.

### The test bench

A mini-ITX board on top, a standard ATX PSU inside, and a front that takes 2U or 3U of 6" rack panels (152.4 mm,
EIA holes, M5 inserts), flush with the frame. Every 6" panel and module from [bay2rack](https://bay2rack.pages.dev/)
screws straight on.

| Version | Height | PETG | Time |
|---|---|---|---|
| 2U, closed sides | 99.9 mm | 143.5 g | 4 h 51 min |
| 3U, closed sides | 144.4 mm | 197.5 g | 6 h 23 min |
| 2U, open sides | 99.9 mm | 124.2 g | 4 h 14 min |
| 3U, open sides | 144.4 mm | 167.1 g | 5 h 28 min |

A1 mini, 0.4 nozzle, Bambu PETG HF, 0.24 mm layers, 4 walls, 15 % gyroid, printed upside down without supports.

### How the side walls were designed

![Generative process](makerworld/imagenes/11_generative_process.png)

<sub>1: fixed parts, supports and loads. 2, 3, 4: iterations 5, 40 and 145 (final). 5: smoothed outline with 45 degree
overhangs. 6: the 3D part.</sub>

2D topology optimisation (SIMP) of each wall on a 1 mm grid (`src/simp.py`, problem set-up in `src/bench.py`):

1. Fixed solid regions (top ring, front rack post, rear edge) and fixed voids (cable window, PSU clearance).
2. Four load cases at once: board and cooler weight on the ring, side pushes forwards and backwards, pressing and
   plugging on the rack panels. Supports at the bottom corners.
3. 25 % of the material for the side walls, 35 % for the rear wall.
4. Each iteration: finite-element analysis (Q4 plane stress), sensitivities, optimality-criteria update (penalty 3).
5. 145 iterations in 5 cycles (40 + 25 + 25 + 25 + 30) with Heaviside projection beta = 1, 2, 4, 8, 16: from a grey
   cloud of load paths to clean bars.
6. A 4 mm density filter (bars of about 8 mm or wider) and a Langelaar additive-manufacturing filter, so every bar
   is printable at 45 degrees with the part upside down.
7. The density map is smoothed, turned into an outline with 45 degree overhangs and extruded with manifold3d.

![Iterations](makerworld/imagenes/12_iterations.gif)

### Rack E

![Rack E, exploded: the 10" in four pieces, front and back, the 6" in two, and a joint](rack_E_despiece_vista.jpg)

A closed 10" (6U, 4 pieces) and 6" (4U, 2 pieces) mini rack with gyroid walls, split to fit the A1 mini. Left to right:
the 10" from the front and from the back, the 6", and a joint (tongue plus an M3 screw in a heat-set insert).
Pieces, weights, times and assembly in the [notes in Spanish](rack_E_imprimir/LEEME.md).

## Regenerating

Python 3.12 with the packages in `requirements.txt` (`pip install -r requirements.txt`).
Slicing uses the Bambu Studio CLI (`src/slice.py`, path at the top) and renders use Blender (`src/render.py`).

```
python src/bench.py 2          # test bench 2U (3 for 3U; add --abierto for open sides)
python src/proceso.py          # images of the generative process
python src/rack_e.py 10 6      # rack E pieces -> rack_E_imprimir/*.stl
python src/rack_e.py 10 6 --solo-laminar   # sliced .3mf
python src/rack_e_render.py    # rack_E_despiece.png
```

Intermediate results are cached in `build/` (not in the repository).

On every change, [CI](.github/workflows/ci.yml) checks the published files (`python src/check_files.py`: closed solids that fit
the bed, 3MF projects with their G-code, no broken links) and regenerates the benches and rack E to compare them.

## License

[CC BY-NC-SA 4.0](LICENSE): share and adapt with attribution, non-commercial, same license.
The rack panels and modules in the photos come from bay2rack (CC BY-NC-SA 4.0) and are not included.
