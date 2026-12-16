# Inventario de clients bottler por embotelladora

Responde, por embotelladora: **¿tiene canal moderno?, ¿tiene tradicional?** (solo puntos de venta con lat/long), **fecha
del dato**, **dónde está el archivo** y **cómo se distribuye** por canal y subcanal (JSON). Entrega de referencia:
`outputs/20261124_clients_bottler_mx/`.

- Comando: `uv run python -m src.main inventario --pais mx [--embotelladores arca,femsa]` (~1 min, solo lectura).
- Prompt listo para Claude Code: [`prompts/inventario-clients-bottler.md`](../prompts/inventario-clients-bottler.md).
- Metodología y conocimiento de las bases: skill `dwh-navegacion` → [`clientes-mx.md`](../.claude/skills/dwh-navegacion/clientes-mx.md).
- Requisito: SPEC RF-15. Pruebas: `tests/test_arnes.py`, clase `Inventario`.

---

## 1. Arquitectura

```mermaid
flowchart LR
  U(["Usuario / Claude Code"]) -->|"inventario --pais mx"| M["src/main.py"] --> X["runtime/executor.py<br/>bitácora state/corridas.jsonl"]
  X --> I["src/tools/inventario.py"]
  CFG["src/config/inventario.py<br/>BASES · SIN_DATOS · NOMBRES"] --> I
  I -->|"leer(): descarga completa, solo lectura"| B["src/tools/blob.py"] --> AZ[("Azure Blob<br/>prospecting-data")]
  I -->|"columnas() · _num() · fecha_dato() · CAJA"| R["src/tools/rastreo.py"]
  I --> MED["medir()<br/>por base"] --> EL["elegir()<br/>base principal por canal"] --> RES["resumir()<br/>Resumen + JSON"] --> V{"verificar()"}
  V -->|"OK"| OUT[["outputs/{AAAAMMDD}_clients_bottler_{pais}/<br/>clients_bottler_{pais}.xlsx · .json"]]
  V -->|"ERROR · WHY · FIX"| FAIL["código 1<br/>(queda en la bitácora)"]
  XL["cadenas_excel.banner · excel._tabla<br/>(marca Kin)"] --> OUT
```

| Pieza | Responsabilidad | No hace |
|---|---|---|
| `src/config/inventario.py` | Qué bases se leen y cómo se lee su canal (`columna`, `moderno`, `tradicional`, `como`, `subcanal`); embotelladoras sin datos | No tiene lógica |
| `inventario.leer` | Baja el archivo completo (parquet o CSV con separador detectado) | No escribe en el blob |
| `inventario.medir` | Filtra lat/long válida en la caja del país y cuenta moderno/tradicional/subcanal | No elige ni decide |
| `inventario.elegir` | Base principal por canal = más PdV con lat/long (empate → más reciente) | — |
| `inventario.resumir` | Arma Resumen (una fila por embotelladora) y el JSON | No inventa: sin base → "No" o "No hay datos" |
| `inventario.verificar` | Chequeo pasa/falla del resultado (ver §4) | — |
| `inventario._excel` | Excel con marca Kin: Resumen, Distribución JSON, Bases revisadas | No lleva coordenadas |
| `rastreo` (reusado) | Detecta columnas lat/lon/id/canal, convierte números, saca la fecha de la ruta | — |

## 2. Flujo de datos (qué pasa con cada base)

1. `leer(cont, ruta)` → DataFrame completo.
2. `rastreo.columnas` encuentra `lat`, `lon`, `id` (evita columnas que contienen "long" y no son longitud).
3. Solo se quedan las filas con lat/long dentro de la caja del país (`rastreo.CAJA["mx"]`: lat 14–33, lon −119 a −86).
4. Sobre esas filas: `value_counts` de la columna de canal → moderno = suma de los valores de `moderno`; tradicional
   = suma de los valores de `tradicional` (o todas las filas si es `"*"`, cuando el nombre del archivo lo dice).
5. `fecha_dato(ruta)`: AAAAMMDD, aaaa_mm_dd, dd_mm_aaaa, mm_dd_aaaa, mmddaaaa, AAAAMM, "Ene 2026".
6. Por embotelladora: `elegir` la base principal de cada canal → fila del Resumen + JSON.
7. `verificar` → `VERIFICACIÓN OK` o errores con salida 1.

## 3. Paso a paso para una persona nueva

### 3.1 Preparar (una vez)
1. `uv sync`
2. `.env` con `AZURE_STORAGE_CONNECTION_STRING` (copiar de `.env.example`; pedir la cadena al equipo, nunca pegarla en
   código ni en un chat).
3. `uv run python -m unittest discover -s tests -t .` → debe decir `OK`.

