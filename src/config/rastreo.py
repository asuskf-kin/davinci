"""Rastreo de una cadena en TODAS las fuentes de clientes de un país (inventario; usuario, 2026-11-18). Editar aquí.

Mapa de dónde hay clientes por país: .claude/skills/dwh-navegacion/clientes-mx.md
"""

# Dónde buscar: contenedor, prefijo, `carpetas` = regex sobre las subcarpetas de primer nivel bajo el prefijo (para no
# listar contenedores enteros) y `ruta` = regex que debe cumplir la ruta completa. Solo lectura.
FUENTES = {
    "mx": [
        {"cont": "prospecting-data", "prefijo": "drop_zone/ko/mx/"},
        {"cont": "prospecting-data", "prefijo": "bronze/ko/mx/"},
        {"cont": "prospecting-data", "prefijo": "silver/ko/mx/"},
        {"cont": "prospecting-data", "prefijo": "bronze/customer_potencial/KO/MX/"},
        {"cont": "prospecting-data", "prefijo": "silver/customer_potential/MX/"},
        {"cont": "prospecting-data", "prefijo": "silver/prospection/mx/"},
        {"cont": "prospecting-data", "prefijo": "raw-data/mexico/"},
        {"cont": "prospecting-data", "prefijo": "raw-data/mexico_all/"},
        {"cont": "prospecting-data", "prefijo": "raw-data/arca-raw/KIN_ANALYTICS_REV4/MX/"},
        {"cont": "prospecting-data", "prefijo": "processed-data/mexico/"},
        {"cont": "ko-cleaned-data", "prefijo": "", "carpetas": r"^(ARCA|BEPENSA|Bepensa|FEMSA|Nayar)/$", "ruta": r"/(MEX|MX)/"},
        {"cont": "ko-customer-potential-service", "prefijo": "processed_data/", "carpetas": r"/(mex|mx)/$",
         "ruta": r"/data_used/clients"},
        {"cont": "prospection-datacleaning", "prefijo": "", "carpetas": r"(MEX|MX|Mexico|MEXICO)", "ruta": r"/clients_base/"},
        {"cont": "ko-raw-data", "prefijo": "", "carpetas": r"^(mx_|[a-z_]*mexico)"},
        {"cont": "sot-data", "prefijo": "SOT-bottlers/", "carpetas": r"/mx_", "ruta": r"/Clients/"},
    ],
}

# Qué archivos se leen: tabulares, con cara de base de clientes, sin ventas/productos/procesos de proveedores.
EXTENSIONES = r"\.(csv|txt|parquet|xlsx)$"
NO_ES_CLIENTES = (r"_metadata\.json$|_qa\.html$|_SUCCESS$|(^|/)(sales|ventas?)[/_ ]|_sales|sales_|product|catalog|mapeo|mapping"
                  r"|rutas|dataplor|altscore_aggregated|visitation|geohex|hex8|imputer|sku|datamatch|matched|options_|/results?/"
                  r"|/Results/|precio|price|inventario|volumen")
MIN_BYTES, MAX_BYTES = 30_000, 400_000_000  # lo más chico no es una base; lo más grande se anota y no se lee

# Columnas (comparación sin mayúsculas). Nombre: se unen todas las que existan (pos_name + customer_name en NSR).
COL_NOMBRE = ("pos_name", "cliente", "nombre", "nombre_cliente", "nombre cliente", "razon_social", "customer_name",
              "src_pos_name", "name")
COL_LAT = ("pos_latitude", "latitude", "latitud", "lat", "_lat")
COL_LON = ("pos_longitude", "longitude", "longitud", "lon", "lng", "_lon")  # nunca *_name_long (son nombres)
COL_ID = ("pos_id", "id", "customer_code", "codigo_cliente", "cliente_id", "id_cliente")
COL_CANAL = r"chan|chnl|canal|business_cat|subcanal|giro"

# Embotellador por la ruta (primero que cumple; letras vecinas no cuentan: "rica" ≠ "america")
EMBOTELLADORES = [("femsa", r"femsa|\bkof\b"), ("arca", r"arca"), ("bepensa", r"bepensa"), ("cdf", r"cdf"),
                  ("colima", r"colima"), ("nayar", r"nayar"), ("rica", r"rica"), ("golfo", r"golfo"),
                  ("centro_pacifico", r"centro_pacifico")]

# Variantes del nombre por cadena, sobre cada palabra del nombre limpio (MAYÚSCULAS, sin acentos, letras sueltas unidas,
# 0 → O dentro de palabras con X). Niveles: exacto cuenta siempre; variante, débil y aproximado solo con pista de canal
# (revisado 2026-11-19: "SUPER OXX", "MISCELANEA OXXXO", "OTXO", "EXXO" son tiendas de barrio que imitan el nombre).
VARIANTES = {
    "oxxo": {
        "nombre": "OXXO",
        "exacto": r"^OXXO",                              # OXXO, OXXO12605, "O X X O", "O.X.X.O", 0XX0
        "variante": r"^(O{1,2}X{1,3}O{1,2}|OXX)\d*$",    # OXO, OXXXO, OOXXO, OXXOO, OXX (sin la última O)
        "debil": r"^OX\d*$",                             # "OX" suelto
        "objetivo": "OXXO",                              # aproximado = a 1 letra de OXXO (MOXXO, TOXXO, OXXIO…)
        "pista_canal": r"TDC CADENA|CONVENIENCIA DE CADENA|CADENA (?:DE )?TIENDAS? (?:DE )?CONVE|CAD CONVENIENCIA"
                       r"|CHAIN CONVENIENCE|OXXO",
        "formatos": [("Gas", r"\bGAS\b")],
    },
}

# Tipo de fuente por la ruta: listados de tiendas del territorio (prospección/proveedor: SweatPoints, TDC, Dataplor…)
# NO son clientes del embotellador; se reportan aparte para no mezclar "OXXO que es cliente" con "OXXO que existe".
# (ojo: "Prospeccion_…/Clientes/" sí es la base de clientes del embotellador usada para prospectar)
FUENTE_EXTERNA = r"BC_TDC|BC_SP|SweatPoints|TiendasConveniencia|Discounters|/TDC/|tdc_mexico|mexico_all|dataplor|datassentials"
TIPO_CLIENTES, TIPO_EXTERNA = "clientes del embotellador", "prospección / proveedor"

H3_UNICOS = 10  # celda ~66 m de lado: dos registros de la misma cadena en la misma celda = el mismo punto (estimado)
