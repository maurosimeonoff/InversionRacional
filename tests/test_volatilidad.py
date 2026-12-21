import unittest
import inspect
from unittest.mock import patch
import pandas as pd
import actualizar as app


def serie_csv_vix():
    fechas = pd.bdate_range("1990-01-02", periods=110)
    return "\ufeffCboe VIX historical data\n\ufeffDATE,OPEN,HIGH,LOW,CLOSE\n" + "\n".join(
        f"{f:%m/%d/%Y},17,18,16,{17 + i / 100:.2f}" for i, f in enumerate(fechas)
    )


class VolatilidadHistoricalDataTests(unittest.TestCase):
    def test_parsea_y_valida_el_csv_de_vix_de_cboe(self):
        filas = app._parsear_historico_volatilidad(serie_csv_vix())
        self.assertEqual(filas[0]["date"], "1990-01-02")
        self.assertEqual(len(filas), 110)

    def test_rechaza_fechas_duplicadas(self):
        duplicado = "DATE,OPEN,HIGH,LOW,CLOSE\n01/02/1990,17,17,17,17\n01/02/1990,18,18,18,18\n"
        with self.assertRaises(ValueError):
            app._parsear_historico_volatilidad(duplicado)

    def test_actualizacion_concilia_solo_vix_y_ignora_cache_legado_vxo(self):
        previo = {
            "series": {
                "vix": [{"date": "1990-01-02", "value": 17.24}],
                "vxo": [{"date": "1986-01-02", "value": 18.07}],
            },
            "sources": {"vxo": {"name": "Cboe VXO"}},
        }

        class Response:
            text = serie_csv_vix()

            def raise_for_status(self):
                return None

        urls = []

        def fake_get(url, **kwargs):
            urls.append(url)
            return Response()

        with patch.object(app.requests, "get", side_effect=fake_get):
            salida = app.actualizar_historico_volatilidad(previo, True)
        self.assertEqual(urls, [app.VIX_HISTORICO_URL])
        self.assertEqual(set(salida["series"]), {"vix"})
        self.assertEqual(set(salida["sources"]), {"vix"})
        self.assertEqual(len(salida["series"]["vix"]), 110)

    def test_modo_cache_no_consulta_fuentes_y_descarta_vxo_legado(self):
        previo = {
            "series": {
                "vix": [{"date": "1990-01-02", "value": 17.24}],
                "vxo": [{"date": "1986-01-02", "value": 18.07}],
            },
            "sources": {"vix": {}, "vxo": {}},
        }
        with patch.object(app.requests, "get", side_effect=AssertionError("No debe haber red")):
            salida = app.actualizar_historico_volatilidad(previo, False)
        self.assertEqual(salida["series"]["vix"], previo["series"]["vix"])
        self.assertEqual(set(salida["series"]), {"vix"})
        self.assertEqual(set(salida["sources"]), {"vix"})

    def test_reconstruccion_desde_cache_tambien_descarta_vxo(self):
        source = inspect.getsource(app.construir_desde_cache)
        self.assertIn(
            'payload["VOL"] = actualizar_historico_volatilidad(payload.get("VOL"), refrescar=False)',
            source,
        )


if __name__ == "__main__":
    unittest.main()
