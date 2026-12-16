import json
import subprocess
import sys
import unittest

import pandas as pd

from src import main
from src.config import settings
from src.tools import blob, cadenas, evaluacion, inventario, mapa, rastreo


class Sandbox(unittest.TestCase):
    def hook(self, comando):
        p = subprocess.run([sys.executable, "src/runtime/sandbox.py"], input=json.dumps({"tool_input": {"command": comando}}),
                           capture_output=True, text=True, cwd=settings.RAIZ)
        return p.stdout

    def test_pide_ok_al_tocar_el_blob(self):
        self.assertIn('"ask"', self.hook("uv run python -m src.main subir paso2"))
        self.assertIn('"ask"', self.hook("python -c 'c.upload_blob(x)'"))

    def test_deja_pasar_lo_local(self):
        self.assertEqual(self.hook("uv run python -m src.main cadenas"), "")


class Entrada(unittest.TestCase):
    def test_comando_desconocido(self):
        self.assertEqual(main.main(["xyz"]), 2)

    def test_salida_en_la_raiz_con_fecha(self):
        self.assertEqual(settings.salida("mx", "hydration", "20261030"),
                         settings.RAIZ / "outputs" / "20261030_cp_hydration_mx")

    def test_solo_bronze_para_arriba(self):
        with self.assertRaises(SystemExit):
            blob.ultima_corrida("drop_zone/ko/mx/femsa/products_nsr/")


def clientes():
    return pd.DataFrame({
        "embotellador": ["Femsa", "Femsa", "Bepensa"], "pos_id": ["1", "2", "3"], "estado": ["A", "B", "C"],
        "municipio": ["a", "b", "c"], "segmento": ["En riesgo", "Frecuente", "Nuevo"],
        "lat": [19.4326077, 19.5, 21.0], "lon": [-99.1332080, -99.2, -89.6],
        "revenue_12m": [100.0, 300.0, 50.0], "revenue_12m_anterior": [200.0, 100.0, 0.0], "cajas_12m": [1.0, 3.0, 0.5],
        "meses_con_compra": [5, 20, 2], "potencial_cajas_mes": [2.0, 0.0, float("nan")],
        "cajas_mes_modelo": [10.0, 5.0, float("nan")], "prioridad": ["High", "Low", None],
    })


class Evaluacion(unittest.TestCase):
    def test_por_estado_cuadra_y_sin_gold_queda_vacio(self):
        t = evaluacion.por(clientes(), "estado")
        self.assertEqual(t.groupby("embotellador")["revenue_12m"].sum().to_dict(), {"Bepensa": 50.0, "Femsa": 400.0})
        self.assertTrue(t.loc[t["embotellador"] == "Bepensa", "potencial_cajas_mes"].isna().all())
        self.assertEqual(t.loc[t["estado"] == "A", "crecimiento_vs_anio_anterior"].item(), -0.5)

    def test_mapa_sin_coordenadas_de_pdv(self):
        d = mapa._datos(clientes())
        texto = json.dumps(d)
        self.assertNotIn("19.4326077", texto)
        self.assertNotIn("-99.133208", texto)
        self.assertEqual(sum(n for n, r in zip(d["col"]["n"], d["col"]["res"]) if r == 6), 3)


