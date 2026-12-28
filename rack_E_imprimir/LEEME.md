# Rack E (giroide, cerrado) para la A1 mini

Rack de 10" (6U) en 4 piezas y de 6" (4U) en 2. Está cerrado por los lados, el suelo y la trasera; ventila por el techo
de giroide y por la rejilla de 120 mm, donde se puede atornillar un ventilador.

![Despiece del rack E](../rack_E_despiece_vista.jpg)

De izquierda a derecha: el de 10" por delante y por detrás, el de 6" y el detalle de una unión.

## Piezas

| Archivo | Se imprime |
|---|---|
| `rack10_E_inferior_izquierda` / `_derecha` | tal cual, con el suelo en la cama |
| `rack10_E_superior_izquierda` / `_derecha` | boca abajo, con el techo en la cama (ya vienen giradas) |
| `rack6_E_inferior` | con el suelo en la cama |
| `rack6_E_superior` | boca abajo |

Los `.3mf` son proyectos de Bambu Studio ya laminados: A1 mini, boquilla de 0,4, Bambu PETG HF, capa de 0,24 mm,
4 perímetros, giroide al 15 %, sin soportes, placa PEI texturizada. Los `.stl` son las mismas piezas ya orientadas.

| Pieza | Gramos | Tiempo |
|---|---|---|
| 10" inferior izquierda | 221 | 8 h 26 min |
| 10" inferior derecha | 235 | 8 h 43 min |
| 10" superior izquierda | 249 | 10 h 20 min |
| 10" superior derecha | 264 | 10 h 40 min |
| **10" total** | **970** | **38 h 09 min** |
| 6" inferior | 272 | 11 h 07 min |
| 6" superior | 315 | 12 h 37 min |
| **6" total** | **587** | **23 h 44 min** |

Bambu Studio puede avisar de «regiones flotantes» en las piezas del 6": son motas de 0,2 mm donde el giroide toca
la cara exterior, demasiado pequeñas para imprimirse. Comprobado capa a capa: no hay islas reales. Los únicos puentes
son los huecos de los tacos (Ø10,6) y la ranura de cables (50 mm). Imprime sin soportes.

## Versión ligera

Pesa un 28 % menos que la primera (1557 g frente a 2164 g los dos racks) sin tocar nada de lo que trabaja: postes,
travesaños, carriles, cintura, columna, uniones y perfil de impresión son los mismos. Solo adelgaza lo que cierra:
- Laterales: en vez de una piel de 2 mm por detrás del giroide, una pared de 1 mm en el fondo de sus huecos; el
  giroide es algo más fino (chapas de 0,7 a 1,8 mm) y menos profundo (8,6 mm).
- Trasera y suelo de 1,2 mm (antes 3 y 3,2); la trasera sigue rigidizada por la cintura y, en el 10", la columna.
- Techo de giroide de 6,5 mm (antes 9).
- Por dentro, la cintura y el bloque del asa sobresalen de la pared fina con caras a 45°, para imprimirse sin soportes.

## Material

| | 10" | 6" |
|---|---|---|
| Tornillo M3 × 12 avellanado (DIN 7991) | 18 | 8 |
| Inserto M3 (agujero Ø4,0 × 6) | 18 | 8 |
| Inserto M5 de los agujeros del rack (Ø6,4 × 9,5), delante y detrás | hasta 72 | hasta 48 |
| Taco de goma adhesivo Ø10 | 4 | 4 |
| Ventilador de 120 (opcional) y 4 tornillos | 1 | 1 |

## Montaje

1. Insertos M5 en los postes (solo los que vayas a usar) e insertos M3 en las lengüetas: las que bajan por dentro
   de las piezas de arriba y, en el 10", las de la mitad derecha (columna trasera y travesaños delanteros).
2. 10": une las dos mitades de abajo; la derecha entra desde arriba, con su lengüeta por detrás de la izquierda. Pon
   un tornillo desde delante en el travesaño de abajo y tres desde atrás en la columna. Haz lo mismo con las dos
   mitades de arriba: un tornillo delante, en el travesaño de arriba, y tres atrás.
3. Apila la parte de arriba sobre la de abajo: sus lengüetas bajan por dentro de los laterales y de la trasera.
   Atornilla tres tornillos por lateral desde fuera y los de la cintura trasera (4 en el 10", 2 en el 6").
4. Tacos de goma en los cuatro huecos de abajo. Si pones el ventilador, se atornilla encima de la rejilla, por los
   cuatro agujeros.

Las caras de los solapes llevan 0,2 mm de holgura; las juntas planas (postes y costuras) van a tope.

## Cambios respecto a las imágenes de propuestas

- El asa ya no atraviesa la pared: es un hueco de 11 mm de fondo con el labio plano arriba y la cara de abajo a 45°.
  Así el rack queda cerrado de verdad y la pieza de arriba se imprime boca abajo sin soportes.
- En el 10" la ranura de cables de la trasera son dos (una por mitad), para que el corte central no las deje en voladizo.
- Una cintura maciza de 16 mm alrededor del corte, donde van los solapes, con caras a 45° por dentro.

## Regenerar

```
python src/rack_e.py 10 6               # piezas -> rack_E_imprimir/*.stl
python src/rack_e.py 10 6 --solo-laminar  # .3mf laminados con Bambu Studio
python src/rack_e_render.py             # rack_E_despiece.png
```
