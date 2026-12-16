# Clientes MX: dónde están, qué canal traen y si tienen coordenadas (inventario 2026-11-18)

Barrido de solo lectura en toda la cuenta de Azure, buscando archivos con `pos_id` + lat/long + canal **moderno**.
Las cifras son de ese día; si pasó tiempo, volver a listar antes de prometer.

## Linaje de `altscore_traditional` (MX)

`drop_zone/ko/mx/{emb}/clients_bottler/{AAAAMM}/<crudo>` → `bronze/ko/mx/{emb}/clients/20261111/…_tradicional_validos.parquet`
→ `silver/ko/mx/{emb}/clients/altscore_traditional/20261111/…_sin_franquicias.csv`. El metadata JSON de cada capa trae
`origen` y `trazabilidad` (entran/quedan/salen y por qué): leerlo antes de abrir el crudo.

| emb | crudo de origen | ¿trae moderno? |
|---|---|---|
| femsa | `clients_bottler/202604/clients_femsa_mx_raw_202604.parquet` | **Sí**: `Channel_Macro_Group=Modern` 81,026 (+53,686 sin canal) |
| bepensa | `clients_bottler/202607/clients_conventas_bepensa_mx_topochico_20260702.csv` | No (100% Tradicional). El moderno de Bepensa está en **otro** crudo: `202605/clients_bepensa_mx_raw_202605.parquet` |
| colima | `clients_bottler/202607/clientes_colima_tradicional_mx_20260713.csv` | No |
| rica | `clients_bottler/202607/clients_conventas_rica_mx_topochico_20260709.csv` | No hay etiqueta moderno (254 "MINISUPER Y TIENDA DE CONVENIENCIA", POR VERIFICAR) |

Arca y Nayar no tienen `altscore_traditional` (Arca solo `estandar_traditional`).

## Moderno con etiqueta explícita + pos_id + lat/long

| emb | archivo | moderno (con coord) | notas |
|---|---|---|---|
| **femsa** | `prospecting-data/drop_zone/ko/mx/femsa/clients_bottler/202604/clients_femsa_mx_raw_202604.parquet` (= `2026_04/clients/Clients_Femsa_Mx_Raw_202604.parquet`, = `silver/prospection/mx/femsa/202604/Clientes/femsa_mexico_clients_cleaned_20260410.csv`) | 81,026 (81,026) | "Modern" incluye RSR tacos/hamburguesas, hoteles, gimnasios, no solo tiendas. Validado en `bronze/ko/mx/femsa/clients/20261029` |
| **bepensa** | `prospecting-data/drop_zone/ko/mx/bepensa/clients_bottler/202605/clients_bepensa_mx_raw_202605.parquet` (= `2026_05/clients/…`) | 3,641 (3,632) | `pos_channel=Moderno`: conveniencia 2,892, autoservicios 749. Validado en `bronze/…/20261030` |
| colima (legado) | `prospecting-data/raw-data/mexico/Colima/mexico_colima_clients_clean_2025_02_19.csv` (= `processed-data/mexico/…/Colima tercera iteracion/mexico_colima_clients_clean_v3.csv`, `Plan Centinela/Colima/Clientes/Colima_Clients_20251104.csv`) | 519 (519) | `pos_channel=CM CANAL MODERNO` (CAD CONVENIENCIA 400, farmacias de cadena 79). Base de 2025 |
| nayar (legado) | `prospecting-data/raw-data/mexico/Nayar/mexico_nayar_clients.csv` | 906 (712) | `pos_channel=MODERNO`; versión limpia en `processed-data/mexico/…/Nayar/Old 2024/mexico_nayar_clientes_clean.csv` (672). Base de 2024 |
| arca GDL | `prospecting-data/silver/prospection/mx/arca_continental/202607_Guadalajara/Clients/clientes_clean_arca_guadalajara_20260618.csv` | 1,770 (1,770) | `pos_consumer_type=MODERNO`; solo territorio Guadalajara |

## Moderno inferido (sin la palabra "moderno": cadenas, autoservicio, club, hiper) — POR VERIFICAR

