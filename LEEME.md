# Banco de pruebas ITX para fuente ATX con frontal de rack de 6" (bay2rack)

Dos ejemplos del mismo diseño, con la misma planta que el original (170 × 170 mm, cabe en la cama de 180 × 180 de la
A1 mini) y más altos para que quepa una fuente ATX (150 × 86 × 140 mm):

| | Alto | Frontal | Detrás de los paneles |
|---|---|---|---|
| **2U** | 99,9 mm | 2U de rack de 6" | 23 mm de fondo delante de la fuente (paneles finos) |
| **3U** | 144,4 mm | 3U de rack de 6" | las 2U de abajo, 23 mm; la U de arriba, una bahía de fondo completo encima de la fuente |


Laminado con el mismo perfil (A1 mini 0,4, Bambu PETG HF, capa 0,24 mm, 4 perímetros, giroide 15 %, sin soportes):

| Versión | Volumen | PETG | Tiempo |
|---|---|---|---|
| Original (SFX) | 258 cm³ | 175,5 g | 5 h 26 min |
| 2U | 136 cm³ | 143,5 g | 4 h 51 min |
| 3U | 189 cm³ | 197,5 g | 6 h 23 min |
| 2U abierto | 119 cm³ | **124,2 g** | **4 h 14 min** |
| 3U abierto | 162 cm³ | 167,1 g | 5 h 28 min |

Los perímetros en voladizo llevan 32 min en el original y unos segundos en estas (2U: 3 s; 3U: 11 s;
2U abierto: 4 s; 3U abierto: 11 s). Todas miden 170 × 170 mm de planta; de alto, 77 mm el original, 99,9 el 2U y
144,4 el 3U.

Respecto a la versión anterior, con los laterales abiertos, son +15 g y +24 min en el 2U y +26 g y +45 min en el 3U.
Casi todo es la piel de los laterales: sin ella, el 2U pesaría unos 24 g menos. Los biseles son de una sola cara a
45°: escalonados costaban 36 min más de impresión.

Comprobado en los cuatro:
- Una sola pieza estanca, de exactamente 170 × 170 mm de planta.
- Ninguna región empieza en el aire al imprimirla boca abajo.
- Cero interferencias con la fuente ATX, los paneles y la zona de los módulos.
- En el 3U, tampoco con la bandeja del disco.

**2U**

![2U: frontal, trasera y pieza sola](render_2U.png)

**3U**

![3U: frontal, trasera y pieza sola](render_3U.png)

De izquierda a derecha: el frontal con los paneles, la trasera con la fuente ATX y la pieza sola.

### Versión con los laterales abiertos

`itx_testbench_atx_2U_abierto.3mf` y `itx_testbench_atx_3U_abierto.3mf` son la misma pieza sin la piel interior de los
laterales: la celosía ocupa todo el grosor (4,5 mm) y se ve de lado a lado. Todo lo demás es igual: el frontal, la pared
trasera, el aro, los insertos y, en el 3U, las repisas del disco.

- Pesa unos 20–30 g menos y se imprime entre 37 y 55 min antes.
- Es algo menos rígida a cortante (la piel trabaja como un panel) y la fuente se ve por los lados.
- Los cables pueden salir por cualquier hueco de la celosía, no solo por la ventana.

**2U abierto**

![2U abierto: frontal, trasera y pieza sola](render_2U_abierto.png)

**3U abierto**

![3U abierto: frontal, trasera y pieza sola](render_3U_abierto.png)

## Qué cambia respecto al original

- **Fuente ATX dentro.** Se apoya en la mesa (el fondo está abierto, como en el original). Su cara trasera queda
  contra la pared trasera y se atornilla desde fuera por los agujeros estándar ATX. Hay colisos y agujeros para que entre
  con el ventilador hacia arriba o hacia abajo: siempre coinciden 3 o 4 tornillos. Los avellanados dejan 2,4 mm de
  pared, así que valen los tornillos de 6 mm que trae la fuente o unos de mano.
- **Frontal de rack de 6" con la interfaz de bay2rack** (`rack_std = 6in`): paneles de 152,4 mm, agujeros a
  134,925 mm entre centros, patrón EIA de 3 agujeros por U (6,35 / 22,225 / 38,1 mm) e insertos M5 de 6,4 × 9,5 mm.
  Todos los paneles y módulos de bay2rack se atornillan tal cual. Los paneles quedan **enrasados** en un rebaje de
  3 mm, así que nada sobresale de los 170 mm. El hueco entre postes es el `x_in` de bay2rack (123,7 mm).
