"""Bases de clientes del embotellador ("clients bottler") por país y cómo se lee su canal. Editar aquí, no en el código.

Aprendido el 2026-11-24 (usuario). Cada base se eligió así: está en el inventario de dwh-navegacion/clientes-mx.md
(o en el manifiesto del rastreo), trae pos_id + lat/long y una columna de canal. El comando `inventario` cuenta, por base,
solo las filas con lat/long válida en el país y las reparte en moderno / tradicional con estas reglas.

Campos de cada base:
  emb, cont, ruta  dónde está (solo lectura)
  columna          columna de canal; None = el archivo no trae canal usable
  moderno          valores de `columna` que son canal moderno ([] = el archivo no trae moderno)
  tradicional      valores que son tradicional; "*" = todo el archivo es tradicional (lo dice su nombre); None = no trae
  como             "etiqueta" (el dato dice moderno/tradicional), "inferido" (cadenas, sin la palabra), "nombre del archivo"
"""

P = "prospecting-data"
BASES = {"mx": [
    # Arca: el tradicional es la maestra; el moderno solo está en el extracto NSR (5.6% de filas con coordenada)
    {"emb": "arca", "cont": P, "ruta": "drop_zone/ko/mx/arca/2026_08/Clientes/Clients_Complete_Arca_Mx_20260702.parquet",
     "columna": "pos_channel", "moderno": [], "tradicional": ["Tradicional"], "como": "etiqueta"},
    {"emb": "arca", "cont": P, "ruta": "drop_zone/ko/mx/arca/2026_09/Clientes/clients_Mexico_Arca_Continental_24_09_2026.parquet",
     "columna": "chnl_lcl_hier_4_l4_desc", "moderno": ["Modern"], "tradicional": ["Traditional"], "como": "etiqueta",
     "subcanal": "chnl_bu_chnl_desc"},
    {"emb": "arca", "cont": P, "ruta": "processed-data/mexico/Resultados Operaciones/Arca/Prospeccion_arca_mx_Noviembre_2025/Clientes/clean_Mexico_ARCA.csv",
     "columna": "Canal RGM", "moderno": ["Tiendas de Conveniencia", "Autoservicios"], "tradicional": ["Tradicional"],
     "como": "inferido", "subcanal": "Sub Canal ISSCOM"},
    {"emb": "femsa", "cont": P, "ruta": "drop_zone/ko/mx/femsa/clients_bottler/202604/clients_femsa_mx_raw_202604.parquet",
     "columna": "Channel_Macro_Group", "moderno": ["Modern"], "tradicional": ["Traditional"], "como": "etiqueta",
     "subcanal": "BU_Channel"},
    {"emb": "bepensa", "cont": P, "ruta": "drop_zone/ko/mx/bepensa/clients_bottler/202605/clients_bepensa_mx_raw_202605.parquet",
     "columna": "pos_channel", "moderno": ["Moderno"], "tradicional": ["Tradicional"], "como": "etiqueta",
     "subcanal": "pos_subchannel"},
    {"emb": "bepensa", "cont": P, "ruta": "drop_zone/ko/mx/bepensa/clients_bottler/202607/clients_conventas_bepensa_mx_topochico_20260702.csv",
     "columna": "pos_channel", "moderno": [], "tradicional": ["Tradicional"], "como": "etiqueta", "subcanal": "pos_subchannel"},
    # Rica usa códigos (C1xxx); no hay etiqueta de moderno. 254 "MINISUPER Y TIENDA DE CONVENIENCIA" quedan POR VERIFICAR
    {"emb": "rica", "cont": P, "ruta": "drop_zone/ko/mx/rica/clients_bottler/202607/clients_conventas_rica_mx_topochico_20260709.csv",
     "columna": "pos_channel_description", "moderno": [], "tradicional": None, "como": "sin canal macro",
     "subcanal": "pos_subchannel_description"},
    {"emb": "rica", "cont": P, "ruta": "drop_zone/ko/mx/rica/2026_04/clients/Clientes_Rica_Tradicional_20260708.parquet",
     "columna": "pos_consumer_type", "moderno": [], "tradicional": "*", "como": "nombre del archivo"},
    # Colima: el único moderno con etiqueta es la base de 2025; la raw de 2026_04 trae el canal vacío
    {"emb": "colima", "cont": P, "ruta": "drop_zone/ko/mx/colima/clients_bottler/202607/clientes_colima_tradicional_mx_20260713.csv",
     "columna": "pos_channel", "moderno": [], "tradicional": ["TRADICIONAL UNIVERSAL"], "como": "etiqueta",
     "subcanal": "pos_subchannel"},
    {"emb": "colima", "cont": P, "ruta": "raw-data/mexico/Colima/mexico_colima_clients_clean_2025_02_19.csv",
     "columna": "pos_channel", "moderno": ["CM CANAL MODERNO"], "tradicional": ["TR TRADICIONAL", "TRADICIONAL UNIVERSAL"],
     "como": "etiqueta", "subcanal": "pos_subchannel"},
    {"emb": "colima", "cont": P, "ruta": "drop_zone/ko/mx/colima/2026_04/clients/Colima_mx_clients_raw.parquet",
     "columna": None, "moderno": [], "tradicional": None, "como": "canal vacío"},
    # CDF: CDF_mx_clients_raw.parquet (2026_04) NO va: trae ciudades de Colima y solo 517 con coordenada
    {"emb": "cdf", "cont": P, "ruta": "drop_zone/ko/mx/cdf/2026_04/clients/clientes_cdf_mx_tradicional_20260413.parquet",
     "columna": "pos_channel", "moderno": [], "tradicional": "*", "como": "nombre del archivo", "subcanal": "pos_subchannel"},
    {"emb": "cdf", "cont": P, "ruta": "processed-data/mexico/Resultados Operaciones/CDF/Segmentacion/Oct 2025/Clientes/Clientes_CDF_Final_Total_20251021.csv",
     # Todos los subcanales de cadena (2026-12-01); antes solo conveniencia (3,910 de 5,266)
     "columna": "pos_subchannel", "moderno": ["CADENA TIENDAS CONVE", "CADENA DE FARMACIAS", "CADENA SUPERMERCADO",
                                              "MINISUPER DE CADENA", "OTROS HIPERMERCADOS", "BODEGAS DE AUTOSERVI",
                                              "OTROS CLUBES PRECIO"], "tradicional": None, "como": "inferido",
     "subcanal": "pos_subchannel"},
]}

# Embotelladoras del país sin ningún dato en el blob (se reportan igual, con la razón)
SIN_DATOS = {"mx": {"nogales": "Bebidas Refrescantes de Nogales (BRN), norte de Sonora: sin carpeta ni archivo "
                               "nogales/brn/refrescantes en los 49 contenedores (búsqueda 2026-11-24)"}}
NOMBRES = {"arca": "Arca", "bepensa": "Bepensa", "femsa": "Femsa", "rica": "Rica", "colima": "Colima", "cdf": "CDF",
           "nayar": "Nayar", "nogales": "Nogales (BRN)"}
TOP_SUBCANALES = 8
