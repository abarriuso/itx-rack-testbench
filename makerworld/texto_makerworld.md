# Texto para MakerWorld

## Título

6" Mini Rack ITX Test Bench with ATX PSU Inside – 2U & 3U (bay2rack compatible)

## Resumen (una línea)

Mini-ITX test bench with a full ATX PSU inside and a flush 6" rack front: 2U or 3U, generative side walls, prints in
one piece on an A1 mini without supports.

## Categoría y etiquetas

- Categoría: Gadgets › Computers (o Hobby & DIY › Electronics si no aparece)
- Etiquetas: mini itx, itx, test bench, testbench, open air case, atx psu, 6 inch rack, mini rack, homelab, bay2rack,
  generative design, topology optimization, a1 mini, petg

## Descripción (inglés)

A mini-ITX test bench that hides a **standard ATX power supply** inside and turns its front into a **6" mini rack**.
The board sits on top, the PSU stands on the desk inside, and the front takes 2U or 3U of 6" rack panels and modules,
flush with the frame.

**Two heights, same 170 × 170 mm footprint** (fits the 180 × 180 bed of the A1 mini, one piece, no supports):

| Version | Height | Front | PETG | Time |
|---|---|---|---|---|
| 2U, closed sides | 99.9 mm | 2U of 6" rack | 143.5 g | 4 h 51 min |
| 3U, closed sides | 144.4 mm | 3U of 6" rack | 197.5 g | 6 h 23 min |
| 2U, open sides | 99.9 mm | 2U of 6" rack | 124.2 g | 4 h 14 min |
| 3U, open sides | 144.4 mm | 3U of 6" rack | 167.1 g | 5 h 28 min |

**About the photos:** the real ones show the 3U printed in black PETG with bay2rack panels. The board on it is a
micro-ATX one held by two small extra bridges (not included); the bench itself is made for mini-ITX. The front is
meant for the buttons panel, but the power and reset switches aren't fitted yet: for now it is started by shorting the
front-panel pins.

### How the side walls were designed (generative design, step by step)

1. **The problem.** Each side wall is a 2D grid of 1 × 1 mm cells (145 × 170 on the 3U). Some cells are forced solid
   (the top ring the board sits on, the front rack post, the rear edge), some forced empty (the cable window, the PSU
   clearance). The algorithm decides the rest.
2. **The forces.** Four load cases at once: the weight of the board and the cooler pressing down on the top ring; a
   side push forwards and one backwards (the bench being knocked or dragged); and pressing buttons / plugging cables
   on the rack panels. Supports: the two bottom corners on the desk.
3. **The budget.** Only 25 % of the side wall may be material (35 % on the rear wall).
4. **One iteration** = a finite-element analysis of the wall for the four loads, how much each cell contributes to the
   stiffness, then material moves from the cells that work least to the ones that work most (SIMP, penalty 3).
5. **145 iterations in 5 cycles** (40 + 25 + 25 + 25 + 30). Each cycle sharpens the projection (beta 1 → 2 → 4 → 8 →
   16): the first cycle finds the load paths as a grey cloud; the following ones force every cell to decide between
   full and empty, until clean bars remain. The compliance curve in the GIF drops fast and then levels out: by then
   the structure no longer improves.
6. **Printable from the start.** A 4 mm filter keeps the bars at least ~8 mm wide (few holes, few retractions in
   PETG), and an additive-manufacturing filter only lets material rest on material below it at 45° or less, with the
   part upside down. That is why there are no supports or long bridges.
7. **From pixels to part.** The final density map is smoothed, turned into an outline with 45° overhangs and extruded
   into the side wall: a 0.9 mm skin plus the lattice in relief on the closed version, only the lattice on the open one.

### Features

- **ATX PSU inside** (150 × 86 × up to 150 mm). Its back rests against the rear wall and screws in from outside
  through the standard ATX holes, fan up or down: 3 or 4 screws always line up.
- **6" rack front**: 152.4 mm panels, 134.925 mm hole spacing, EIA pattern (3 holes per U), M5 heat-set inserts.
  The panels sit **flush** in a 3 mm recess, so nothing sticks out of the 170 mm.
- **bay2rack compatible**: every 6" panel and module from bay2rack (https://bay2rack.pages.dev/) screws straight on:
  buttons with MX switches, blanks, vents, labels, cable pass-through, 40 mm fans, switches, KVMs, Raspberry Pi…