### 3.2 Correr
```bash
uv run python -m src.main inventario --pais mx
```
Hecho = la última línea dice `VERIFICACIÓN OK` y existen `outputs/<hoy>_clients_bottler_mx/clients_bottler_mx.xlsx` y
`.json`. Con Claude Code: pegar el bloque de `prompts/inventario-clients-bottler.md`.

### 3.3 Leer el resultado
- **Resumen**: una fila por embotelladora. "Sí · n" = n PdV con lat/long de ese canal; "(inferido)" = sin la palabra
  moderno (cadenas): POR VERIFICAR. "No hay datos" = la embotelladora no tiene archivos (con la razón en el path).
- **Distribución JSON**: lo mismo que `clients_bottler_mx.json`.
- **Bases revisadas**: todas las bases leídas, con columna de canal y cómo se decidió. El Resumen sale de aquí.

### 3.4 Agregar una base nueva (p. ej. llegó un crudo nuevo de Femsa)
1. Ubicarla sin recorrer el blob entero: `walk_blobs(name_starts_with="drop_zone/ko/mx/femsa/", delimiter="/")` nivel
   por nivel, o el manifiesto del rastreo (`data/rastreo/mx/oxxo/manifiesto.json`).
2. Ver sus columnas de canal y valores (cabecera + `value_counts` de las candidatas).
3. Agregar una entrada en `src/config/inventario.BASES` con `emb, cont, ruta, columna, moderno, tradicional, como,
   subcanal`.
4. Correr el comando; si la base trae más PdV de un canal, pasa a ser la principal sola.
5. Anotar en `clientes-mx.md` (sección del inventario) qué cambió.

### 3.5 Agregar un país
Agregar `BASES["gt"] = [...]` (y `SIN_DATOS["gt"]` si aplica) y la caja del país en `rastreo.CAJA`. Correr
`inventario --pais gt`.

### 3.6 Embotelladora sin datos
Agregarla a `SIN_DATOS[pais]` con la razón (qué se buscó, dónde y cuándo). Sale en el Resumen como "No hay datos",
nunca como 0.

## 4. Verificación y errores

`verificar()` falla si:
- moderno + tradicional > PdV con lat/long, o con lat/long > filas;
- una base no tiene ninguna lat/long válida;
- la columna de canal configurada no existe en el archivo;
- falta una embotelladora pedida en el Resumen;
- un "Sí · n" del Resumen no sale de ninguna base revisada.

Cada error trae `ERROR · WHY · FIX`. Errores típicos:

| Mensaje | Causa probable | Arreglo |
|---|---|---|
| `no tiene la columna de canal` | El proveedor renombró la columna | Corregir `columna` en `BASES` |
| `no trae ninguna lat/long válida` | Extracto NSR sin coordenadas o columnas lat/lon con otro nombre | Quitar la base o revisar `rastreo.cfg.COL_LAT/COL_LON` |
| `falta <emb> en el Resumen` | Se pidió una embotelladora sin bases ni `SIN_DATOS` | Agregar su base o su razón |
| `PermissionError` al guardar | Excel abierto en Windows | Se guarda copia con la hora; borrarla al final |

## 5. Resultado de referencia (2026-11-24)

| Embotelladora | Moderno (PdV con lat/long) · fecha | Tradicional · fecha |
|---|---|---|
| Arca | 34,529 · 2026-09-24 | 261,948 · 2026-07-02 |
| Bepensa | 3,632 · 2026-05 | 36,774 · 2026-05 |
| Femsa | 81,026 · 2026-04 | 660,643 · 2026-04 |
| Rica | No | 51,773 · 2026-07-08 |
| Colima | 519 · 2025-02-19 | 6,937 · 2026-07-13 |
| CDF | 5,266 (inferido) · 2025-10-21 | 32,552 · 2026-04-13 |
| Nogales (BRN) | No hay datos | No hay datos |

## 6. Límites conocidos (POR VERIFICAR)

- Moderno **inferido** (CDF `CADENA TIENDAS CONVE`, Arca `clean_Mexico_ARCA` Tiendas de Conveniencia + Autoservicios)
  no es una etiqueta del embotellador.
- Rica: 254 "MINISUPER Y TIENDA DE CONVENIENCIA" sin canal macro.
- Femsa "Modern" incluye RSR tacos, hoteles y gimnasios, no solo tiendas.
- Colima y CDF: el moderno solo está en bases de 2025.
- Arca moderno: el extracto NSR trae coordenada en 35,370 de 633,832 filas.
- Las bases están fijas en config: si llega un archivo nuevo, hay que agregarlo (§3.4); el comando no lo descubre solo.
