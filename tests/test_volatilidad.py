import unittest
from unittest.mock import patch
import pandas as pd
import actualizar as app


def serie_csv_vix():
    fechas = pd.bdate_range("1990-01-02", periods=110)
    return "DATE,OPEN,HIGH,LOW,CLOSE\n" + "\n".join(
        f"{f:%m/%d/%Y},17,18,16,{17 + i / 100:.2f}" for i, f in enumerate(fechas)
    )


def serie_csv_vxo():
    fechas = pd.bdate_range("1986-01-02", periods=110)
    return "observation_date,VXOCLS\n" + "\n".join(
        f"{f:%Y-%m-%d},{18 + i / 100:.2f}" for i, f in enumerate(fechas)
    )


class VolatilidadHistoricalDataTests(unittest.TestCase):
    def test_parsea_y_valida_el_csv_de_vix_de_cboe(self):
        filas = app._parsear_historico_volatilidad(serie_csv_vix(), "vix")
        self.assertEqual(filas[0]["date"], "1990-01-02")
        self.assertEqual(len(filas), 110)

    def test_parsea_vxo_de_fred(self):
        filas = app._parsear_historico_volatilidad(serie_csv_vxo(), "vxo")
        self.assertEqual(filas[0]["date"], "1986-01-02")
        self.assertEqual(len(filas), 110)

    def test_rechaza_fechas_duplicadas(self):
        duplicado = "DATE,OPEN,HIGH,LOW,CLOSE\n01/02/1990,17,17,17,17\n01/02/1990,18,18,18,18\n"
        with self.assertRaises(ValueError):
            app._parsear_historico_volatilidad(duplicado, "vix")

    def test_actualizacion_concilia_y_conserva_historico_si_falla_una_fuente(self):
        previo = {"series": {"vix": [{"date": "1990-01-02", "value": 17.24}], "vxo": [{"date": "1986-01-02", "value": 18.07}]}, "sources": {}}
        class Response:
            def __init__(self, text): self.text = text
            def raise_for_status(self): return None
        def fake_get(url, **kwargs):
            if "VIX_History" in url: return Response(serie_csv_vix())
            raise RuntimeError("FRED temporalmente no disponible")
        with patch.object(app.requests, "get", side_effect=fake_get):
            salida = app.actualizar_historico_volatilidad(previo, True)
        self.assertEqual(len(salida["series"]["vix"]), 110)
        self.assertEqual(len(salida["series"]["vxo"]), 1)
        self.assertTrue(salida["sources"]["vxo"]["error"])

    def test_modo_cache_no_consulta_fuentes(self):
        previo = {"series": {"vix": [{"date": "1990-01-02", "value": 17.24}], "vxo": []}, "sources": {}}
        with patch.object(app.requests, "get", side_effect=AssertionError("No debe haber red")):
            salida = app.actualizar_historico_volatilidad(previo, False)
        self.assertEqual(salida["series"]["vix"], previo["series"]["vix"])
        self.assertEqual(salida["series"]["vxo"], [])


if __name__ == "__main__":
    unittest.main()