- **Generative side walls**: topology optimisation (SIMP) with four load cases (board + cooler weight, side pushes
  both ways, pressing and plugging on the panels) and an additive-manufacturing filter, so every bar is printable at
  45° with the part upside down. No supports, no long bridges.
- **Closed or open sides**: the closed version has a smooth 0.9 mm skin inside with the generative lattice in relief
  outside (stiffer, the PSU stays hidden). The open version drops the skin: lighter and quicker, cables can leave
  through any gap.
- **Cables**: a window on each side behind the posts, a vertical channel in each post for the front-panel wires, and
  on the 3U a rear window for the upper bay.
- **3U upper bay**: 123.4 × 49 × 163 mm above the PSU, room for a 1U switch, KVM, Raspberry Pi, patch panel or a
  2.5"/3.5" drive tray (two ledges on the rear wall carry the end of the tray).

### What fits in front of the PSU

With a PSU up to 140 mm deep there are 23 mm behind the panels: buttons (MX), blanks, vents, labels, cable
pass-through and 40 mm fans fit there. Keystones (about 30 mm deep) and 25 mm thick fans don't. With a 150 mm PSU
there are 13 mm left. Non-modular or semi-modular PSUs work best: the cables come out into that gap.

### Bill of materials

- M5 heat-set inserts (6.4 × 9.5 mm) for the rack holes: 12 on the 2U, 18 on the 3U (only the ones you use).
- 4 × M3 heat-set inserts (4.2 × 6 mm) + 4 × M3 male-female standoffs, 6 mm, for the ITX board.
- 3 or 4 × #6-32 PSU screws (6 mm) or thumb screws.
- Panel screws: M5 × 10 button head (ISO 7380).

### Printing

- Upside down, with the top ring on the bed (the files are already oriented). No supports. Textured PEI plate.
- The 3MF profiles: A1 mini 0.4 nozzle, Bambu PETG HF, 0.24 mm layers, 4 walls, 15 % gyroid, aligned seam.
- STL files are included if you prefer your own profile. Keep at least 4 walls: the walls carry the load.

### Parts from bay2rack (not included here)

The rack panels and modules in the photos and renders come from **bay2rack** (https://bay2rack.pages.dev/), generated
with `rack_std = "6in"` and `rack_screw = "M5"`:

- **Real 3U print** (top to bottom): a `dev1` tray with a 3.5" hard drive (`part = "rack_module"`,
  `module_type = "dev1"`, `dev1_dims = [101.6, 26.1, 155]`), the `buttons` panel (power and reset with MX switches and
  two LEDs) and a `vent` panel.
- **Renders**: `blank` panels, and on the 3U the same `dev1` tray with the drive.

The 3U has two ledges on the inside of the rear wall that carry the end of the `dev1` tray, so the drive doesn't hang
from the panel only. Slide the tray in, lower it in the slotted holes until it rests on the ledges, then tighten.

## Descripción (español)

Banco de pruebas mini-ITX que lleva una **fuente ATX estándar** dentro y convierte su frontal en un **mini rack de
6"**. La placa va encima, la fuente apoya en la mesa por dentro, y delante caben 2U o 3U de paneles y módulos de rack
de 6", enrasados con el marco.

**Dos alturas, la misma planta de 170 × 170 mm** (cabe en la cama de 180 × 180 de la A1 mini, una sola pieza, sin
soportes):

| Versión | Alto | Frontal | PETG | Tiempo |
|---|---|---|---|---|
| 2U, laterales cerrados | 99,9 mm | 2U de rack de 6" | 143,5 g | 4 h 51 min |
| 3U, laterales cerrados | 144,4 mm | 3U de rack de 6" | 197,5 g | 6 h 23 min |
| 2U, laterales abiertos | 99,9 mm | 2U de rack de 6" | 124,2 g | 4 h 14 min |
| 3U, laterales abiertos | 144,4 mm | 3U de rack de 6" | 167,1 g | 5 h 28 min |

**Sobre las fotos:** las reales son el 3U impreso en PETG negro con paneles de bay2rack. La placa que lleva es una
micro-ATX sujeta con dos puentes pequeños extra (no incluidos); el banco está hecho para mini-ITX. El frontal es para
la botonera, pero el encendido y el reinicio aún no están puestos: de momento se arranca puenteando los pines.

### Cómo se diseñaron los laterales (diseño generativo, paso a paso)