class Cadenas(unittest.TestCase):
    def test_limpieza_infiere_la_franquicia(self):
        n = pd.Series(["O X X O ROMA SUR", "OXXO12605 31", "WAL - MART STA MARIA", "SAM´S CLUB IXTAPALUCA",
                       "GYM BOX XOLALPA", "KK WALMART PERISUR", "FRAGUA 917 CARRET. COSCO", "SUPER FARMA SHOP GO",
                       "WALTMART VICTORIA CENTRO", "COSTCO COAPA COMEDOR"])
        cad, fmt, tipo, limpio, metodo = cadenas.clasificar(n, ["oxxo", "walmart", "costco", "sams"])
        self.assertEqual(cad.fillna("-").tolist(), ["OXXO", "OXXO", "Walmart", "Sam's Club", "-", "-", "-", "-", "Walmart", "Costco"])
        self.assertEqual(metodo[8], "aproximado (verificar)")
        self.assertEqual(limpio[0], "OXXO ROMA SUR")
        self.assertEqual(tipo[9], "Comedor de empleados")

    def test_alias_no_toma_palabras_que_solo_empiezan_igual(self):
        n = pd.Series(["SUPER AMAYA", "MINI SUPER AMARILLO", "MINI SUPER AMAPA", "COSTO", "SAM S CLUB 12", "SUPER AKI 3",
                       "OXXO12605", "SUPERAMA CAMPESTRE", "WAL MART LINCOLN"])
        cad, fmt, tipo, limpio, metodo = cadenas.clasificar(n, ["oxxo", "walmart", "costco", "sams", "super_aki"])
        self.assertEqual(cad.fillna("-").tolist(), ["-", "-", "-", "-", "Sam's Club", "Super Aki", "OXXO", "Walmart", "Walmart"])

    def test_territorios(self):
        t = cadenas.territorios("Mérida=bepensa:Yucatán/Mérida; CDMX=femsa:Ciudad de México")
        self.assertEqual(t, {"Mérida": {"emb": "bepensa", "estado": "Yucatán", "municipio": "Mérida"},
                             "CDMX": {"emb": "femsa", "estado": "Ciudad de México", "municipio": None}})
        self.assertEqual(cadenas.slug("Mérida"), "merida")


class Rastreo(unittest.TestCase):
    def test_variantes_de_oxxo(self):
        n = pd.Series(["OXXO ROMA", "O X X O 123", "0XX0 CENTRO", "O.X.X.O", "OXXO12605", "TIENDA OXO", "OXXXO SUR",
                       "OXX PLAZA", "OX LAS AGUILAS", "MOXXO", "DULCERIA TOXXO", "BOX XOLALPA", "ABARROTES LUPITA", None])
        canal = pd.Series(["", "", "", "", "", "", "", "", "TDC CADENA", "", "ABARROTE", "", "TDC CADENA", ""])
        nivel, pista = rastreo.detectar(n, canal, "oxxo")
        self.assertEqual(nivel.fillna("-").tolist(), ["exacto"] * 5 + ["variante"] * 3 +
                         ["débil", "aproximado", "aproximado", "-", "-", "-"])
        # exacto cuenta; variantes sin pista no (tiendas que imitan el nombre); "OX" con pista TDC CADENA sí;
        # MOXXO/TOXXO sin pista no; la pista sola (sin nombre parecido) no basta
        self.assertEqual(rastreo.cuenta(nivel, pista).tolist(), [True] * 5 + [False] * 3 + [True] + [False] * 5)

    def test_fecha_del_dato_desde_la_ruta(self):
        f = rastreo.fecha_dato
        self.assertEqual(f("drop_zone/ko/mx/femsa/clients_bottler/202604/clients_femsa_mx_raw_202604.parquet"), "2026-04")
        self.assertEqual(f("bronze/ko/mx/bepensa/clients/20261111/clients_conventas_bepensa_mx_topochico_20260702.csv"),
                         "2026-07-02")
        self.assertEqual(f("x/clients_Mexico_FEMSA_25_09_2026.parquet"), "2026-09-25")
        self.assertEqual(f("x/arca_mexico_clients_raw_shared_by_bottler_12012025.csv"), "2025-12-01")
        self.assertEqual(f("x/Rica/Prospección/Ene 2026/Clientes/clientes.csv"), "2026-01")
        self.assertEqual(f("x/Results Ultrasegmentación_SOM_08_14_2025.csv"), "2025-08-14")  # mm_dd_aaaa
        self.assertEqual(f("raw-data/mexico/Colima/mexico_colima_clients_clean_2025_02_19.csv"), "2025-02-19")  # aaaa_mm_dd
        self.assertIsNone(f("raw-data/mexico/Nayar/mexico_nayar_clients.csv"))

    def test_embotellador_desde_la_ruta(self):
        e = rastreo.embotellador
        self.assertEqual(e("processed-data/mexico/Resultados Operaciones/Arca/x.csv"), "arca")
        self.assertEqual(e("ko-raw-data/mx_rica_20261111/geodata/x.csv"), "rica")
        self.assertEqual(e("x/KOF_mexico_femsa_Clients.csv"), "femsa")
        self.assertEqual(e("x/america_clients.csv"), rastreo.SIN_EMB)
        self.assertEqual(e("processed-data/mexico/Resultados Operaciones/TDC/tdc_mexico.csv"), rastreo.SIN_EMB)
        t = rastreo.tipo_fuente
        self.assertEqual(t(".../Rica/SweatPoints/Ago 2026/DeepDive/BC_SweatPoints_TDC/BC_TDC_Rica_Mexico_202608.csv"),
                         "prospección / proveedor")
        self.assertEqual(t(".../Arca/Prospeccion_arca_mx_Noviembre_2025/Clientes/clean_Mexico_ARCA.csv"),
                         "clientes del embotellador")

    def test_columnas_no_confunde_nombres_con_longitud(self):
        c = rastreo.columnas(["pos_id", "customer_org_name_long", "latitude", "longitude", "pos_name", "chnl_trd_chnl_nm"])
        self.assertEqual((c["lat"], c["lon"], c["id"], c["nombre"], c["canal"]),
                         ("latitude", "longitude", "pos_id", ["pos_name"], ["chnl_trd_chnl_nm"]))


