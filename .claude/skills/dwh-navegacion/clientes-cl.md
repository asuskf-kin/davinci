# Clientes bottler en Chile (Embonor)

Búsqueda en todo el blob (49 contenedores, por niveles con `walk_blobs`) el 2026-12-02. Entregable:
`outputs/20261202_clients_bottler_embonor_cl/` (Excel: Resumen, Distribución JSON, Sin lat-long, Descartados + `.json`).
Chile tiene dos embotelladoras en el DWH: **Embonor** (centro-sur y norte) y **Andina** (solo esta tiene carpeta en
`ko-customer-potential-service/…/chl/andina`). Andina no se inventarió todavía.

## Cómo clasifica Embonor el canal

- Columna `pos_costumer_type` (maestra) / `Clientes - Canal MKT` (bases 2025): **TRADICIONAL** (almacenes, botillerías,
  minimarket-autoservicio) y **COMER Y BEBER** (on premise: restaurantes, fast food, bares).
- **Ninguna base de Embonor trae canal moderno** (cadenas/supermercados): ¿Moderno? = 0 por dato, no por falta de base.
  `MINIMARKET-AUTOSERVICIO` (≈440–680) está dentro de TRADICIONAL según el propio embotellador.
- Caja de coordenadas Chile continental: `rastreo.CAJA["cl"]` = lat −56…−17, lon −76…−66 (Isla de Pascua fuera).

## Bases distintas con lat/long (PdV con coordenada válida)

| Fecha | Base | Con lat/long | Tradicional | Comer y beber |
|---|---|---|---|---|
| 2025-11 | `prospecting-data/drop_zone/ko/cl/embonor/clients_bottler/202511/clientes_embonor_chile_clean_activos.csv` (maestra de activos; copias en `raw-data/chile/embonor/Clientes_Clean/` y `processed-data/…/Segmentation + SOM Nov 2025/`) | 57,552 | 45,171 | 12,381 |
| 2026-11-13 | `bronze/ko/cl/embonor/clients/20261113/…_tradicional_validos.parquet` (de la maestra 2025-11) | 44,609 | 44,609 | 0 |
| 2026-11-13 | `silver/ko/cl/embonor/clients/estandar_traditional/20261113/…_sin_franquicias.csv` (= `ko-raw-data/cl_embonor_20261113/`) | 44,521 | 44,521 | 0 |
| 2025-10 | `raw-data/chile/embonor/data_actualizada_nov_5_2025/ULTRA - OCtubre 2025/Base Clientes.xlsx` (**coordenadas sin punto decimal**: dividir entre 1e6) | 66,519 | 66,519 | 0 |
| 2025-08-22 | `processed-data/chile/embonor/clients.csv` (= ACTIVO de la Ultrasegmentación; `clientes_embonor.csv` 2025-07-03 igual) | 57,259 | 44,978 | 12,281 |
| 2025-07 | `bronze/ko/CL/Embonor/Clientes_Embonor_Chile_Bottler_202507_On_Premise_Tradicional.csv` (solo comer y beber de la anterior) | 12,281 | 0 | 12,281 |
| 2025-07-16 | `prospection-datacleaning/embonor_Chile_20250716/clients_base/Clientes_Embonor_Chile.csv` (= KOE consolidada xlsx, 111,370 filas, coma decimal) | 93,006 | 68,432 | 24,574 |
| 2025-06-26 | `raw-data/chile/embonor/Ultrasegmentacion - Clientes KO.xlsx` (activos 57,259 + sin estado 54,077) | 111,336 | 80,759 | 30,577 |
| 2025-06-25 | `ko-raw-data/embonor_ch/geodata/data_to_altscore_embonor_ch.csv` (subconjunto para AltScore) | 26,702 | 20,354 | 6,348 |

Más PdV = Ultrasegmentación 2025-06 (incluye no activos). Más reciente con los dos canales = maestra 2025-11.

## Bases de clientes SIN lat/long (no sirven para mapa)

- `drop_zone/ko/CL/Embonor/clients_Chile_Embonor_11_09_2026.parquet` (NSR, 59,021, canal `Unassigned`) y
  `ko-cleaned-data/Embonor/CL/Tradicional/20260916/client/` (mismos pos_id, con canal): latitude/longitude vacías.
- `bronze/ko/CL/Embonor/…NSR_UAT_202608_On_Premise_Tradicional.csv` (12,658): sin coordenadas, dice "Traditional" en
  `chnl_lcl_hier_4_l4_desc` siendo on premise, y trae estados de **Bolivia** (Tarija, Santa Cruz): POR VERIFICAR.
- `processed-data/chile/embonor/Clientes NSR - Ventas ARTDS/…V2.csv` (Ship To Latitude vacía), `emb_ch_clean_clients_cluster_fixed.csv`.

## No son clientes del embotellador

Dataplor (`*/dataplor/*`, `prospection-datacleaning/embonor_CHL_20261130*`), Datamatch (`Prospeccion Segunda Iteracion/`),
`ko-ontrade-data/prospection/embonor_chile/` (DS_ID de lugares públicos), ventas ULTRA `1.csv … 9.csv` y
`ko-cleaned-data/…/{sales,output,join}`.

## Trampas

- `processed-data/chile/embonor/clientes_embonor.csv`: cada fila viene entre comillas → pandas lo lee como una columna.
- KOE consolidada: lat/long con coma decimal (`-36,807381`); `rastreo._num` lo resuelve.
- `Clientes_Clean/…Activos.csv` de raw-data trae `pos_channel` duplicado (`pos_channel.1` = subcanal).