1. **El problema.** Cada lateral es una rejilla 2D de celdas de 1 × 1 mm (145 × 170 en el 3U). Unas celdas son
   macizas por obligación (el aro de arriba donde va la placa, el poste delantero del rack, el borde trasero), otras vacías (la ventana
   de cables, el hueco de la fuente). El resto lo decide el algoritmo.
2. **Las fuerzas.** Cuatro casos de carga a la vez: el peso de la placa y el disipador sobre el aro; un empujón lateral
   hacia delante y otro hacia atrás; y pulsar botones o enchufar en los paneles del rack. Apoyos: las dos esquinas de abajo, sobre la mesa.
3. **El presupuesto.** Solo el 25 % del lateral puede ser material (el 35 % en la trasera).
4. **Una iteración** = análisis por elementos finitos del lateral con las cuatro cargas, cuánto aporta cada celda a la
   rigidez, y el material pasa de las celdas que menos trabajan a las que más (SIMP, penalización 3).
5. **145 iteraciones en 5 ciclos** (40 + 25 + 25 + 25 + 30). Cada ciclo endurece la proyección (beta 1 → 2 → 4 → 8 →
   16): el primero encuentra los caminos de carga como una nube gris; los siguientes obligan a cada celda a decidirse
   entre lleno y vacío hasta que quedan barras limpias. La curva del GIF baja rápido y se aplana: ahí ya no mejora.
6. **Imprimible desde el principio.** Un filtro de 4 mm deja barras de unos 8 mm como mínimo (pocos huecos, pocas
   retracciones en PETG), y un filtro de fabricación aditiva solo deja poner material sobre material a 45° o menos,
   con la pieza boca abajo. Por eso no hay soportes ni puentes largos.
7. **De píxeles a pieza.** El mapa de densidad final se suaviza, se convierte en un contorno con voladizos de 45° y se
   extruye: piel de 0,9 mm más celosía en relieve en la versión cerrada, solo celosía en la abierta.

### Características

- **Fuente ATX dentro** (150 × 86 × hasta 150 mm). Su cara trasera queda contra la pared de atrás y se atornilla desde
  fuera por los agujeros estándar ATX, con el ventilador arriba o abajo: siempre coinciden 3 o 4 tornillos.
- **Frontal de rack de 6"**: paneles de 152,4 mm, agujeros a 134,925 mm, patrón EIA (3 agujeros por U), insertos M5.
  Los paneles quedan **enrasados** en un rebaje de 3 mm: nada sobresale de los 170 mm.
- **Compatible con bay2rack**: todos los paneles y módulos de 6" de bay2rack (https://bay2rack.pages.dev/) se
  atornillan tal cual: botonera con MX, paneles ciegos, rejillas, etiquetas, pasacables, ventiladores de 40 mm,
  switches, KVM, Raspberry Pi…
- **Laterales generativos**: optimización topológica (SIMP) con cuatro casos de carga (peso de la placa y el
  disipador, empujones laterales en los dos sentidos, pulsar y enchufar en los paneles) y un filtro de fabricación
  aditiva: todas las barras se imprimen a 45° boca abajo. Sin soportes ni puentes largos.
- **Laterales cerrados o abiertos**: la versión cerrada lleva por dentro una piel lisa de 0,9 mm con la celosía en
  relieve por fuera (más rígida, la fuente no se ve). La abierta no lleva piel: más ligera y rápida, y los cables
  salen por cualquier hueco.
- **Cables**: una ventana en cada lateral detrás de los postes, un canal vertical en cada poste para los cables de la
  botonera y, en el 3U, una ventana trasera para la bahía de arriba.
- **Bahía superior del 3U**: 123,4 × 49 × 163 mm encima de la fuente, para un switch de 1U, un KVM, una Raspberry Pi,
  un patch panel o una bandeja de disco de 2,5"/3,5" (dos repisas en la pared trasera sujetan el final de la bandeja).

### Qué cabe delante de la fuente

Con una fuente de hasta 140 mm de fondo quedan 23 mm detrás de los paneles: botonera MX, paneles ciegos, rejillas,
etiquetas, pasacables y ventiladores de 40 mm. Los keystones (unos 30 mm) y los ventiladores de 25 mm no caben. Con
una fuente de 150 mm quedan 13 mm. Mejor una fuente no modular o semimodular: los cables salen hacia ese hueco.

