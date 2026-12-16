"""Inventario de clients bottler por embotelladora (usuario, 2026-11-24): ¿trae canal moderno?, ¿tradicional?, fecha
del dato, dónde está y cómo se distribuye (JSON). Solo cuenta filas con lat/long válida en el país. Solo lectura.

Metodología (detalle en .claude/skills/dwh-navegacion/clientes-mx.md, sección "Inventario de clients bottler"):
  1. Las bases y sus reglas de canal están en src/config/inventario.BASES (elegidas con el inventario del blob, no se
     recorre el blob otra vez). Embotelladoras sin datos: src/config/inventario.SIN_DATOS.
  2. Cada base se baja entera (solo lectura), se queda con lat/long dentro de la caja del país y cuenta moderno /
     tradicional según su columna de canal.
  3. Por embotelladora y canal se elige la base principal: la que más PdV con lat/long trae de ese canal (empate: la
     más reciente). No la más nueva a secas: el extracto NSR de Arca es más nuevo pero solo trae 839 tradicionales.
  4. Excel con Resumen, Distribución JSON y Bases revisadas en outputs/{AAAAMMDD}_clients_bottler_{pais}/.

Uso: inventario --pais mx [--embotelladores arca,femsa]
"""
import argparse
import io
import json
from datetime import date, datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

from src.config import inventario as cfg
from src.config import settings
from src.tools import blob, rastreo


def leer(cont, ruta):
    raw = blob.contenedor(cont).download_blob(ruta, max_concurrency=8).readall()  # leer por rangos es mucho más lento
    if ruta.endswith(".parquet"):
        return pd.read_parquet(io.BytesIO(raw))
    txt = rastreo._texto(raw)
    return pd.read_csv(io.StringIO(txt), sep=rastreo._separador(txt.split("\n", 1)[0]), dtype=str, low_memory=False)


def _conteo(s):
    return s.astype("string").fillna("(vacío)").value_counts().to_dict()


def medir(df, base, pais="mx"):
    """Cuenta una base: filas, con lat/long válida y moderno / tradicional entre las que tienen lat/long."""
    c = rastreo.columnas(list(df.columns))
    (a, b), (w, e) = rastreo.CAJA[pais]
    lat, lon = rastreo._num(df[c["lat"]]), rastreo._num(df[c["lon"]])
    sub = df[lat.between(a, b) & lon.between(w, e)]
    col, mod, tra = base["columna"], base["moderno"], base["tradicional"]
    canal = _conteo(sub[col]) if col and col in sub else {}
    sc = base.get("subcanal")
    return {"emb": base["emb"], "ruta": f"{base['cont']}/{base['ruta']}", "fecha": rastreo.fecha_dato(base["ruta"]),
            "filas": len(df), "con_coord": len(sub), "columna": col or "-", "como": base["como"],
            "moderno": sum(canal.get(v, 0) for v in mod),
            "tradicional": len(sub) if tra == "*" else sum(canal.get(v, 0) for v in (tra or [])),
            "canal": canal, "subcanal": _conteo(sub[sc]) if sc and sc in sub else {}}


def elegir(medidas, canal):
    """Base principal de un canal: la que más PdV con lat/long trae de ese canal; empate → la más reciente."""
    con = [m for m in medidas if m[canal] > 0]
    return max(con, key=lambda m: (m[canal], m["fecha"] or "")) if con else None


def _detalle(m, canal):
    if m is None:
        return {"tiene": False}
    d = {"tiene": True, "fecha": m["fecha"], "pdv_con_lat_long": m[canal], "path": m["ruta"], "columna": m["columna"],
         "como": m["como"], "distribucion": m["canal"]}
    if m["subcanal"]:
        d["subcanales_top"] = dict(list(m["subcanal"].items())[:cfg.TOP_SUBCANALES])
    return d


