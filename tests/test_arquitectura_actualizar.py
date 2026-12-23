import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from inventario_actualizar import analyze_source, render_markdown


class InventarioActualizarTests(unittest.TestCase):
    def test_distingue_referencia_global_de_variables_locales(self):
        source = """CONFIG = 3
def calcular(argumento):
    temporal = 10
    return CONFIG + argumento + temporal
"""
        inventory = analyze_source(source, "fixture.py")

        self.assertEqual(inventory["dependency_graph"]["calcular"], ["CONFIG"])
        self.assertIn("CONFIG", inventory["global_accesses_by_scope"]["calcular"]["reads"])
        self.assertNotIn("temporal", inventory["global_accesses_by_scope"]["calcular"]["reads"])
        self.assertNotIn("argumento", inventory["global_accesses_by_scope"]["calcular"]["reads"])

    def test_detecta_escritura_global_explicita(self):
        source = """CONTADOR = 0
def incrementar():
    global CONTADOR
    CONTADOR += 1
"""
        inventory = analyze_source(source, "fixture.py")
        acceso = inventory["global_accesses_by_scope"]["incrementar"]

        self.assertIn("CONTADOR", acceso["reads"])
        self.assertIn("CONTADOR", acceso["writes"])

    def test_detecta_accesos_dinamicos_e_imports_comodin(self):
        source = """from paquete import *
def ejecutar():
    exec("x = 1")
    eval("x")
    return globals()
"""
        inventory = analyze_source(source, "fixture.py")
        accesos = {(item["call"], item["line"]) for item in inventory["dynamic_accesses"]}

        self.assertEqual(len(inventory["star_imports"]), 1)
        self.assertEqual({name for name, _ in accesos}, {"exec", "eval", "globals"})
        self.assertTrue(all(line > 0 for _, line in accesos))

    def test_identifica_llamadas_de_nivel_superior_y_omite_main(self):
        source = """def construir():
    return 1
inicializar()
if __name__ == "__main__":
    construir()
"""
        inventory = analyze_source(source, "fixture.py")

        self.assertEqual(
            [(item["call"], item["line"]) for item in inventory["top_level_calls"]],
            [("inicializar", 3)],
        )

    def test_detecta_definiciones_duplicadas_y_rangos_de_lineas(self):
        source = """def repetida():
    return 1
class Unica:
    pass
def repetida():
    return 2
"""
        inventory = analyze_source(source, "fixture.py")
        repetidas = [
            row for row in inventory["top_level_symbols"]
            if row["name"] == "repetida" and row["kind"] == "FunctionDef"
        ]

        self.assertEqual(inventory["duplicate_functions_classes"], ["repetida"])
        self.assertEqual(len(repetidas), 2)
        self.assertEqual(repetidas[0]["line"], 1)
        self.assertEqual(repetidas[0]["end_line"], 2)
        self.assertEqual(repetidas[1]["line"], 5)

    def test_incluye_hash_reproducible_y_resumen_markdown(self):
        source = "VALOR = 42\n"
        inventory = analyze_source(source, "fixture.py")
        markdown = render_markdown(inventory)

        self.assertEqual(len(inventory["sha256"]), 64)
        self.assertIn("fixture.py", markdown)
        self.assertIn("SHA-256", markdown)
        self.assertIn("VALOR", markdown)


if __name__ == "__main__":
    unittest.main()