- **Arca**: `prospecting-data/processed-data/mexico/Resultados Operaciones/Arca/Prospeccion_arca_mx_Noviembre_2025/Clientes/clean_Mexico_ARCA.csv`
  (368,045 filas, id = `Cliente`, `Latitud/Longitud`; `Sub Canal ISSCOM` = TDC de cadena 24,798, farmacias de cadena 3,730,
  bodegas de autoservicio 1,418, hiper 666… ≈34,035). Es la única base de Arca con moderno; todas las demás de Arca
  (`clients_complete_arca_mx_20260702`, ARTDs, SOM, `kin_customers`) son solo tradicional.
- **Arca NSR** `drop_zone/ko/mx/arca/2026_09/Clientes/clients_Mexico_Arca_Continental_24_09_2026.parquet`: taxonomía global
  (`business_category=Chain Convenience Store` 34,997, 26,314 con coord); solo 35,370 de 633,832 filas con coordenada.
- **CDF**: `processed-data/mexico/Resultados Operaciones/CDF/Segmentacion/Oct 2025/Clientes/Clientes_CDF_Final_Total_20251021.csv`
  (= `prospection-datacleaning/CDF_MX_20251022/clients_base/…`): 5,266 de cadena (conveniencia 3,910, farmacias 665…; detalle en "Todas las bases de clientes de CDF").
- **Femsa en el servicio CP**: `ko-customer-potential-service/processed_data/mex/femsa_bodyarmor/20261029/data_used/clients.csv`
  (`business_category` TDC CADENA, autoservicios, hiper…; id = `id`, `latitude/longitude`) = insumo del modelo, no maestra.
- **Nayar NSR** `drop_zone/ko/mx/nayar/202606/Clientes/Clients_Nayar_MX_NSR_202606.parquet`: `trade_channel_macro=KA` 459 (358 con coord).

## Comando `rastreo` (2026-11-19): inventario de una cadena en TODAS las fuentes

`uv run python -m src.main rastreo --pais mx --cadena oxxo [--solo procesar|inferir]`.
- **Procesar:** revisa 482 fuentes una por una. Las que tienen nombre y lat/long las guarda en `data/rastreo/mx/oxxo/` y anota el avance en un manifiesto, así que se puede retomar.
- **Inferir:** trabaja solo con lo procesado y genera `outputs/{fecha}_rastreo_oxxo_mx/rastreo_oxxo_mx.xlsx`.
- **Reglas** (en `src/config/rastreo.py`):
  - Cuenta siempre el nombre **exacto** (OXXO, "O X X O", 0XX0, OXXO12605).
  - OXO, OXX, OXXXO, OX y los nombres a una letra de distancia (MOXXO, OTXO, EXXO) **solo cuentan si el canal da pista** (TDC CADENA, conveniencia de cadena). Revisado con los datos: sin esa pista son tiendas de barrio que imitan el nombre.
- **Tipo de fuente:**
  - `BC_TDC_*` / SweatPoints, `TiendasConveniencia_*` (Plan Centinela), `TDC/tdc_mexico.csv` y `mexico_all` son **listados de prospección o de proveedor**, no clientes del embotellador. Se reportan aparte.
  - Rica solo tiene OXXO en esos listados (771); en su base de clientes no hay ninguno.
- **Fechas en la ruta:** pueden venir como AAAAMMDD, AAAAMM, dd_mm_aaaa, **mm_dd_aaaa** (`…_08_14_2025` = 2025-08-14), mmddaaaa (`12012025`) o "Ene 2026". Si no hay ninguna, se usa la fecha de carga. El reporte las escribe siempre como AAAA-MM-DD.
- **Resultado del 2026-11-19** (OXXO únicos estimados, celdas H3 res 10):
  - **En bases de clientes:** ~26,273. Arca 11,852, Femsa 10,251, CDF 2,905, Bepensa 1,205, Nayar 483 y Colima 309.
  - **Sumando los listados nacionales:** ~33,246. `tdc_mexico.csv` sola trae 33,208 registros en 25,399 celdas.
- **Saltados por tamaño** (más de 400 MB): agregados de ventas, `BC_TDC_*` nacionales y los `join` de `ko-cleaned-data`. Ninguno es una maestra de clientes.

## OXXO con lat/long (por nombre con `cadenas.clasificar`, 2026-11-18)