def resumir(medidas, pais):
    filas, jsons = [], {}
    for emb in dict.fromkeys(m["emb"] for m in medidas):
        ms = [m for m in medidas if m["emb"] == emb]
        mo, tr = elegir(ms, "moderno"), elegir(ms, "tradicional")
        nom = cfg.NOMBRES.get(emb, emb)

        def si(m, canal):
            return f"Sí · {m[canal]:,}" + (" (inferido)" if m["como"] == "inferido" else "") if m else "No"

        filas.append({"Embotelladora": nom, "¿Moderno?": si(mo, "moderno"), "Fecha moderno": mo["fecha"] if mo else "-",
                      "Lat/long (archivo moderno)": f"Sí · {mo['con_coord']:,} de {mo['filas']:,} filas" if mo else "-",
                      "¿Tradicional?": si(tr, "tradicional"), "Fecha tradicional": tr["fecha"] if tr else "-",
                      "Lat/long (archivo tradicional)": f"Sí · {tr['con_coord']:,} de {tr['filas']:,} filas" if tr else "-",
                      "Path moderno": mo["ruta"] if mo else "Sin dato en los datos",
                      "Path tradicional": tr["ruta"] if tr else "Sin dato en los datos"})
        jsons[nom] = {"moderno": _detalle(mo, "moderno"), "tradicional": _detalle(tr, "tradicional")}
    for emb, razon in cfg.SIN_DATOS.get(pais, {}).items():
        nom = cfg.NOMBRES.get(emb, emb)
        filas.append({"Embotelladora": nom, "¿Moderno?": "No hay datos", "Fecha moderno": "-",
                      "Lat/long (archivo moderno)": "Sin dato", "¿Tradicional?": "No hay datos", "Fecha tradicional": "-",
                      "Lat/long (archivo tradicional)": "Sin dato", "Path moderno": razon, "Path tradicional": razon})
        jsons[nom] = {"moderno": {"tiene": None}, "tradicional": {"tiene": None}, "nota": razon}
    return pd.DataFrame(filas), jsons


def verificar(medidas, res, pedidos=None):
    """Chequeo pasa/falla del inventario (el "hecho" del prompt). Devuelve errores con formato ERROR · WHY · FIX."""
    err = []
    for m in medidas:
        nom = m["ruta"].rsplit("/", 1)[-1]
        if m["con_coord"] > m["filas"] or m["moderno"] + m["tradicional"] > m["con_coord"]:
            err.append(f"ERROR: {nom} cuenta más PdV de los que tiene · WHY: moderno + tradicional ≤ con lat/long ≤ filas · "
                       f"FIX: revisar los valores de canal de esa base en src/config/inventario.BASES (¿se repiten?)")
        if m["con_coord"] == 0:
            err.append(f"ERROR: {nom} no trae ninguna lat/long válida · WHY: el inventario es solo con coordenadas · "
                       f"FIX: quitarla de BASES o revisar sus columnas lat/lon con rastreo.columnas")
        if m["columna"] != "-" and not m["canal"]:
            err.append(f"ERROR: {nom} no tiene la columna de canal '{m['columna']}' · WHY: el canal cambió de nombre · "
                       f"FIX: corregir 'columna' en src/config/inventario.BASES")
    for emb in pedidos or {m["emb"] for m in medidas}:
        if cfg.NOMBRES.get(emb, emb) not in set(res["Embotelladora"]):
            err.append(f"ERROR: falta {emb} en el Resumen · WHY: toda embotelladora pedida se reporta (nunca se omite) · "
                       f"FIX: agregar su base a BASES o su razón a SIN_DATOS")
    for _, f in res.iterrows():  # cada "Sí · n" del Resumen sale de una base revisada
        for canal, col in (("moderno", "¿Moderno?"), ("tradicional", "¿Tradicional?")):
            if f[col].startswith("Sí"):
                n = int(f[col].split("·")[1].split("(")[0].replace(",", ""))
                if n not in {m[canal] for m in medidas}:
                    err.append(f"ERROR: {f['Embotelladora']} {canal} = {n} no cuadra con ninguna base · WHY: el Resumen "
                               f"debe salir de 'Bases revisadas' · FIX: revisar elegir()/resumir()")
    return err


