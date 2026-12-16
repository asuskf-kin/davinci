"""Rastreo de una cadena (p. ej. OXXO) en TODAS las fuentes de clientes de un país: cuántos puntos con lat/long hay, en
qué archivo, de qué embotellador y de qué fecha (usuario, 2026-11-18). Es inventario, no análisis: por pedido del usuario
lee también drop_zone y carpetas de legado (src/config/rastreo.FUENTES). Solo lectura; nada se sube al blob.

Dos pasos, separados a propósito:
  1. procesar  recorre las fuentes; de cada archivo que tenga nombre + lat/long válidas guarda los candidatos de la cadena
               (con su nivel de coincidencia) en data/rastreo/{pais}/{cadena}/ y pasa al siguiente. Lo ya procesado (mismo
               etag) no se vuelve a leer; lo que no tiene lat/long queda anotado en el manifiesto y se salta.
  2. inferir   SOLO con los archivos ya procesados: # por archivo, tabla embotellador × fecha y estimado de puntos únicos
               por embotellador (misma celda H3 = mismo punto) → Excel sin coordenadas en
               outputs/{AAAAMMDD}_rastreo_{cadena}_{pais}/rastreo_{cadena}_{pais}.xlsx

Variantes del nombre (src/config/rastreo.VARIANTES): exacto y variante cuentan siempre; débil ("OX") y aproximado
(a una letra: MOXXO, TOXXO…) solo si el canal del registro da pista (TDC CADENA, conveniencia de cadena…).

Uso: rastreo --pais mx --cadena oxxo [--solo procesar|inferir] [--hilos 4]
"""
import argparse
import csv
import hashlib
import io
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime

import h3
import pandas as pd
import pyarrow.parquet as pq
from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

from src.config import rastreo as cfg
from src.config import settings
from src.tools import blob
from src.tools.cadenas import limpiar