### Material

- Insertos M5 (6,4 × 9,5 mm) para los agujeros del rack: 12 en el 2U y 18 en el 3U (solo los que uses).
- 4 insertos M3 (4,2 × 6 mm) y 4 separadores M3 macho-hembra de 6 mm para la placa ITX.
- 3 o 4 tornillos #6-32 de la fuente (6 mm) o tornillos de mano.
- Tornillos de los paneles: M5 × 10 de cabeza abombada (ISO 7380).

### Impresión

- Boca abajo, con el aro de arriba sobre la cama (ya vienen orientados). Sin soportes. Placa PEI texturizada.
- Los perfiles 3MF: A1 mini con boquilla de 0,4, Bambu PETG HF, capa de 0,24 mm, 4 perímetros, giroide al 15 %,
  costura alineada.
- Van también los STL por si usas tu perfil. Deja al menos 4 perímetros: son los que aguantan.

### Piezas de bay2rack (no van incluidas)

Los paneles y módulos de rack de las fotos y los renders son de **bay2rack** (https://bay2rack.pages.dev/), generados
con `rack_std = "6in"` y `rack_screw = "M5"`:

- **3U impreso** (de arriba abajo): una bandeja `dev1` con un disco de 3,5" (`part = "rack_module"`,
  `module_type = "dev1"`, `dev1_dims = [101.6, 26.1, 155]`), el panel `buttons` (encendido y reset con pulsadores MX
  y dos LED) y un panel `vent`.
- **Renders**: paneles `blank` y, en el 3U, la misma bandeja `dev1` con el disco.

El 3U lleva dos repisas por dentro de la pared trasera donde apoya el final de la bandeja `dev1`, para que el disco no
cuelgue solo del panel. Mete la bandeja, bájala en los colisos hasta que descanse en las repisas y aprieta.

## Perfiles de impresión (uno por 3MF)

| Archivo | Nombre del perfil | Descripción |
|---|---|---|
| `rack6_itx_bench_ATX_2U_closed.3mf` | 2U closed – A1 mini PETG 0.24 | 143.5 g, 4 h 51 min. 4 walls, 15 % gyroid, no supports, upside down. |
| `rack6_itx_bench_ATX_3U_closed.3mf` | 3U closed – A1 mini PETG 0.24 | 197.5 g, 6 h 23 min. 4 walls, 15 % gyroid, no supports, upside down. |
| `rack6_itx_bench_ATX_2U_open.3mf` | 2U open sides – A1 mini PETG 0.24 | 124.2 g, 4 h 14 min. 4 walls, 15 % gyroid, no supports, upside down. |
| `rack6_itx_bench_ATX_3U_open.3mf` | 3U open sides – A1 mini PETG 0.24 | 167.1 g, 5 h 28 min. 4 walls, 15 % gyroid, no supports, upside down. |

## Imágenes (en este orden)

- Portada: `00_cover_4x3.jpg` y `00_cover_3x4.jpg`

1. `01_3U_front.jpg` – 3U por delante, con paneles de bay2rack
2. `02_3U_back_ATX_PSU.jpg` – 3U por detrás, con la fuente ATX
3. `03_3U_part.jpg` – la pieza del 3U sola
4. `04_2U_front.jpg` – 2U por delante
5. `05_2U_back_ATX_PSU.jpg` – 2U por detrás
6. `06_2U_part.jpg` – la pieza del 2U sola
7. `07_3U_open_sides.jpg` – 3U con los laterales abiertos
8. `08_2U_open_sides.jpg` – 2U con los laterales abiertos
9. `09_real_3U_print.jpg` – el 3U impreso de verdad, con paneles de bay2rack (números de serie de la placa y del disco
   pixelados)
10. `10_real_3U_bay2rack_panels.jpg` – detalle del frontal: bandeja `dev1`, `buttons` y `vent`
11. `11_generative_process.png` – el diseño generativo, paso a paso
12. `12_iterations.gif` – las 145 iteraciones, animadas
13. `13_real_3U_back_ATX_PSU.jpg` – el 3U impreso, por detrás

Más fotos del 3U impreso:

- `20_real_3U_three_quarter.jpg` – tres cuartos
- `21_real_3U_front.jpg` – por delante
- `22_real_3U_side.jpg` – de lado
- `23_real_3U_back_ATX_PSU.jpg` – por detrás, con la fuente