def _excel(ruta, pais, res, jsons, medidas):
    from src.tools.cadenas_excel import banner, titulo_seccion
    from src.tools.excel import _tabla
    bases = pd.DataFrame([{"Embotelladora": cfg.NOMBRES.get(m["emb"], m["emb"]), "Fecha del dato": m["fecha"],
                           "Filas": f"{m['filas']:,}", "Con lat/long": f"{m['con_coord']:,}",
                           "Moderno (con lat/long)": f"{m['moderno']:,}", "Tradicional (con lat/long)": f"{m['tradicional']:,}",
                           "Columna de canal": m["columna"], "Cómo se sabe el canal": m["como"], "Path": m["ruta"]}
                          for m in medidas])
    jdf = pd.DataFrame([{"Embotelladora": k, "JSON": json.dumps(v, ensure_ascii=False, indent=1)} for k, v in jsons.items()])
    hojas = [
        ("Resumen", res, "Clients bottler con lat/long por embotelladora: si trae canal moderno y tradicional, la fecha del "
                         "dato y dónde está. Base principal de cada canal (la que más PdV trae). Inferido = sin la palabra moderno."),
        ("Distribución JSON", jdf, "Cómo se distribuye cada base por canal y subcanal (solo puntos con lat/long)."),
        ("Bases revisadas", bases, "Todas las bases revisadas, con la columna de canal usada y cómo se decidió."),
    ]
    wb = Workbook()
    wb.remove(wb.active)
    for nombre, df, nota in hojas:
        ws = wb.create_sheet(nombre)
        ws.sheet_properties.tabColor = "222326"
        banner(ws, 2, max(len(df.columns), 8), f"CLIENTS BOTTLER · {pais.upper()} · KIN ANALYTICS", nombre, nota)
        fin = _tabla(ws, df.fillna(""), 7)
        ws.freeze_panes = "B8"
        ws.auto_filter.ref = f"A7:{get_column_letter(len(df.columns))}{fin}"
        ws.column_dimensions["A"].width = 18
        for c, w in {"Path moderno": 105, "Path tradicional": 105, "Path": 115, "JSON": 95}.items():
            if c in df.columns:
                ws.column_dimensions[get_column_letter(list(df.columns).index(c) + 1)].width = w
        for fila in ws.iter_rows(min_row=8, max_row=fin):
            for c in fila:
                if isinstance(c.value, str) and c.value[:1].isdigit() and "," in c.value:
                    c.alignment = Alignment(horizontal="right")
                if nombre == "Distribución JSON" and c.column == 2:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
        if nombre == "Resumen":
            titulo_seccion(ws, fin + 2, 1, "Conteos solo con lat/long válida. Inferido y POR VERIFICAR: revisar antes de usar.")
    try:
        wb.save(ruta)
    except PermissionError:  # Excel abierto en Windows: se guarda copia con la hora (borrarla al final)
        ruta = ruta.with_name(f"{ruta.stem}_{datetime.now():%H%M%S}.xlsx")
        wb.save(ruta)
    return ruta


def main(argv):
    ap = argparse.ArgumentParser(prog="inventario", description=__doc__.split("\n")[0])
    ap.add_argument("--pais", default="mx", choices=sorted(cfg.BASES))
    ap.add_argument("--embotelladores", help="coma-separados; por defecto todos los de src/config/inventario.BASES")
    a = ap.parse_args(argv)
    quiero = set(a.embotelladores.split(",")) if a.embotelladores else None
    medidas = []
    for base in cfg.BASES[a.pais]:
        if quiero and base["emb"] not in quiero:
            continue
        print(f"leyendo {base['emb']}: {base['ruta'].rsplit('/', 1)[-1]}", flush=True)
        medidas.append(medir(leer(base["cont"], base["ruta"]), base, a.pais))
    res, jsons = resumir(medidas, a.pais)
    out = settings.RAIZ / "outputs" / f"{date.today():%Y%m%d}_clients_bottler_{a.pais}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"clients_bottler_{a.pais}.json").write_text(json.dumps(jsons, ensure_ascii=False, indent=1), encoding="utf-8")
    print(res.drop(columns=["Path moderno", "Path tradicional"]).to_string(index=False))
    print("→", _excel(out / f"clients_bottler_{a.pais}.xlsx", a.pais, res, jsons, medidas))
    errores = verificar(medidas, res, quiero)
    print("\n".join(errores) if errores else "VERIFICACIÓN OK: conteos coherentes y todas las embotelladoras en el Resumen")
    if errores:
        raise SystemExit(1)  # el executor lo anota en la bitácora como corrida fallida