| emb | archivo | OXXO | con coord | Gas |
|---|---|---|---|---|
| Femsa | `drop_zone/ko/mx/femsa/clients_bottler/202604/clients_femsa_mx_raw_202604.parquet` | 10,863 | 10,863 | 272 |
| Arca | `drop_zone/ko/mx/arca/2026_09/Clientes/clients_Mexico_Arca_Continental_24_09_2026.parquet` (NSR) | 12,405 | 12,405 | 138 |
| Arca | `processed-data/mexico/…/Prospeccion_arca_mx_Noviembre_2025/Clientes/clean_Mexico_ARCA.csv` (sin `pos_id`; id = `Cliente`) | 10,120 | 10,120 | 117 |
| Arca GDL | `silver/prospection/mx/arca_continental/202607_Guadalajara/Clients/clientes_clean_arca_guadalajara_20260618.csv` | 898 | 898 | 7 |
| CDF | `processed-data/mexico/…/CDF/Segmentacion/Oct 2025/Clientes/Clientes_CDF_Final_Total_20251021.csv` | 1,468 | 1,468 | 44 |
| Bepensa | `drop_zone/ko/mx/bepensa/clients_bottler/202605/clients_bepensa_mx_raw_202605.parquet` | 1,164 | 1,163 | 26 |
| Nayar | `drop_zone/ko/mx/nayar/202606/Clientes/Clients_Nayar_MX_NSR_202606.parquet` | 429 | 392 | 7 |
| Colima | `drop_zone/ko/mx/colima/2026_04/clients/Colima_mx_clients_raw.parquet` | 183 | 182 | 0 |

- **Sin coordenadas**, aunque traen los OXXO por nombre: Femsa NSR 25/09 (11,271), Bepensa NSR 10/09 (1,891), Rica NSR (665) y CDF NSR (1,498, solo 5 con coordenada).
- **Rica** (conventas topochico): 0 OXXO.
- **Arca 20260702** (tradicional): 6, todos falsos.
- **Falsos positivos del paso aproximado**: "MOXXO", "TOXXO", "LOXXO", "OXXIO", "MINI OCXXO" son tiendas de barrio; en un conteo serio quedarse solo con `metodo` = nombre / nombre limpio.
- **Femsa: "TDC CADENA" no es lo mismo que OXXO.** `BU_Channel=TDC CADENA` (21,407) es mayor que los 10,863 OXXO; el subcanal incluye otras cadenas de conveniencia.

## Walmart y Costco en Arca (2026-11-19, `cadenas.clasificar`, solo nombre claro + tipo Tienda)

| fuente | Walmart (únicos H3 10) | Costco (únicos) |
|---|---|---|
| `drop_zone/ko/mx/arca/2026_09/Clientes/clients_Mexico_Arca_Continental_24_09_2026.parquet` | 183 (163): 159 Supercenter, 24 Express/Superama | 34 (29) |
| `processed-data/mexico/…/Prospeccion_arca_mx_Noviembre_2025/Clientes/clean_Mexico_ARCA.csv` | 170 (151) | 23 (21) |

- **Corregido en `cadenas.clasificar` (2026-11-19):**
  - Ahora 2 o 3 palabras juntas deben **ser** el alias, con dígitos al final como mucho; antes bastaba con empezar igual.
  - El paso aproximado exige un largo a ±1 letra del alias.
  - "COSTO" queda excluido de Costco.
  - Ya no cuentan "SUPER AMAYA", "MINI SUPER AMARILLO" ni "MINI SUPER AMAPA" (antes eran Walmart), ni "COSTO" (antes Costco).
  - Femsa y Bepensa moderno: 0 filas cambian.
  - Arca tradicional `20260702`: Walmart pasa de 21 a 8 y Costco de 2 a 1.
- **Sigue abierto:** la regex de Walmart incluye `SUPER\s?CENTER`, una regla del Excel de referencia de Femsa. Una tienda llamada "SUPER CENTER" sin la marca cuenta como Walmart. Para contar tiendas, quedarse con `metodo == "nombre"` y `tipo == "Tienda"`, y revisar los "SUPER CENTER" que no traen WAL ni WSC.

## CDF: maestra cliente (2026-11-24)