- **Sin hexágonos.** Las paredes laterales y la banda trasera salen de una **optimización topológica** (SIMP, el
  método del diseño generativo) con cuatro casos de carga: el peso de la placa y el disipador, empujones laterales
  en los dos sentidos y el empuje al pulsar o enchufar en los paneles. Lleva un **filtro de fabricación aditiva**
  (Langelaar) que obliga a que todo el material se apoye a 45° como máximo con la pieza boca abajo.
  El proceso, paso a paso, en `proceso_generativo.png` (se regenera con `python src/proceso.py`).
- **Laterales cerrados con la celosía a la vista.** Cada lateral es una piel lisa de 0,9 mm por dentro (2 perímetros)
  con la celosía generativa en relieve por fuera (3,6 mm). Por dentro, la fuente ve una pared limpia; por fuera se ve
  el diseño. La piel además rigidiza el lateral a cortante, así que el conjunto es más rígido que la celosía sola.
- **Acabado**:
  - Contornos de la celosía sacados de un campo de densidad suavizado, con barras redondeadas y empalmes de 3 mm
    donde se unen entre sí y con el marco.
  - Después, una pasada a 0,2 mm devuelve los 45° exactos: el techo de cada hueco queda en punta (ojiva), sin techos
    planos al imprimir.
  - Bisel de 45° en el borde exterior de todos los huecos: 1 mm en los laterales y 0,8 mm detrás.
  - Esquinas verticales redondeadas (r 4 mm) y chaflán de 0,8 mm en los cantos de arriba y de abajo. El de la cama
    compensa además la pata de elefante.
  - Aro superior con las esquinas interiores curvas (r 30 mm) en vez de escuadras.
  - Columnas de insertos y viga frontal con los cantos achaflanados.
  - Abertura trasera de la fuente con las esquinas redondeadas.
- **Pensado para PETG rápido y robusto**: barras de unos 6 mm como mínimo, paredes finas que son casi todo perímetro,
  huecos pequeños rellenados (en PETG cada hueco es una retracción y un hilo por capa), sin puentes largos y sin
  soportes. La viga frontal es una C abierta hacia la cama.
- **Cables**: una ventana en cada lateral, detrás de los postes y bajo el aro, para llevar los cables de la fuente a la
  placa por fuera. Mide 44 mm de ancho, con la parte de arriba redondeada y la de abajo en punta (así se imprime sin
  puente). Cada poste deja un canal vertical abierto por detrás para guiar los cables de la botonera; arriba
  salen por el hueco de 6 mm entre el aro y la placa hasta el conector del panel frontal. En el 3U, una ventana
  trasera saca los cables de la bahía superior.
- **Placa ITX**: los mismos 4 agujeros que el original, con alojamiento para inserto M3 (4,2 × 6 mm) y paso de
  3,2 mm hasta abajo (sirve también tornillo y tuerca).

## Lo que cabe

- **Fuente**: ATX estándar de hasta **140 mm** de fondo con módulos de rack delante (23 mm libres tras los paneles).
  Con una de 150 mm quedan 13 mm (paneles ciegos, rejilla, etiqueta, botonera MX). Más de 150 mm no entra.
  Mejor no modular o semimodular: los cables salen hacia ese hueco.
- **Delante de la fuente** (2U entero; las 2U de abajo del 3U): `buttons` (MX), `blank`, `vent`, `label`, `cable`,
  `fan40`. Los keystones (unos 30 mm de fondo) y los ventiladores de 25 mm no caben ahí.
- **Bahía superior del 3U**: 123,4 × 49 × 163 mm (ancho × alto × fondo) encima de la fuente: `ms105g`, `uswflex`, `ux`,
  `kvm`, `pi`, `patch`, `nkvm`. Cabe un disco de 2,5" o de 3,5" en una bandeja `dev1`.

### Disco de 3,5" en el 3U

El 3U lleva dos repisas en la cara interior de la pared trasera, sobre las costillas de los tornillos de arriba de
la fuente (x = 40 y 130 mm). Ahí apoya el final de la bandeja, y el disco deja de colgar solo del panel.

