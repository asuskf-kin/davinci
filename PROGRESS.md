# Progreso y handoff

Al iniciar una sesión (plantilla T5 de `harness-prompting`): leer este archivo y `DECISIONS.md`, correr
`uv run python -m unittest discover -s tests -t .` y seguir desde "Siguiente mejor paso".

## Handoff 2026-12-23

### Completado
- **Auditoría de prompts** (`/doctor prompt-audit`, modelo Opus 5.6) aplicada a `CLAUDE.md` y 13 skills del proyecto. Solo
  texto: ningún `.py` cambió. Lo que más importa:
  - `customer-potential-kin`: el slide 14 trae el mapa de Femsa Venezuela si no se pasa `--map-image`, y sin `canal` el
    deck sale rotulado "Canal tradicional".
  - `cadenas-retail`, `pitch-hook-kin`, `CLAUDE.md`: el hook Mérida vs CDMX ya no compara revenue por tienda (11 vs 12 meses).
  - `banner-design`: sin las skills y scripts que no existen; `ui-ux-pro-max`: reglas largas movidas a `references/`.

### Roto o sin verificar
- **Pruebas sin correr**: el hook `scan-secrets.sh` de un plugin agota su tiempo y bloquea todo comando de Bash en Claude
  Code. Correrlas a mano antes del merge.
- `customer-potential-kin`: no se generó un deck de prueba. `references/insight-slides.md` sigue
  describiendo el slide 12 anterior y `csv-schema.md` no lista `canal` ni `pais`. `clientes-mx.md:35` dice que
  una sola base de Arca trae moderno, pero la línea 37 y `src/config/inventario.py` tienen otra.
- Decks de Customer Potential hechos con la plantilla del 2026-10-23: revisar mapa del slide 14 y rótulo de canal.

### Siguiente mejor paso
- Arreglar el tiempo de espera del hook, correr las pruebas y generar un deck de moderno con `canal` y `--map-image`.

## Handoff 2026-12-02

### Completado
- **Clients bottler de Embonor Chile**: búsqueda en todo el blob → 9 bases distintas con lat/long (resto copias,
  sin coordenadas o no-clientes) → `outputs/20261202_clients_bottler_embonor_cl/` (Resumen, Distribución JSON,
  Sin lat-long, Descartados + `.json`). Detalle y paths en `dwh-navegacion/clientes-cl.md`.
- `rastreo.CAJA["cl"]` (Chile continental) agregado.

### Roto o sin verificar
- Embonor no tiene `BASES["cl"]` en `src/config/inventario.py`: el inventario de Chile se hizo por script, no con el comando.
- NSR UAT 202608 de Embonor trae estados de Bolivia: POR VERIFICAR si mezcla operaciones de Embonor Bolivia.
- Andina Chile no inventariada. Pruebas tras `CAJA["cl"]`: 19 OK.

### Siguiente mejor paso
- Si se repite: agregar Embonor a `inventario.BASES["cl"]` (maestra 2025-11 = tradicional y comer y beber) y correr
  `inventario --pais cl`.

## Handoff 2026-12-01

### Completado
- **Clients bottler de CDF**: 38 fuentes con "cdf" → 7 bases distintas con lat/long (resto copias) →
  `outputs/20261201_clients_bottler_cdf_mx/` (Resumen, Plantas, Distribución JSON, Descartados + `.json`).
  Detalle y paths en `clientes-mx.md` → "Todas las bases de clientes de CDF".
- **Inventario**: moderno de CDF = todos los subcanales de cadena (5,266, antes 3,910). Corrida 2026-12-01:
  `VERIFICACIÓN OK` → `outputs/20261201_clients_bottler_mx/`. Pruebas: 19 OK.

### Roto o sin verificar
- Nombres de las plantas de CDF (`Localidad Carga` trae solo códigos) y si "embotelladores del CDF" se refería a eso.
- Hojas del Excel de CDF distintas del Resumen: no revisadas como imagen.

### Siguiente mejor paso
- Pedir a CDF el catálogo de `Localidad Carga` (código → planta) y una base 2026 con cadenas.

## Handoff 2026-11-24

Escrito desde la salida real de las pruebas y de la última corrida (`state/corridas.jsonl`), no de memoria.

### Completado
- **Comando `rastreo`** (`src/tools/rastreo.py`, `src/config/rastreo.py`): inventario de OXXO y sus variantes en las 482
  fuentes de clientes MX → `outputs/20261119_rastreo_oxxo_mx/`. ~26,273 OXXO únicos en bases de clientes.
- **`cadenas.clasificar` corregido**: alias exacto al juntar palabras, aproximado con largo ±1, COSTO fuera de Costco.
  Femsa/Bepensa moderno sin cambios; Arca tradicional Walmart 21→8.
- **Comando `inventario`** (`src/tools/inventario.py`, `src/config/inventario.py`): clients bottler por embotelladora
  (moderno/tradicional con lat/long, fecha, path, JSON) + `verificar()` → `outputs/20261124_clients_bottler_mx/`.
  Última corrida: código 0, 45.5 s, `VERIFICACIÓN OK`.
- **Fecha `aaaa_mm_dd`** en `rastreo.fecha_dato` (Colima `…_2025_02_19` salía como 2025-02).
- **Documentación**: `docs/inventario-clients-bottler.md` (arquitectura, paso a paso, errores),
  `prompts/inventario-clients-bottler.md`, `clientes-mx.md` (metodología), SPEC RF-15, CLAUDE.md, README, DECISIONS.md.
- **Pruebas**: 19 OK (`uv run python -m unittest discover -s tests -t .`).

### Roto o sin verificar
- Sin commit: todo el trabajo de 2026-11-18 a 2026-11-24 está en el árbol de trabajo (los commits los hace el usuario).
- Hojas "Distribución JSON" y "Bases revisadas" del Excel del inventario: no se revisaron como imagen (sí el Resumen).
- Moderno inferido de CDF (5,266, todos los subcanales de cadena) y de Arca `clean_Mexico_ARCA` no confirmado con el embotellador.
- Rica: 254 "MINISUPER Y TIENDA DE CONVENIENCIA" sin canal macro (POR VERIFICAR).
- Walmart: la regex `SUPER\s?CENTER` cuenta "SUPER CENTER" sin marca como Walmart (abierto a propósito).
- `outputs/20261124_clientes_nogales_mx/clientes_nogales_mx - copia.xlsx` es una copia del usuario; no se tocó.

### Siguiente mejor paso
- Pedir a BRN (Nogales) su base de clientes con pos_id + lat/long + canal; al llegar, agregarla a
  `src/config/inventario.BASES` y quitarla de `SIN_DATOS`.
- Confirmar con CDF y Colima si existe una base 2026 con canal moderno.
- Opcional: que `inventario` avise si hay en `drop_zone/ko/{pais}/{emb}/` un archivo más nuevo que los de `BASES`.

### Decisiones tomadas
Ver `DECISIONS.md` (2026-11-19 a 2026-11-24).