- **No tiene bronze/gold** (`bronze/ko/mx/cdf/` vacío; silver solo `OUTPUT/` y `altscore_aggregated/`, sin lat/long).
- **Más reciente**: `drop_zone/ko/mx/cdf/2026_04/clients/clientes_cdf_mx_tradicional_20260413.parquet` (32,552 PdV, todos con
  coord; `pos_id, pos_channel, pos_subchannel, pos_name, pos_address, pos_city, pos_size_classification, pos_customer_type`).
  Copias idénticas: `processed-data/…/CDF/Segmentacion/{Abr 2026,Jul 2026/Topo Chico}/Clientes/…` y
  `ko-customer-potential-service/processed_data/mex/cdf_custom_topochico/20260714/data_used/clients.csv`. Solo tradicional.
- **Territorio**: Baja California (Tijuana, Ensenada, Rosarito), norte de Sinaloa (Los Mochis, Guasave), San Luis Río
  Colorado (Son.) y Cuauhtémoc (Chih.). `pos_city` mezcla ciudad y estado ("BAJA CALIFORNIA", "SINALOA") y viene con
  mojibake ("CUAUHTÃ©MOC"): usar INEGI por coordenada.
- **Con moderno (legado oct-2025)**: `processed-data/…/CDF/Segmentacion/Oct 2025/Clientes/Clientes_CDF_Final_Total_20251021.csv` (61,753).
- **Trampa**: `drop_zone/ko/mx/cdf/2026_04/clients/CDF_mx_clients_raw.parquet` (75,417, extracto NSR) trae ciudades de
  **Colima** y solo 517 con coordenada: no es de CDF, no usar.

### Todas las bases de clientes de CDF (2026-12-01) → `outputs/20261201_clients_bottler_cdf_mx/`

38 fuentes con "cdf" en la ruta; quedan **7 bases distintas** con lat/long (las demás son copias: mismas filas y columnas).
Moderno = subcanales de cadena (CADENA TIENDAS CONVE, CADENA DE FARMACIAS, CADENA SUPERMERCADO, MINISUPER DE CADENA,
OTROS HIPERMERCADOS, BODEGAS DE AUTOSERVI, OTROS CLUBES PRECIO): **inferido**, CDF no trae etiqueta moderno/tradicional.

| fecha | base | PdV con lat/long | moderno (cadenas) |
|---|---|---|---|
| 2026-07-13 | `processed-data/…/CDF/Segmentacion/Jul 2026/Topo Chico/Clientes/Clients_ConVentas_CDF_Mx_Topochico_20260713.csv` (subconjunto con ventas) | 29,881 | 61 (bodegas) |
| 2026-04-13 | `drop_zone/ko/mx/cdf/2026_04/clients/clientes_cdf_mx_tradicional_20260413.parquet` (maestra más reciente) | 32,552 | 95 (bodegas) |
| 2025-10-21 | `…/Oct 2025/Clientes/Clientes_CDF_Final_Total_20251021.csv` (= `prospection-datacleaning/CDF_Mexico_20250924_v2/clients_base/Clientes_CDF_Final_20251021.csv` en crudo) | 61,753 | **5,266** (conveniencia 3,910 · farmacias 665 · súper 354 · minisúper 127 · hiper 100 · bodegas 96 · club 14) |
| 2025-10-21 | `…/Oct 2025/Clientes/Clientes_CDF_Customer_20251021.csv` (= SOM On 12,001 + Off 32,380; = resultados CP oct-2025) | 44,381 | 14 |
| 2025-09-24 | `prospection-datacleaning/CDF_MEX_20250924/clients_base/Base_clientes_clean_cdf.csv` (+3 copias) | 42,896 | 96 |
| 2024-09-19 (carga) | `raw-data/mexico/CDF/clientes_cdf_mex_raw_data.csv` (= Plan Centinela CP 2025-05-07) | 56,714 | 3,412 |
| 2026-11-30 | `ko-customer-potential-service/processed_data/mex/cdf/20261130_oxxo/data_used/clients.csv` (insumo del modelo CP OXXO, no maestra) | 525 | 525 (OXXO) |

- **Estados** (`pos_city` de oct-2025): Baja California 35,658 · Sinaloa 18,191 · Chihuahua 7,143 · BCS 727 · Sonora 34.
- **`Localidad Carga`** (solo en la base de sep-2025) = código de planta/CEDIS: 2–4, 11, 14 → Baja California; 21–23 →
  Sinaloa; 31–35, 38 → Chihuahua; 1 y 13 sin estado claro. **No trae el nombre de la planta**: POR VERIFICAR con CDF.