1. Genera la bandeja en bay2rack con `part = "rack_module"`, `module_type = "dev1"` y `dev1_dims = [101.6, 26.1, 155]`.
   Son las medidas del disco, salvo el fondo: con 155 el túnel mide 161,6 mm y llega a las repisas.
   Deja `mount_clear` y `mount_wall` en sus valores por defecto (0,6 y 2).
2. Métela por delante. Su final queda a 1,4 mm de la pared y apoya 2,6 mm en cada repisa.
3. Las repisas están 0,4 mm por debajo del túnel. Antes de apretar los tornillos del panel, baja el módulo en los
   colisos (`panel_hole_slot = 2`) hasta que descanse en ellas.

Lo he comprobado con la bandeja real exportada de bay2rack (`build/bay2rack_dev1_hdd.stl`): no choca con nada.

- **Cables SATA**: el túnel está abierto por detrás y la ventana trasera queda justo detrás. Usa conectores
  acodados: el disco acaba a 150 mm y hasta la pared quedan 16 mm.
- **Impresión**: el canto de arriba de cada repisa (4 × 7 mm) es lo único que se imprime en el aire. Se imprime bien;
  si sale algún hilo, se quita con una cuchilla. El resto de la repisa va a 45°.

![El final de la bandeja del disco, apoyado en la repisa de la pared trasera](render_3U_apoyos_disco.png)

En los renders, la bandeja es una réplica simplificada con las mismas medidas.

## Material

- 2U: 12 insertos M5 (6,4 × 9,5) en los postes; 3U: 18. Solo hacen falta los de los agujeros que uses.
- 4 insertos M3 (4,2 × 6) + 4 separadores M3 macho-hembra de 6 mm para la placa.
- 3 o 4 tornillos #6-32 de la fuente (6 mm) o tornillos de mano.
- Tornillos de los paneles: M5 × 10 de cabeza abombada (ISO 7380), como en bay2rack.
- Los paneles se generan con bay2rack: `rack_std = "6in"`, `rack_screw = "M5"`.

## Impresión (Bambu Lab A1 mini, PETG)

- Boca abajo, con el aro sobre la cama (ya viene así). Sin soportes. Placa PEI texturizada.
- Los `.3mf` son proyectos de Bambu Studio ya laminados con: boquilla de 0,4, Bambu PETG HF, capa de 0,24 mm,
  4 perímetros, giroide al 15 %, costura alineada. Ábrelos, revisa y manda imprimir.
- Los `.stl` de `build/` son la misma pieza por si prefieres otro perfil.
- Las 4 primeras capas de los laterales son la piel y el arranque de la celosía: si la cama está bien nivelada,
  no necesitan nada especial.

## Regenerar o cambiar medidas

`src/bench.py` contiene todo (Python 3.12 con los paquetes de `requirements.txt`: `pip install -r requirements.txt`):

```
python src/bench.py 2      # 2U
python src/bench.py 3      # 3U
python src/slice.py build/itx_testbench_atx_2U_print.stl . itx_testbench_atx_2U.3mf
python src/render.py 2 3   # imágenes con Blender 5 (Cycles); necesita build/stats.json

python src/bench.py 3 --abierto   # la versión con los laterales abiertos (igual con 2)
python src/slice.py build/itx_testbench_atx_3U_abierto_print.stl . itx_testbench_atx_3U_abierto.3mf
python src/render.py 2 3 --abierto
```

Los parámetros están al principio:
- Holguras, tornillos, espesores y fondo de la fuente.
- `VF_SIDE` / `VF_REAR`: fracción de material de la optimización.
- `RMIN`: grosor mínimo de las barras.
- `T_SKIN` / `T_TRUSS`: piel y relieve de los laterales.
- `BEVEL_SIDE` / `BEVEL_REAR`: biseles. `R_CLOSE`: empalmes. `CORNER_R` / `EDGE_C`: esquinas y chaflanes.
- `DEV1_D` y `LEDGE_*`: las repisas del disco.

La optimización tarda unos minutos y se guarda en `build/*.npz`; bórralos para repetirla.

Diseño nuevo: del original solo se conservan las medidas exteriores en planta y la posición de los agujeros ITX, que
son estándar.