class Inventario(unittest.TestCase):
    def base(self, **kw):
        return {"emb": "arca", "cont": "c", "ruta": "drop_zone/ko/mx/arca/x_20260702.parquet", "columna": "canal",
                "moderno": ["Modern"], "tradicional": ["Traditional"], "como": "etiqueta", "subcanal": "sub", **kw}

    def df(self):
        return pd.DataFrame({"pos_id": ["1", "2", "3", "4"], "latitude": [19.4, 20.0, None, 40.0],
                             "longitude": [-99.1, -100.0, -99.0, -99.0], "canal": ["Modern", "Traditional", "Modern", "Modern"],
                             "sub": ["TDC", "ABARROTE", "TDC", "TDC"]})

    def test_solo_cuenta_lat_long_valida(self):
        m = inventario.medir(self.df(), self.base())
        # sin coordenada (3) y fuera del país (4) no cuentan aunque sean Modern
        self.assertEqual((m["filas"], m["con_coord"], m["moderno"], m["tradicional"], m["fecha"]), (4, 2, 1, 1, "2026-07-02"))
        self.assertEqual(m["subcanal"], {"TDC": 1, "ABARROTE": 1})

    def test_todo_tradicional_por_nombre_y_sin_canal(self):
        self.assertEqual(inventario.medir(self.df(), self.base(tradicional="*", moderno=[]))["tradicional"], 2)
        m = inventario.medir(self.df(), self.base(columna=None, tradicional=None))
        self.assertEqual((m["moderno"], m["tradicional"]), (0, 0))

    def test_elige_la_base_con_mas_pdv_del_canal_no_la_mas_nueva(self):
        vieja = {"fecha": "2026-07-02", "tradicional": 261948, "moderno": 0}
        nueva = {"fecha": "2026-09-24", "tradicional": 839, "moderno": 34529}
        self.assertIs(inventario.elegir([vieja, nueva], "tradicional"), vieja)
        self.assertIs(inventario.elegir([vieja, nueva], "moderno"), nueva)
        self.assertIsNone(inventario.elegir([vieja], "moderno"))

    def test_embotelladora_sin_datos_aparece_en_el_resumen(self):
        m = inventario.medir(self.df(), self.base())
        res, js = inventario.resumir([m], "mx")
        self.assertEqual(res["Embotelladora"].tolist(), ["Arca", "Nogales (BRN)"])
        self.assertEqual(res.loc[1, "¿Moderno?"], "No hay datos")
        self.assertTrue(js["Arca"]["moderno"]["tiene"])

    def test_verificar_pasa_y_detecta_incoherencias(self):
        m = inventario.medir(self.df(), self.base())
        res, _ = inventario.resumir([m], "mx")
        self.assertEqual(inventario.verificar([m], res, {"arca"}), [])
        self.assertTrue(any("falta femsa" in e for e in inventario.verificar([m], res, {"arca", "femsa"})))
        roto = {**m, "tradicional": 5}  # más PdV que filas con coordenada
        self.assertTrue(any(e.startswith("ERROR:") and "FIX:" in e for e in inventario.verificar([roto], res)))
        sin_col = inventario.medir(self.df(), self.base(columna="no_existe"))
        self.assertTrue(any("columna de canal" in e for e in inventario.verificar([sin_col], res)))


if __name__ == "__main__":
    unittest.main()