- **No son clientes de CDF**: `ko-raw-data/cdf_mexico/geodata/mexico_cdf_clean.csv` (93,105) es **Dataplor**
  (`dataplor_id`, listado de proveedor); los `Datamach/final_output.csv` no traen lat/long; `silver/ko/mx/cdf/OUTPUT/`
  son agregados sin coordenadas; `BC_SP_*`/`BC_TDC_*` (SweatPoints) son tiendas del territorio, no clientes.
- **Nogales (BRN)**: es otra embotelladora (norte de Sonora) y no tiene datos; ver "Inventario de clients bottler".

## Inventario de clients bottler por embotelladora (2026-11-24, comando `inventario`)

Pregunta tipo del usuario: "busca los clients bottler de ARCA, BEPENSA, FEMSA, RICA, COLIMA, CDF, Nogales; deben tener
lat/long; di si tienen moderno y tradicional, la fecha, dónde están y cómo se distribuyen en JSON".
Respuesta reproducible: `uv run python -m src.main inventario --pais mx` → `outputs/{AAAAMMDD}_clients_bottler_mx/`
(Excel: Resumen, Distribución JSON, Bases revisadas + `clients_bottler_mx.json`). Tarda ~1 min (45 s el 2026-11-24): baja 13 archivos completos.

| emb | moderno (PdV con lat/long) · fecha | tradicional · fecha | base principal |
|---|---|---|---|
| Arca | 34,529 · 2026-09-24 (`chnl_lcl_hier_4_l4_desc=Modern`) | 261,948 · 2026-07-02 | moderno: extracto NSR `2026_09/…24_09_2026.parquet` (solo 35,370 de 633,832 filas con coord); tradicional: `2026_08/Clientes/Clients_Complete_Arca_Mx_20260702.parquet` |
| Bepensa | 3,632 · 2026-05 | 36,774 · 2026-05 | `clients_bottler/202605/clients_bepensa_mx_raw_202605.parquet` (`pos_channel`) |
| Femsa | 81,026 · 2026-04 | 660,643 · 2026-04 | `clients_bottler/202604/clients_femsa_mx_raw_202604.parquet` (`Channel_Macro_Group`; 53,686 sin canal) |
| Rica | No (sin etiqueta; 254 "minisuper y conveniencia" POR VERIFICAR) | 51,773 · 2026-07-08 | `2026_04/clients/Clientes_Rica_Tradicional_20260708.parquet` |
| Colima | 519 · 2025-02-19 (solo legado `CM CANAL MODERNO`) | 6,937 · 2026-07-13 | `raw-data/mexico/Colima/mexico_colima_clients_clean_2025_02_19.csv` / `clients_bottler/202607/clientes_colima_tradicional_mx_20260713.csv` |
| CDF | 5,266 inferido · 2025-10-21 (todos los subcanales de cadena; antes del 2026-12-01 solo conveniencia = 3,910) | 32,552 · 2026-04-13 | `processed-data/…/CDF/Segmentacion/Oct 2025/…Final_Total_20251021.csv` / `2026_04/clients/clientes_cdf_mx_tradicional_20260413.parquet` |
| Nogales (BRN) | No hay datos | No hay datos | ninguna |

### Metodología (para repetirla en otro país o con otra base)

1. **Partir del conocimiento, no del blob**: las bases candidatas salen de este archivo y del manifiesto del rastreo
   (`data/rastreo/mx/oxxo/manifiesto.json`: estado, filas, con_coord y columnas de cada fuente). No volver a listar
   contenedores completos.
2. **Una base sirve si** trae `pos_id` + lat/long + una columna de canal. Las columnas se detectan con
   `rastreo.columnas` (evita `customer_org_name_long`, que no es longitud).
3. **Solo filas con lat/long válida** dentro de la caja del país (`rastreo.CAJA`). Todo conteo es sobre esas filas.
4. **Moderno / tradicional por la etiqueta del dato** (`src/config/inventario.BASES`): `Modern`, `Moderno`,
   `CM CANAL MODERNO`, `Tradicional`, `TRADICIONAL UNIVERSAL`… Si no hay etiqueta, se dice cómo se decidió:
   `inferido` (cadenas de conveniencia o autoservicio: POR VERIFICAR), `nombre del archivo` (…_tradicional…) o `sin canal`.