MESES = {"ENE": 1, "JAN": 1, "FEB": 2, "MAR": 3, "ABR": 4, "APR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8, "AUG": 8,
         "SEP": 9, "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12, "DEC": 12}
CAJA = {"mx": ((14.0, 33.0), (-119.0, -86.0)), "cl": ((-56.0, -17.0), (-76.0, -66.0))}  # lat, lon del país (cl: continental, sin Isla de Pascua): fuera de la caja = coordenada no válida
CUENTAN = ("exacto",)
# Revisado con los datos (2026-11-19): "MINI SUPER OXX", "MISCELANEA OXXXO", "OTXO", "EXXO" son tiendas de barrio que
# imitan el nombre; sin pista del canal no cuentan.
CON_PISTA = ("variante", "débil", "aproximado")
SIN_EMB = "nacional (sin embotellador)"


def carpeta(pais, cadena):
    return settings.DATA / "rastreo" / pais / cadena


# ── detección de la cadena por nombre ────────────────────────────────────────────────────────────────────────────────
def _a_una_letra(a, b):
    """a y b difieren en a lo más una letra (cambia, falta o sobra)."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    corta, larga = sorted((a, b), key=len)
    return any(larga[:i] + larga[i + 1:] == corta for i in range(len(larga)))


def palabras(nombres):
    """Palabras del nombre limpio (MAYÚSCULAS, sin acentos ni signos, "O X X O" → OXXO); 0 → O si la palabra tiene X."""
    return limpiar(nombres).map(lambda s: [w.replace("0", "O") if "X" in w else w for w in s.split()])


def detectar(nombres, canales, cadena):
    """(nivel, pista) por fila. nivel: exacto | variante | débil | aproximado | None; pista: el canal sugiere la cadena."""
    v = cfg.VARIANTES[cadena]
    reglas = [(re.compile(v["exacto"]), "exacto"), (re.compile(v["variante"]), "variante"), (re.compile(v["debil"]), "débil")]
    obj = v["objetivo"]

    def nivel(ws):
        for rx, etiqueta in reglas:
            if any(rx.search(w) for w in ws):
                return etiqueta
        if any(len(obj) - 1 <= len(w) <= len(obj) + 1 and _a_una_letra(w, obj) for w in ws):
            return "aproximado"
        return None

    pista = (canales.astype("string").fillna("").str.upper().str.contains(v["pista_canal"], regex=True).astype(bool)
             if canales is not None else pd.Series(False, index=nombres.index))
    return palabras(nombres).map(nivel), pista


def cuenta(nivel, pista):
    """Regla de inferencia: exacto siempre; variante, débil y aproximado solo con pista del canal."""
    return nivel.isin(CUENTAN) | (nivel.isin(CON_PISTA) & pista)


# ── fecha y embotellador desde la ruta ───────────────────────────────────────────────────────────────────────────────
def _fecha(t):
    t = t.upper()
    if m := re.search(r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])([0-3]\d)(?!\d)", t):
        return f"{m[1]}-{m[2]}-{m[3]}"
    if m := re.search(r"(?<!\d)(20\d{2})[_\-.](0[1-9]|1[0-2])[_\-.]([0-3]\d)(?!\d)", t):  # aaaa_mm_dd (…_2025_02_19)
        return f"{m[1]}-{m[2]}-{m[3]}"
    if m := re.search(r"(?<!\d)([0-3]\d)[_\-.]([0-3]\d)[_\-.](20\d{2})(?!\d)", t):  # dd_mm_aaaa; si el mes no cuadra, mm_dd
        d, mes = (m[1], m[2]) if int(m[2]) <= 12 else (m[2], m[1])
        if 1 <= int(mes) <= 12:
            return f"{m[3]}-{mes}-{d}"
    if (m := re.search(r"(?<!\d)([01]\d)([0-3]\d)(20\d{2})(?!\d)", t)) and 1 <= int(m[1]) <= 12:  # mmddaaaa (11282025)
        return f"{m[3]}-{m[1]}-{m[2]}"
    if m := re.search(r"(?<!\d)(20\d{2})[_\-]?(0[1-9]|1[0-2])(?!\d)", t):
        return f"{m[1]}-{m[2]}"
    if m := re.search(r"(?<![A-Z])(ENE|JAN|FEB|MAR|ABR|APR|MAY|JUN|JUL|AGO|AUG|SEPT?|SET|OCT|NOV|DIC|DEC)[A-Z]*[ _\-]?(20\d{2})(?!\d)", t):
        return f"{m[2]}-{MESES[m[1][:3]]:02d}"
    return None


def fecha_dato(ruta):
    """Fecha del dato según la ruta: primero el nombre del archivo, luego las carpetas de adentro hacia afuera."""
    return next((f for parte in reversed(ruta.split("/")) if (f := _fecha(parte))), None)


def tipo_fuente(ruta):
    return cfg.TIPO_EXTERNA if re.search(cfg.FUENTE_EXTERNA, ruta, re.I) else cfg.TIPO_CLIENTES


def embotellador(ruta):
    r = ruta.lower()
    return next((emb for emb, p in cfg.EMBOTELLADORES if re.search(rf"(?<![a-z])(?:{p})(?![a-z])", r)), SIN_EMB)


# ── descubrir y leer ─────────────────────────────────────────────────────────────────────────────────────────────────
def descubrir(pais):
    """Datasets candidatos: un archivo, o una carpeta Spark (part-*) como un solo dataset."""
    out = {}
    for f in cfg.FUENTES[pais]:
        c = blob.contenedor(f["cont"])
        prefijos = [f["prefijo"]]
        if f.get("carpetas"):
            prefijos = [b.name for b in c.walk_blobs(name_starts_with=f["prefijo"], delimiter="/")
                        if b.name.endswith("/") and re.search(f["carpetas"], b.name)]
        for p in prefijos:
            for b in c.list_blobs(name_starts_with=p):
                n = b.name
                if (not b.size or not re.search(cfg.EXTENSIONES, n, re.I) or re.search(cfg.NO_ES_CLIENTES, n, re.I)
                        or (f.get("ruta") and not re.search(f["ruta"], n))):
                    continue
                spark = re.search(r"^(.*)/part-[^/]+$", n)
                ruta = spark[1] if spark else n
                d = out.setdefault((f["cont"], ruta), {"cont": f["cont"], "ruta": ruta, "partes": [], "bytes": 0,
                                                       "etag": "", "carga": ""})
                d["partes"].append((n, b.size))
                d["bytes"] += b.size
                d["etag"] = hashlib.sha1((d["etag"] + str(b.etag)).encode()).hexdigest()[:20]
                d["carga"] = max(d["carga"], b.last_modified.date().isoformat())
    return [d for d in out.values() if d["bytes"] >= cfg.MIN_BYTES]


def _texto(raw):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def _separador(linea):
    return max(",;|\t", key=linea.count)


def cabecera(d):
    """Columnas sin bajar el archivo entero (parquet: solo el pie; CSV: primeros 256 KB; xlsx: se baja)."""
    n, s = d["partes"][0]
    if n.lower().endswith(".parquet"):
        return pq.ParquetFile(blob.Rango(d["cont"], n, s)).schema_arrow.names, None
    if n.lower().endswith(".xlsx"):
        return list(pd.read_excel(io.BytesIO(blob.Rango(d["cont"], n, s).read()), nrows=0).columns), None
    primera = _texto(blob.Rango(d["cont"], n, s).read(262144)).splitlines()[0]
    sep = _separador(primera)
    return next(csv.reader([primera], delimiter=sep)), sep


def _col(cols, opciones):
    bajo = {str(c).strip().lower(): c for c in cols}
    return [bajo[o] for o in opciones if o in bajo]


def columnas(cols):
    lat, lon, ids = _col(cols, cfg.COL_LAT), _col(cols, cfg.COL_LON), _col(cols, cfg.COL_ID)
    return {"nombre": _col(cols, cfg.COL_NOMBRE), "lat": lat[0] if lat else None, "lon": lon[0] if lon else None,
            "id": ids[0] if ids else None, "canal": [c for c in cols if re.search(cfg.COL_CANAL, str(c), re.I)]}


def leer(d, usar, sep):
    """Solo las columnas que se usan (parquet por rango; CSV/xlsx completos)."""
    usar = list(dict.fromkeys(c for c in usar if c))
    n0 = d["partes"][0][0].lower()
    if n0.endswith(".parquet"):
        return pd.concat([pq.ParquetFile(blob.Rango(d["cont"], n, s)).read(columns=usar).to_pandas() for n, s in d["partes"]],
                         ignore_index=True)
    marcos = []
    for n, s in d["partes"]:
        raw = blob.Rango(d["cont"], n, s).read()
        if n0.endswith(".xlsx"):
            marcos.append(pd.read_excel(io.BytesIO(raw), dtype=str, usecols=lambda c: c in usar))
            continue
        texto = _texto(raw)
        try:
            marcos.append(pd.read_csv(io.StringIO(texto), sep=sep, dtype=str, usecols=lambda c: c in usar, on_bad_lines="skip"))
        except (pd.errors.ParserError, ValueError):
            marcos.append(pd.read_csv(io.StringIO(texto), sep=sep, dtype=str, usecols=lambda c: c in usar,
                                      on_bad_lines="skip", engine="python"))
    return pd.concat(marcos, ignore_index=True)


def _unir(df, cols, sep):
    return df[cols].astype("string").fillna("").agg(sep.join, axis=1) if cols else None


def _num(s):
    return pd.to_numeric(s.astype("string").str.replace(",", ".", regex=False), errors="coerce")


# ── paso 1: procesar fuente por fuente ───────────────────────────────────────────────────────────────────────────────
def procesar_uno(d, pais, cadena):
    clave = f"{d['cont']}/{d['ruta']}"
    r = {"cont": d["cont"], "ruta": d["ruta"], "bytes": d["bytes"], "etag": d["etag"], "carga": d["carga"],
         "emb": embotellador(d["ruta"]), "fecha": fecha_dato(d["ruta"]), "partes": len(d["partes"])}
    try:
        if d["bytes"] > cfg.MAX_BYTES:
            return clave, r | {"estado": "muy grande, no leído"}
        cols_arch, sep = cabecera(d)
        c = columnas(cols_arch)
        if not (c["lat"] and c["lon"]):
            return clave, r | {"estado": "sin lat/long"}
        if not c["nombre"]:
            return clave, r | {"estado": "sin nombre del punto"}
        df = leer(d, c["nombre"] + [c["lat"], c["lon"], c["id"]] + c["canal"], sep)
        lat, lon = _num(df[c["lat"]]), _num(df[c["lon"]])
        (la0, la1), (lo0, lo1) = CAJA[pais]
        ok = lat.between(la0, la1) & lon.between(lo0, lo1)
        r |= {"filas": len(df), "con_coord": int(ok.sum()), "columnas": c}
        if not ok.any():
            return clave, r | {"estado": "lat/long vacías"}
        nombre, canal = _unir(df, c["nombre"], " "), _unir(df, c["canal"], " | ")
        nivel, pista = detectar(nombre, canal, cadena)
        r["cuentan_sin_coord"] = int((cuenta(nivel, pista) & ~ok).sum())
        m = nivel.notna() & ok
        sal = pd.DataFrame({"pos_id": df[c["id"]].astype("string") if c["id"] else pd.NA, "nombre": nombre,
                            "canal": canal if canal is not None else "", "nivel": nivel, "pista": pista,
                            "lat": lat, "lon": lon})[m]
        archivo = carpeta(pais, cadena) / f"{hashlib.sha1(clave.encode()).hexdigest()[:16]}.parquet"
        sal.to_parquet(archivo, index=False)
        return clave, r | {"estado": "procesado", "archivo": archivo.name, "candidatos": int(m.sum())}
    except Exception as e:  # un archivo roto no frena el recorrido: queda anotado y se sigue
        return clave, r | {"estado": f"error: {type(e).__name__}: {e}"[:240]}


def procesar(pais, cadena, hilos=4):
    base = carpeta(pais, cadena)
    base.mkdir(parents=True, exist_ok=True)
    ruta_man = base / "manifiesto.json"
    man = json.loads(ruta_man.read_text(encoding="utf-8")) if ruta_man.exists() else {}
    fuentes = descubrir(pais)
    pendientes = [d for d in fuentes if man.get(f"{d['cont']}/{d['ruta']}", {}).get("etag") != d["etag"]]
    print(f"{len(fuentes)} fuentes candidatas · {len(fuentes) - len(pendientes)} ya procesadas · {len(pendientes)} por leer")
    candado = threading.Lock()
    with ThreadPoolExecutor(hilos) as ex:
        for i, fut in enumerate(as_completed([ex.submit(procesar_uno, d, pais, cadena) for d in pendientes]), 1):
            clave, r = fut.result()
            with candado:  # el manifiesto se guarda tras cada archivo: si se corta, se retoma donde quedó
                man[clave] = r
                ruta_man.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"  [{i}/{len(pendientes)}] {r['estado'][:40]:<40} {r.get('candidatos', ''):>6}  {clave}", flush=True)
    return man


# ── paso 2: inferir con lo procesado ─────────────────────────────────────────────────────────────────────────────────
def inferir(pais, cadena):
    base = carpeta(pais, cadena)
    man = json.loads((base / "manifiesto.json").read_text(encoding="utf-8"))
    nom = cfg.VARIANTES[cadena]["nombre"]
    filas, puntos, ejemplos = [], [], []
    for clave, r in man.items():
        # embotellador y fecha se recalculan desde la ruta: una regla corregida aplica sin volver a leer el blob
        r = r | {"emb": embotellador(r["ruta"]), "fecha": fecha_dato(r["ruta"]), "tipo": tipo_fuente(r["ruta"])}
        f = {"_orden": r["fecha"] or r["carga"],  # sin fecha en la ruta se ordena por la fecha de carga
             "Embotellador": r["emb"], "Tipo de fuente": r["tipo"],
             "Fecha del dato": r["fecha"] or f"sin fecha (carga {r['carga']})",
             "Cargado": r["carga"], "Contenedor": r["cont"], "Archivo": r["ruta"], "Estado": r["estado"],
             "Filas": r.get("filas"), "Con lat/long": r.get("con_coord")}
        if r["estado"] == "procesado":
            s = pd.read_parquet(base / r["archivo"])
            ok = cuenta(s["nivel"], s["pista"])
            gas = s["nombre"].str.contains(cfg.VARIANTES[cadena]["formatos"][0][1], regex=True)
            f |= {"Exacto": int(s["nivel"].eq("exacto").sum()),
                  "Variante/débil/aprox. con pista": int((s["nivel"].isin(CON_PISTA) & s["pista"]).sum()),
                  f"# {nom} con lat/long": int(ok.sum()), "de ellos Gas": int((ok & gas).sum()),
                  "Descartados (sin pista)": int((~ok).sum()), f"{nom} sin lat/long": r.get("cuentan_sin_coord", 0)}
            s = s.assign(cuenta=ok, emb=r["emb"])
            ejemplos.append(s[["nivel", "pista", "cuenta", "nombre"]])
            p = s[ok]
            puntos.append(pd.DataFrame({"emb": r["emb"], "tipo": r["tipo"],
                                        "celda": [h3.latlng_to_cell(a, b, cfg.H3_UNICOS) for a, b in zip(p["lat"], p["lon"])]}))
        filas.append(f)
    col = f"# {nom} con lat/long"
    llave = ["Embotellador", "Tipo de fuente"]
    arch = pd.DataFrame(filas).sort_values(llave + ["_orden", col], ascending=[True, True, False, False], na_position="last")
    con = arch[arch[col].fillna(0) > 0]

    # Embotellador × tipo × fecha: copias del mismo extracto (misma fecha) no se suman; se toma el archivo con más puntos
    grupo = con.groupby(llave + ["Fecha del dato"])
    por_fecha = con.loc[grupo[col].idxmax(), ["_orden"] + llave + ["Fecha del dato", col, "de ellos Gas", "Con lat/long",
                                                                     "Contenedor", "Archivo"]]
    por_fecha = por_fecha.merge(grupo.size().rename("# archivos con esa fecha").reset_index(), on=llave + ["Fecha del dato"])
    por_fecha = por_fecha.sort_values(llave + ["_orden"], ascending=[True, True, False])

    pts = pd.concat(puntos, ignore_index=True) if puntos else pd.DataFrame(columns=["emb", "tipo", "celda"])
    resumen = []
    for (emb, tipo), g in por_fecha.groupby(llave, sort=True):
        mx = g.loc[g[col].idxmax()]
        # base "completa" = trae al menos el 10% del máximo: un extracto tradicional con 4 OXXO no es la foto más reciente
        ult = g[g[col] >= 0.1 * mx[col]].iloc[0]
        resumen.append({"Embotelladora": _bonito(emb), "Tipo de fuente": tipo, "Fecha más reciente": ult["Fecha del dato"],
                        f"# {nom} con lat/long": int(ult[col]), "Path (fecha más reciente)": f"{ult['Contenedor']}/{ult['Archivo']}",
                        "Mayor cantidad en un archivo": int(mx[col]), "Fecha de ese archivo": mx["Fecha del dato"],
                        "Path (mayor cantidad)": f"{mx['Contenedor']}/{mx['Archivo']}",
                        "Únicos estimados entre todas sus fuentes":
                            int(pts.loc[(pts["emb"] == emb) & (pts["tipo"] == tipo), "celda"].nunique())})
    resumen = pd.DataFrame(resumen)
    # Hoja Resumen = solo bases de clientes; embotelladoras con bases de clientes procesadas (con lat/long) pero sin la
    # cadena van con 0. Carpetas sin una base procesable (p. ej. drop_zone/ko/mx/golfo, sin nombre del punto) no salen.
    revisadas = arch.loc[(arch["Tipo de fuente"] == cfg.TIPO_CLIENTES) & (arch["Embotellador"] != SIN_EMB)
                         & (arch["Estado"] == "procesado"), "Embotellador"]
    tabla = resumen[resumen["Tipo de fuente"] == cfg.TIPO_CLIENTES].drop(columns="Tipo de fuente")
    faltan = [_bonito(e) for e in sorted(set(revisadas)) if _bonito(e) not in set(tabla["Embotelladora"])]
    tabla = pd.concat([tabla.sort_values(f"# {nom} con lat/long", ascending=False),
                       # "0" como texto: el formato numérico pinta 0 como "-" y se leería como dato faltante, y aquí
                       # sí hay dato (bases de clientes revisadas, sin la cadena)
                       pd.DataFrame({"Embotelladora": faltan, "Fecha más reciente": "—", f"# {nom} con lat/long": "0",
                                     "Path (fecha más reciente)": "sin " + nom + " en sus bases de clientes",
                                     "Mayor cantidad en un archivo": "0", "Fecha de ese archivo": "—",
                                     "Path (mayor cantidad)": "—", "Únicos estimados entre todas sus fuentes": "0"})],
                      ignore_index=True)
    externas = resumen[resumen["Tipo de fuente"] == cfg.TIPO_EXTERNA].drop(columns="Tipo de fuente")
    externas = externas.sort_values(f"# {nom} con lat/long", ascending=False)
    clientes = pts["tipo"] == cfg.TIPO_CLIENTES
    total = int(pts.loc[clientes, "celda"].nunique())
    total_nac = int(pts["celda"].nunique())
    por_fecha, arch = por_fecha.drop(columns="_orden"), arch.drop(columns="_orden")

    ej = pd.concat(ejemplos, ignore_index=True) if ejemplos else pd.DataFrame(columns=["nivel", "pista", "cuenta", "nombre"])
    variantes = (ej.assign(nombre=ej["nombre"].str.upper().str.strip())
                 .groupby(["nivel", "pista", "cuenta", "nombre"]).size().rename("veces").reset_index()
                 .sort_values(["nivel", "veces"], ascending=[True, False]).groupby("nivel").head(40))
    variantes = variantes.rename(columns={"nivel": "Nivel", "pista": "Canal da pista", "cuenta": "Cuenta", "nombre": "Nombre",
                                          "veces": "Veces"})
    variantes[["Canal da pista", "Cuenta"]] = variantes[["Canal da pista", "Cuenta"]].replace({True: "Sí", False: "No"})

    salida = settings.RAIZ / "outputs" / f"{date.today():%Y%m%d}_rastreo_{cadena}_{pais}"
    salida.mkdir(parents=True, exist_ok=True)
    totales = (f"{nom} únicos estimados (celda H3 res {cfg.H3_UNICOS}): en bases de clientes de embotelladores {total:,} · "
               f"sumando listados de prospección/proveedor {total_nac:,}")
    ruta = _excel(salida / f"rastreo_{cadena}_{pais}.xlsx", nom, pais, tabla, externas, totales, por_fecha, arch, variantes)
    print(f"\n{totales}")
    print(tabla.drop(columns=[c for c in tabla.columns if c.startswith("Path")]).to_string(index=False))
    print(f"\nExcel: {ruta}")
    return tabla, externas, por_fecha, arch


def _bonito(emb):
    return emb.upper() if len(emb) <= 3 else emb.replace("_", " ").capitalize()


def _excel(ruta, nom, pais, tabla, externas, totales, por_fecha, arch, variantes):
    from src.tools.cadenas_excel import banner, titulo_seccion
    from src.tools.excel import _tabla
    etiqueta = f"INVENTARIO DE FUENTES · {nom} · {pais.upper()} · KIN ANALYTICS"
    wb = Workbook()
    wb.remove(wb.active)
    hojas = [
        ("Resumen", tabla, f"{nom} con lat/long en bases de clientes de cada embotelladora. Fecha más reciente = la base "
                           f"más nueva con ≥ 10% del máximo. Únicos = celdas H3 res {cfg.H3_UNICOS} (~66 m) distintas."),
        ("Prospección-proveedor", externas, f"{nom} en listados de tiendas del territorio (SweatPoints BC_TDC, Plan "
                                            "Centinela, TDC nacional): existen, pero no son clientes del embotellador."),
        ("Por fecha", por_fecha, "Embotellador × fecha del dato. Copias del mismo extracto no se suman: se toma el "
                                 "archivo con más puntos."),
        ("Por archivo", arch, "Cada fuente revisada y su estado (las sin lat/long se anotan y se saltan)."),
        ("Variantes", variantes, "Cómo aparece el nombre: exacto y variante cuentan; débil y aproximado solo si el canal "
                                 "da pista. Revisar aquí antes de confiar en el número."),
    ]
    for nombre, df, nota in hojas:
        ws = wb.create_sheet(nombre)
        ws.sheet_properties.tabColor = "222326"
        banner(ws, 2, max(len(df.columns), 8), etiqueta, nombre, nota)
        fin = _tabla(ws, df.fillna(""), 7)
        ws.freeze_panes = "A8"
        ws.auto_filter.ref = f"A7:{get_column_letter(len(df.columns))}{fin}"
        ws.column_dimensions["A"].width = max(ws.column_dimensions["A"].width or 0, 18)  # "Embotelladora" sin partirse
        for fila in ws.iter_rows(min_row=8, max_row=fin):
            for c in fila:
                if c.value == "0":  # el 0 de texto se alinea como los demás números
                    c.alignment = Alignment(horizontal="right")
        if nombre == "Resumen":
            titulo_seccion(ws, fin + 2, 1, totales)
    try:
        wb.save(ruta)
    except PermissionError:  # Excel abierto en Windows: se guarda copia con la hora (borrarla al final)
        ruta = ruta.with_name(f"{ruta.stem}_{datetime.now():%H%M%S}.xlsx")
        wb.save(ruta)
    return ruta


def main(argv):
    ap = argparse.ArgumentParser(prog="rastreo", description=__doc__.split("\n")[0])
    ap.add_argument("--pais", default="mx", choices=sorted(cfg.FUENTES))
    ap.add_argument("--cadena", default="oxxo", choices=sorted(cfg.VARIANTES))
    ap.add_argument("--solo", choices=["procesar", "inferir"])
    ap.add_argument("--hilos", type=int, default=4)
    a = ap.parse_args(argv)
    if a.solo != "inferir":
        procesar(a.pais, a.cadena, a.hilos)
    if a.solo != "procesar":
        inferir(a.pais, a.cadena)