5. **Base principal por canal** = la que más PdV con lat/long trae de ese canal (empate → la más reciente). No la más
   nueva a secas: el extracto NSR de Arca es más nuevo pero solo trae 839 tradicionales con coordenada.
6. **Embotelladora sin datos** (`SIN_DATOS`): se reporta igual, con "No hay datos" y la razón; nunca un 0.
7. **"Nogales" es la embotelladora BRN**, no el municipio. Cuando un nombre puede ser lugar o embotelladora, el mapa de
   embotelladoras de Coca-Cola en México lo resuelve: Arca (norte y occidente), BRN (norte de Sonora), Bepensa
   (península), Femsa (centro y sur), CDF (BC, norte de Sinaloa, partes de Chihuahua), Rica (zonas del
   centro), Colima y Nayar. Si el mapa no basta, preguntar una vez.
8. **Hecho = `VERIFICACIÓN OK`**: el comando corre `inventario.verificar()` al final (moderno + tradicional ≤ con
   lat/long ≤ filas; columna de canal existe; toda embotelladora pedida está en el Resumen; cada "Sí · n" sale de una
   base revisada). Si falla, imprime `ERROR · WHY · FIX` y sale con código 1 (queda en `state/corridas.jsonl`).
   QA visual opcional: Resumen a PNG con `soffice --convert-to png`. Prompt listo: `prompts/inventario-clients-bottler.md`.

Para agregar una base o un país: añadir una entrada en `src/config/inventario.BASES` (emb, cont, ruta, columna, moderno,
tradicional, como, subcanal) y correr el comando. No hace falta código nuevo.

### Lo que se aprendió de Nogales como municipio (por si lo piden)

- Nogales, Veracruz: solo Femsa, 346 PdV con lat/long (306 tradicional, 28 moderno, 12 sin canal); filtrar con el
  polígono INEGI (`inegi.asignar`): una caja de coordenadas también toma Río Blanco y Ciudad Mendoza.
- Nogales, Sonora: ningún embotellador con datos tiene PdV ahí (Arca: el más cercano a ~47 km). Ese hueco es el territorio
  de BRN; hay OXXO en el listado nacional `TDC/tdc_mexico.csv` (131), que es prospección, no clientes.
- Entregable: `outputs/20261124_clientes_nogales_mx/`.

## Trampas de estos archivos

- **Extractos NSR** (`clients_Mexico_{EMB}_{dd_mm_aaaa}.parquet`, `*_clients_raw.parquet`): columnas `trade_channel*` vacías;
  el canal está en `chnl_trd_chnl_nm`, `chnl_cons_clst_nm`, `business_category`, `chnl_bu_chnl_desc`. Femsa 25/09,
  Bepensa 10/09 y Rica raw **no tienen ninguna coordenada**.
- **Hay columnas que parecen de longitud y no lo son**: `customer_org_name_long` y `tdnm_name_long` contienen "long" y no
  son coordenadas. Usar `longitude` o `pos_longitude`.
- **Falsos positivos de "moderno"**: "TDC/Proximidad Independiente", "SUPERMERCADO INDEPEN", "T. DE CONVENIENCIA
  INDEPENDIENTE", "OTROS MINISUPERS" son tradicional/independiente.
- **Rica** usa códigos (`pos_channel` C1xxx, `pos_subchannel` S0xxx); leer `pos_channel_description`.
- **Colima segmentación** (`var_cat_nombresubcanal`, `var_num_*`) no tiene `pos_id` real.

## Contenedores con clientes MX (fuera de la norma; solo si el usuario lo pide)

`prospecting-data/{processed-data/mexico, raw-data/mexico, raw-data/arca-raw, silver/prospection/mx}` ·
`ko-cleaned-data/{ARCA/MEX, BEPENSA/MEX, Bepensa/MX, FEMSA/MX, Nayar/MEX}` (solo Tradicional) ·
`ko-customer-potential-service/processed_data/{mex,mx}/*/data_used/clients.*` ·
`prospection-datacleaning/*MEX*/clients_base/` · `ko-raw-data/mx_*/geodata/` (copias de silver altscore) ·
`sot-data/SOT-bottlers/{mx_colima,mx_rica}/Clients/`. Sin clientes MX: `ko-transversal` (solo Colombia),
`ko-ultrasegmentation-altdata` y `shared-…-femsamex` (solo geohex/visitas).
