import json
import io
import os
import re
import math
import asyncio
import shutil
import sys
import subprocess
import tempfile
import textwrap
import types
from datetime import datetime as DateTime, timedelta
import unittest
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

import actualizar as app


def leer_fuente_actualizar():
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "actualizar.py")
    with open(ruta, encoding="utf-8") as archivo:
        return archivo.read()


class CarteraInterfazTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required to validate shared portfolio URLs")
    def test_enlace_compartido_valida_version_y_ponderaciones(self):
        inicio = self.source.index("function decodificarCarteraCompartida(valor){")
        fin = self.source.index("\nconst carteraCompartidaUrl", inicio)
        funcion = self.source[inicio:fin]
        casos = [
            "v1:34:33:33",
            "v1:100:0:0",
            "v1:0:0:100",
            "v1:60:25:15",
            "v1:60:20:15",
            "v1:101:0:-1",
            "v1:50.5:25:24.5",
            "v1:+60:25:15",
            "v1:060:25:15",
            "v2:60:25:15",
            "v1:60:25",
            "v1:60:25:15:0",
        ]
        script = (
            funcion
            + "\nconst casos = "
            + json.dumps(casos)
            + "; console.log(JSON.stringify(casos.map(decodificarCarteraCompartida)));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        for indice in (0, 1, 2, 3):
            self.assertEqual(datos[indice]["estado"], "valido")
        self.assertEqual(datos[0]["pesos"], {"S": 34, "Q": 33, "B": 33})
        self.assertEqual(datos[3]["pesos"], {"S": 60, "Q": 25, "B": 15})
        for dato in datos[4:]:
            self.assertEqual(dato["estado"], "invalido")


    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as archivo:
            cls.source = archivo.read()


    def test_ponderacion_no_muestra_ajustes_tecnicos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function renderBarrasPonderacion")
        fin = source.index("function render(){", inicio)
        grafico = source[inicio:fin]
        self.assertNotIn("Ajuste neto SPY", source)
        self.assertNotIn("ajuste", grafico.lower())
        self.assertIn("const posicionesRows=visibleRows.filter(r=>!r.ajuste)", source)
        self.assertIn("const scopeTotal=visibleRows.reduce((a,r)=>a+r.T,0)", source)
        self.assertIn("const seleccionadas=posicionesRows.slice(0,cantidad),visibles=seleccionadas;", source)
        self.assertIn("Math.min(100,100*acumuladoActual/scopeTotal)", source)
        self.assertIn("Math.min(100,100*visibles.reduce((a,r)=>a+r.T,0)/scopeTotal)", source)
        self.assertIn("const filas=(renderDetalle(calc())?.filas||[]).filter(r=>!r.ajuste).slice()", source)
        self.assertIn("const todas=renderDetalle(calc())?.filas||[]", source)
        self.assertIn("const total=todas.reduce((a,r)=>a+r.T,0)", source)

    def test_criterios_visuales_transversales_y_estabilidad_de_graficos(self):
        source = leer_fuente_actualizar()
        self.assertIn("textposition:'outside'", source)
        self.assertIn("grid-template-columns:minmax(0,1fr) minmax(0,1fr)", source)
        self.assertNotIn("minmax(0,2fr)", source)
        self.assertIn('id="consolidadoGlobal"', source)
        self.assertIn('id="consolidadoSector"', source)
        self.assertIn('id="consolidadoIndustria"', source)
        self.assertNotIn('id="drillBack"', source)
        self.assertIn("n.style.fill='#E2C3FF'", source)
        self.assertIn("--ir-space:12px", source)
        self.assertIn("#w .pages{padding:12px!important;height:100%!important", source)
        self.assertIn("#w #p6 #spxCombined{flex:0 0 auto!important;height:auto!important", source)
        resize_spx = source[source.index("function resizeSPX()"):source.index("// El sonido sintetizado anterior")]
        self.assertIn("pageRect.bottom-graphRect.top-4", resize_spx)
        self.assertIn("graph.style.setProperty('height'", resize_spx)
        self.assertIn("#w #p1>.sc{margin-top:var(--ir-space)", source)
        self.assertIn("automargin:false", source)
        self.assertIn("uirevision:'opt-weight-static'", source)
        self.assertIn("panel.dataset.firma===firma", source)
        self.assertIn("panel.querySelector('#optWeightDonut')", source)
        bloque_optimo = source[source.index("function actualizarPanelOptimo"):source.index("function reactOpt")]
        self.assertNotIn("Plotly.Plots.resize", bloque_optimo)
        self.assertIn("function ajustarTamanoAnilloOptimo(){try{Plotly.Plots.resize('optWeightDonut')}", source)
        self.assertIn("transition:{duration:0}", bloque_optimo)
        self.assertIn("transition:{duration:0}", source)
        self.assertIn("white-space:nowrap!important", source)
        self.assertIn("#w #p6 .spx-card{flex:0 0 auto", source)
        self.assertIn("margin:{l:36,r:136,t:18,b:30}", source)
        self.assertIn("domain:[0,0.88]", source)
        self.assertIn("position:0.90", source)
        self.assertIn("position:0.95", source)
        self.assertIn("position:0.995", source)
        self.assertIn("tickmode:'array',tickvals:earningsAxis.tickvals", source)
        self.assertIn("tickfont:{size:13,color:'#A100FF'}", source)
        self.assertIn("linecolor:'#9A8EA4',tickfont:{size:13,color:'#D8CEE1'}", source)
        self.assertIn("tickfont:{size:13,color:'#D8CEE1'}", source)

        self.assertNotIn('id="spxOptimo"', source)
        self.assertNotIn('id="spxEfficiency"', source)
        self.assertNotIn("Δ patrimonio vs. SPY", source)
        self.assertNotIn("Caída máxima · estrategia / SPY", source)
        self.assertIn(".toFixed(1)+' años'", source)
        self.assertIn("fmtN(margenActual,0)+'%'", source)
        self.assertIn("fmtN(Math.abs(deltaMargen),0)+'%)'", source)


    def test_presets_de_cartera_siguen_el_orden_de_comparativa(self):
        inicio = self.source.index('<section id="p1"')
        fin = self.source.index('<section id="p2"', inicio)
        cartera = self.source[inicio:fin]
        ids = ["applyOpt", "restore", "equalWeights", "spy100", "qqq100", "brk100"]
        posiciones = [cartera.index(f'id="{identificador}"') for identificador in ids]
        self.assertEqual(posiciones, sorted(posiciones))
        for etiqueta in ("Óptimo", "Cartera", "Igual", ">SPY</button>", ">QQQ</button>", ">BRK</button>"):
            self.assertIn(etiqueta, cartera)


    def test_detalle_se_puebla_antes_de_renderizar_los_graficos(self):
        inicio = self.source.index("function render(){")
        fin = self.source.index("let q=0", inicio)
        render = self.source[inicio:fin]
        self.assertIn("const c=calc(),detalle=renderDetalle(c);", render)
        self.assertLess(render.index("renderDetalle(c);"), render.index("renderBarrasPonderacion(visibles,scopeTotal);"))
        detalle = self.source[self.source.index("function renderDetalle(c)"):self.source.index("function render(){")]
        self.assertIn("return {baseRows,filas:baseRows};", detalle)
        self.assertNotIn('id="tf"', self.source)
        self.assertNotIn('class="sc"><table', self.source)
        self.assertNotIn('id="tfExtraColumnsToggle"', self.source)
        self.assertNotIn("$('tf')", self.source)


    def test_concentracion_usa_posiciones_y_muestra_quince_por_defecto(self):
        source = leer_fuente_actualizar()
        self.assertIn('id="topN" type="number" min="1" max="536" step="1" value="15"', source)
        self.assertIn("El '+porcentajeActivos+'% de las posiciones ('+cantidad+' de '+posicionesRows.length+') pondera el '+concentracion+' del peso de la cartera.", source)

    def test_cartera_consolidado_izquierda_y_grafico_ponderacion_derecha(self):
        inicio = self.source.index('<section id="p1"')
        fin = self.source.index('<section id="p2"', inicio)
        cartera = self.source[inicio:fin]
        self.assertLess(cartera.index('class="consolidado-panel"'), cartera.index('class="ponderacion-panel"'))
        self.assertIn('<div id="g2" role="img"', cartera)
        self.assertIn("renderBarrasPonderacion(visibles,scopeTotal);", self.source)
        self.assertNotIn('id="weightTable"', self.source)
        self.assertIn("barmode:'stack'", self.source)
        self.assertIn("name:'Cobertura'", self.source)
        self.assertIn("yaxis:'y2'", self.source)
        self.assertNotIn('id="tf"', cartera)
        self.assertIn('id="consolidadoGlobal"', cartera)
        self.assertIn('id="consolidadoSector"', cartera)
        self.assertIn('id="consolidadoIndustria"', cartera)
        self.assertNotIn('id="drillBack"', cartera)
        self.assertIn("grid-template-columns:minmax(0,1fr) minmax(0,1fr)", self.source)
        self.assertNotIn("minmax(0,2fr)", self.source)
        self.assertIn("pondera el '+concentracion+' del peso de la cartera.", self.source)
        self.assertIn("('+cantidad+' de '+posicionesRows.length+')", self.source)
        self.assertIn("const posicionesRows=visibleRows.filter(r=>!r.ajuste)", self.source)
        self.assertNotIn("r.ajuste?'Ajuste neto SPY'", self.source)
        self.assertIn("range:[minTotal<0?minTotal*1.25:0,maxTotal/0.90]", self.source)
        self.assertIn("const base=Math.max(11,Math.min(13.5,ancho/30));", self.source)
        self.assertIn("ticktext:marcasEje.map(v=>fmtN(v,0)+'%')", self.source)
        self.assertIn("title:{text:'Cobertura acumulada'", self.source)


    def test_simbolos_privados_y_enlaces_ir_en_ponderacion(self):
        self.assertIn("P={t:'Privados',l:'Privados'", self.source)
        self.assertIn("r.l==='Privados'?'Privados'", self.source)
        self.assertIn("precios de mercado de CNBC del último cierre disponible", self.source)
        self.assertIn("valor implícito de mercado: capitalización", self.source)
        self.assertIn("efectivo neto del último balance oficial", self.source)
        self.assertIn("no de CNBC", self.source)
        self.assertNotIn("efectivo neto de CNBC", self.source)
        self.assertIn("function renderBarrasPonderacion(visibles,scopeTotal)", self.source)
        self.assertIn("function conectarEnlacesPonderacion(filas)", self.source)
        self.assertIn("window.open(url,'_blank','noopener,noreferrer')", self.source)
        self.assertIn("if(url==='/InversionRacional/privados')show(4)", self.source)
        self.assertIn("n.style.fill='#E2C3FF'", self.source)
        self.assertNotIn("function renderTablaPonderacion", self.source)
        self.assertNotIn("weightTable", self.source)
        self.assertNotIn('id="tf"', self.source)


    def test_enlace_ir_se_extrae_del_sitio_corporativo(self):
        class Respuesta:
            status_code = 200
            url = "https://corporate.example/"

            def iter_content(self, chunk_size):
                yield b'<html><a href="/investors">Investors</a><a href="/ir">Investor Relations</a></html>'

            def close(self):
                pass

        with patch.object(app.requests, "get", return_value=Respuesta()):
            self.assertEqual(
                app._enlace_ir_desde_homepage("https://corporate.example"),
                ("https://corporate.example/ir", True),
            )

    def test_verificador_ir_identifica_portales_por_titulo_y_rechaza_homepage(self):
        class Respuesta:
            status_code = 200
            url = "https://empresa.example/"
            encoding = "utf-8"

            def __init__(self, contenido):
                self.contenido = contenido

            def iter_content(self, chunk_size):
                yield self.contenido

            def close(self):
                pass

        homepage = Respuesta(
            b"<html><head><title>Empresa - Inicio</title></head>"
            b"<body><a>Investor Relations</a><p>Productos y servicios</p></body></html>"
        )
        portal = Respuesta(
            b"<html><head><title>Empresa | Investor Relations</title></head>"
            b"<body>Financial Results</body></html>"
        )
        with patch.object(app.requests, "get", return_value=homepage):
            self.assertEqual(app._verificar_enlace_ir("https://empresa.example/"), (None, True))
        with patch.object(app.requests, "get", return_value=portal):
            self.assertEqual(
                app._verificar_enlace_ir("https://empresa.example/"),
                ("https://empresa.example/", True),
            )

    def test_verificador_reconoce_overview_oficial_de_gpc(self):
        class Respuesta:
            status_code = 200
            url = "https://www.genpt.com/overview"

            def close(self):
                pass

            def iter_content(self, chunk_size):
                raise AssertionError("No debe descargar el cuerpo de un portal reconocido")

        with patch.object(app.requests, "get", return_value=Respuesta()):
            self.assertEqual(
                app._verificar_enlace_ir("https://www.genpt.com/overview"),
                ("https://www.genpt.com/overview", True),
            )

    def test_verificador_ir_trata_bloqueos_automaticos_como_inconclusos(self):
        class Respuesta:
            status_code = 403
            url = "https://empresa.example/"
            def close(self):
                pass

        with patch.object(app.requests, "get", return_value=Respuesta()):
            self.assertEqual(
                app._verificar_enlace_ir("https://empresa.example/"),
                (None, False),
            )

    def test_resolver_ir_reemplaza_un_destino_cacheado_que_dejo_de_ser_ir(self):
        import types
        yf = types.ModuleType("yfinance")
        yf.Ticker = lambda symbol: types.SimpleNamespace(
            info={"irWebsite": "https://ir.nuevo.example/"}
        )
        llamadas = []

        def verificar(url):
            llamadas.append(url)
            return (None, True) if url == "https://empresa.example/" else (url, True)

        with patch.dict(sys.modules, {"yfinance": yf}), patch.object(
            app, "_verificar_enlace_ir", side_effect=verificar
        ):
            resultado = app.resolver_enlaces_ir(
                ["NUEVO"], {"NUEVO": "https://empresa.example/"}
            )
        self.assertEqual(resultado["NUEVO"], "https://ir.nuevo.example/")
        self.assertEqual(llamadas, ["https://empresa.example/", "https://ir.nuevo.example/"])

    def test_resolver_ir_revalida_enlaces_del_cache(self):
        existentes = {
            "AAPL": app.IR_OFICIALES["AAPL"],
            "MSFT": "__SIN_IR__",
        }
        with patch.object(
            app, "_verificar_enlace_ir", side_effect=lambda url: (url, True)
        ) as verificar:
            resultado = app.resolver_enlaces_ir(["AAPL", "MSFT"], existentes)
        self.assertEqual(resultado, existentes)
        verificar.assert_called_once_with(app.IR_OFICIALES["AAPL"])


    def test_resolver_ir_completa_emisores_con_pagina_oficial_verificada(self):
        existentes = {"AAPL": "__SIN_IR__", "MSFT": "https://www.microsoft.com/en-us/investor/default"}
        with patch.object(
            app, "_verificar_enlace_ir", side_effect=lambda url: (url, True)
        ):
            resultado = app.resolver_enlaces_ir(["AAPL", "MSFT"], existentes)
        self.assertEqual(resultado["AAPL"], "https://investor.apple.com/investor-relations/")
        self.assertEqual(resultado["MSFT"], existentes["MSFT"])
        self.assertGreaterEqual(len(app.IR_OFICIALES), 200)
        self.assertEqual(app.IR_OFICIALES["SPCX"], "https://ir.spacex.com/investors/")
        self.assertEqual(
            {
                ticker: app.IR_OFICIALES[ticker]
                for ticker in (
                    "ADBE", "CMCSA", "8053:TYO", "8058:TYO", "SPCX", "MAR",
                    "ACGL", "ARES", "BA", "DHI", "ERIE", "EXC",
                    "GPC", "NWS", "RMD", "SCHW", "TFC", "TTWO", "UHS", "HONA", "VMRK", "VYLR"
                )
            },
            {
                "ADBE": "https://www.adobe.com/investor-relations.html",
                "CMCSA": "https://www.cmcsa.com/investors",
                "8053:TYO": "https://www.sumitomocorp.com/en/jp/ir/",
                "8058:TYO": "https://www.mitsubishicorp.com/jp/en/ir/",
                "SPCX": "https://ir.spacex.com/investors/",
                "GPC": "https://www.genpt.com/overview",
                "MAR": "https://marriott.gcs-web.com/investor-relations",
                "ACGL": "https://ir.archgroup.com/overview/",
                "ARES": "https://www.ir.ares.com/",
                "BA": "https://investors.boeing.com/investors/overview/",
                "DHI": "https://investor.drhorton.com/",
                "ERIE": "https://www.erieinsurance.com/investors",
                "EXC": "https://investors.exeloncorp.com/",
                "NWS": "https://investors.newscorp.com/",
                "RMD": "https://investor.resmed.com/",
                "SCHW": "https://www.aboutschwab.com/investor-relations",
                "TFC": "https://ir.truist.com/",
                "TTWO": "https://www.take2games.com/ir",
                "UHS": "https://ir.uhs.com/investor-overview",
                "HONA": "https://investor.honeywellaerospace.com/",
                "VMRK": "https://investors.vivmarkresidential.com/",
                "VYLR": "https://www.vylor.com/en/investors/",
            },
        )


    def test_resolver_ir_adapta_el_cache_a_altas_y_bajas_del_universo(self):
        import types
        yf = types.ModuleType("yfinance")
        llamadas = []

        def ticker(symbol):
            llamadas.append(symbol)
            return types.SimpleNamespace(info={"irWebsite": "https://ir.nuevo.example/"})

        yf.Ticker = ticker
        cache = {
            "ADBE": "__SIN_IR__",
            "NUEVO": None,
            "RETIRADO": "https://ir.retirado.example/",
        }
        with patch.dict(sys.modules, {"yfinance": yf}), patch.object(
            app, "_verificar_enlace_ir",
            side_effect=lambda url: (url, True),
        ):
            resultado = app.resolver_enlaces_ir(
                ["ADBE", "NUEVO"], cache, reintentar_sin_ir=True
            )
        self.assertEqual(resultado["ADBE"], app.IR_OFICIALES["ADBE"])
        self.assertEqual(resultado["NUEVO"], "https://ir.nuevo.example/")
        self.assertNotIn("RETIRADO", resultado)
        self.assertEqual(llamadas, ["NUEVO"])

    def test_resolver_ir_reintenta_un_cache_negativo_una_vez(self):
        import types
        yf = types.ModuleType("yfinance")
        llamadas = []

        def ticker(symbol):
            llamadas.append(symbol)
            return types.SimpleNamespace(info={"irWebsite": "https://ir.example.com/"})

        yf.Ticker = ticker
        with patch.dict(sys.modules, {"yfinance": yf}), patch.object(
            app, "_verificar_enlace_ir", return_value=("https://ir.example.com/", True)
        ):
            resultado = app.resolver_enlaces_ir(
                ["MSFT"], {"MSFT": "__SIN_IR__"}, reintentar_sin_ir=True
            )
        self.assertEqual(resultado["MSFT"], "https://ir.example.com/")
        self.assertEqual(llamadas, ["MSFT"])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the Consolidado level buttons")
    def test_botones_consolidado_fijan_nivel_y_limpian_el_detalle(self):
        inicio = self.source.index("function seleccionarNivelConsolidado(nivel){")
        fin = self.source.index("\nfunction seleccionarFuenteMacro", inicio)
        funcion = self.source[inicio:fin]
        script = (
            "let vistaConsolidado='macro',sectorDrill='Salud',industryDrill='Software',pesoAnteriorMacro=null,consolidadoFadePendiente=false,consolidadoAutoTimer=0,dibujados=0;const window={clearTimeout:()=>{}};"
            "const go=()=>dibujados++;const limpiarNavegacion=()=>{sectorDrill=null;industryDrill=null;};"
            "const marcarPreset=()=>{};const actualizarEstadoEstablecer=()=>{};const sync=()=>{};"
            + funcion
            + ";seleccionarNivelConsolidado('sector');const sector=[vistaConsolidado,sectorDrill,industryDrill];"
            + "seleccionarNivelConsolidado('industria');const industria=[vistaConsolidado,sectorDrill,industryDrill];"
            + "seleccionarNivelConsolidado('global');const global=[vistaConsolidado,sectorDrill,industryDrill];"
            + "seleccionarNivelConsolidado('invalido');console.log(JSON.stringify([sector,industria,global,dibujados,consolidadoFadePendiente]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [["sectores", None, None], ["industrias", None, None], ["macro", None, None], 3, True])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test stable Consolidado donut geometry")
    def test_consolidado_anillo_mantiene_centro_y_ajusta_etiquetas(self):
        inicio = self.source.index("function donutDomain(id,grande=false){")
        fin = self.source.index("\nfunction dibujarConsolidado", inicio)
        funciones = self.source[inicio:fin]
        script = (
            "const $=()=>({clientWidth:420,clientHeight:320});const BG='#09080F';"
            + funciones
            + ";const macroLabels=['SPY','QQQ','BRK'];"
            + "const sectorLabels=['Energía','Materiales','Industrial','Discrecional','Básico','Salud','Finanzas','Tecnología','Comunicación','Utilidades','Inmobiliario'];"
            + "const dm=donutDomain('g3'),ds=donutDomain('g3');"
            + "const tm=pie(macroLabels,[60,25,15],['#A100FF','#FF50A0','#E6E6DC'],0,75,dm,macroLabels,donutLabelSize('g3',macroLabels.length,macroLabels));"
            + "const ts=pie(sectorLabels,Array(11).fill(100/11),Array(11).fill('#777777'),0,75,ds,sectorLabels,donutLabelSize('g3',sectorLabels.length,sectorLabels));"
            + "console.log(JSON.stringify({dm,ds,macroSize:tm.textfont.size,sectorSize:ts.textfont.size,"
            + "macroAutomargin:tm.automargin,sectorAutomargin:ts.automargin,"
            + "macroTextPosition:tm.textposition,sectorTextPosition:ts.textposition,"
            + "macroChars:donutLabelMaxChars('g3',tm.textfont.size),sectorChars:donutLabelMaxChars('g3',ts.textfont.size)}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["dm"], datos["ds"])
        self.assertAlmostEqual(sum(datos["dm"]["x"]) / 2, 0.5)
        self.assertAlmostEqual(sum(datos["dm"]["y"]) / 2, 0.5)
        self.assertFalse(datos["macroAutomargin"])
        self.assertFalse(datos["sectorAutomargin"])
        self.assertEqual(datos["macroTextPosition"], "outside")
        self.assertEqual(datos["sectorTextPosition"], "outside")
        self.assertLess(datos["dm"]["x"][1] - datos["dm"]["x"][0], 0.45)
        self.assertLess(datos["dm"]["y"][1] - datos["dm"]["y"][0], 0.55)
        self.assertGreaterEqual(datos["macroSize"], 13.5)
        self.assertGreaterEqual(datos["sectorSize"], 12.5)
        self.assertLess(datos["sectorSize"], datos["macroSize"])
        self.assertGreaterEqual(datos["sectorChars"], 8)
        self.assertLessEqual(datos["sectorChars"], 18)


    def test_consolidado_pasa_a_sector_siete_segundos_despues_de_la_bienvenida(self):
        self.assertIn("consolidadoAutoTimer", self.source)
        self.assertIn("},7000);", self.source)
        self.assertIn("if(tab===1&&vistaConsolidado==='macro'&&!sectorDrill&&!industryDrill)", self.source)
        self.assertIn("if(consolidadoAutoTimer){window.clearTimeout(consolidadoAutoTimer);consolidadoAutoTimer=0;}", self.source)
        self.assertIn("seleccionarNivelConsolidado('sector')", self.source)


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test vertical sector bars and cumulative allocation")
    def test_consolidado_sector_e_industria_usan_treemap(self):
        inicio = self.source.index("function renderTreemapConsolidado(grupos,total,detalleOrigen,etiquetaNivel='Sector'){")
        fin = self.source.index("\nfunction render(){", inicio)
        funcion = self.source[inicio:fin]
        script = (
            "const Plotly={react:(id,trazas,layout,cfg)=>({id,trazas,layout})};"
            "const L0={paper_bgcolor:'#09080F'},cfg={};"
            "const col=s=>'#A100FF';"
            "const dibujarConsolidado=(trazas,layout)=>({id:'g3',trazas,layout});"
            "const detalleOrigen=g=>'SPY '+g.S+' + QQQ '+g.Q+' + BRK '+g.B;"
            + funcion
            + ";const grupos=[{sector:'Tecnología',etiqueta:'Tecnología de la información',clave:'Tecnología',T:22.5,S:15,Q:6,B:1.5,color:'#E5DDF9'},"
            + "{sector:'Comunicación',etiqueta:'Servicios de comunicación',clave:'Comunicación',T:14,S:8,Q:5,B:1,color:'#A6A6A6'},"
            + "{sector:'Industrial',etiqueta:'Industriales',clave:'Industrial',T:9,S:6,Q:2,B:1,color:'#2D1B45'}];"
            + "const r=renderTreemapConsolidado(grupos,100,detalleOrigen,'Sector');"
            + "console.log(JSON.stringify({id:r.id,tipo:r.trazas[0].type,labels:r.trazas[0].labels,values:r.trazas[0].values,"
            + "percent:r.trazas[0].texttemplate,parents:r.trazas[0].parents,uid:r.trazas[0].uid,hover:r.trazas[0].hovertemplate,"
            + "font:r.trazas[0].textfont.color,fontSize:r.trazas[0].textfont.size,minSize:r.layout.uniformtext.minsize,"
            + "transition:r.layout.transition.duration}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["id"], "g3")
        self.assertEqual(datos["tipo"], "treemap")
        self.assertEqual(datos["labels"], ["Tecnología de la información", "Servicios de comunicación", "Industriales"])
        self.assertEqual(datos["values"], [22.5, 14, 9])
        self.assertEqual(datos["parents"], ["", "", ""])
        self.assertIn("%{percentRoot:.1%}", datos["percent"])
        self.assertIn("Peso:", datos["hover"])
        self.assertEqual(datos["font"], ["#171321", "#171321", "#FFFFFF"])
        self.assertEqual(datos["fontSize"], 15)
        self.assertEqual(datos["minSize"], 12)
        self.assertEqual(datos["transition"], 0)
        self.assertIn("const filasArea=gruposSector.map(g=>({sector:g.sector,etiqueta:nombres[g.sector]||g.sector", self.source)
        self.assertIn("renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Sectores')", self.source)
        self.assertIn("renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Industrias')", self.source)
        self.assertIn("renderTreemapConsolidado(filasArea,totalIndustria,g=>g.info,'Empresas')", self.source)
        self.assertIn("renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Industrias')", self.source)

    def test_industria_usa_singular_cuando_hay_una_empresa_destacada(self):
        self.assertIn("principales.length===1?'empresa destacada':'empresas destacadas'", self.source)


class GananciasEficienciaTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the SPY/UST rotation simulation")
    def test_cuenta_operaciones_completas_y_conserva_posicion_en_zona_intermedia(self):
        source = leer_fuente_actualizar()
        inicio = source.index("const SPX_FRICCION=")
        fin = source.index("\nfunction spxFmtPct", inicio)
        funciones = source[inicio:fin]
        precios = [
            {"date": "2020-01-01", "value": 100},
            {"date": "2020-01-02", "value": 90},
            {"date": "2020-01-03", "value": 95},
            {"date": "2020-01-04", "value": 100},
            {"date": "2020-01-05", "value": 105},
        ]
        eventos = [
            {"date": "2019-12-31", "tipo": "Compra"},  # Verde previa: no genera operación.
            {"date": "2020-01-01", "tipo": "Venta"},  # Primera roja: SPY -> bono al cierre de la señal.
            {"date": "2020-01-02", "tipo": None},  # Zona intermedia: conserva bono.
            {"date": "2020-01-03", "tipo": "Compra"},  # Verde: bono -> SPY al cierre de la señal.
        ]
        mercado = {"precios": precios, "indiceBonos": [1, 1, 1, 1, 1], "tenor": "0"}
        script = (
            funciones
            + ";const vinculados=spxVincularEventos("
            + json.dumps(eventos) + "," + json.dumps(precios) + ");"
            + "const r=spxSimularEstrategia(vinculados,"
            + json.dumps(mercado)
            + ",80,20);console.log(JSON.stringify(r));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["operaciones"], 1)
        self.assertEqual([x["estado"] for x in datos["cambios"]], ["BONO", "SPY"])
        self.assertEqual([x["date"] for x in datos["cambios"]], ["2020-01-02", "2020-01-04"])
        esperado = ((1 / (100 / 90)) * (1 - 0.001815) ** 4 - 1) * 100
        self.assertAlmostEqual(datos["diferencial"], esperado, places=9)
        self.assertEqual(datos["detalle"], [{"venta": "2020-01-02", "compra": "2020-01-04"}])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to reconcile absolute strategy capital")
    def test_spx_reconcilia_capital_final_delta_costos_y_ciclos_abiertos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("const SPX_FRICCION=")
        fin = source.index("\nfunction spxFmtPct", inicio)
        funciones = source[inicio:fin]
        precios = [
            {"date": "2020-01-01", "value": 100},
            {"date": "2020-01-02", "value": 110},
            {"date": "2020-01-03", "value": 105},
            {"date": "2020-01-04", "value": 90},
            {"date": "2020-01-05", "value": 120},
            {"date": "2020-01-06", "value": 130},
        ]
        eventos = [
            {"date": "2019-12-31", "tipo": "Venta"},
            {"date": "2020-01-03", "tipo": "Compra"},
            {"date": "2020-01-05", "tipo": "Venta"},
        ]
        bonos = [1, 1.005, 1.01, 1.015, 1.02, 1.025]
        mercado = {"precios": precios, "indiceBonos": bonos, "tenor": "tbill3m"}
        script = (
            funciones
            + ";const precios=" + json.dumps(precios) + ";"
            + "const eventos=" + json.dumps(eventos) + ";"
            + "const mercado=" + json.dumps(mercado) + ";"
            + "const vinculados=spxVincularEventos(eventos,precios);"
            + "const r=spxSimularEstrategia(vinculados,mercado,1,-1);"
            + "console.log(JSON.stringify({r,vinculados}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        r = datos["r"]
        costo = 0.001815
        factor_estrategia = (1 - costo) ** 6 * 1.015 * (130 / 90)
        factor_spy = 130 / 100
        capital_estrategia = 100 * factor_estrategia
        capital_spy = 100 * factor_spy
        self.assertEqual(r["capitalInicialUSD"], 100)
        self.assertAlmostEqual(r["capitalFinalEstrategiaUSD"], capital_estrategia, places=9)
        self.assertAlmostEqual(r["capitalFinalSPYUSD"], capital_spy, places=9)
        self.assertAlmostEqual(r["diferencialAcumulado"], capital_estrategia - capital_spy, places=9)
        self.assertEqual(r["operaciones"], 1)
        self.assertEqual(len([x for x in r["detalle"] if not x.get("cierreFinal")]), 1)
        self.assertEqual(len(r["detalle"]), 2)
        self.assertTrue(r["detalle"][-1]["cierreFinal"])
        self.assertAlmostEqual(
            r["diferencial"],
            ((1.015 / (90 / 100)) * (1 - costo) ** 4 - 1) * 100,
            places=9,
        )
        self.assertLess(abs(r["diferencialAcumulado"]), 100, r)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to verify the out-of-sample minimum")
    def test_spx_fuera_de_muestra_oculta_delta_con_menos_de_diez_ciclos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxFmtPct(")
        fin = source.index("\nfunction spxCagr", inicio)
        funciones = source[inicio:fin]
        resultados = [
            {"corte": "1999-12-31", "resultado": {"operaciones": 2, "diferencialAcumulado": -10896}},
            {"corte": "2006-12-31", "resultado": {"operaciones": 10, "diferencialAcumulado": 125.7}},
            {"corte": "2013-12-31", "resultado": None},
        ]
        script = (
            funciones
            + ";const resultados=" + json.dumps(resultados) + ";"
            + "console.log(JSON.stringify(resultados.map(spxEtiquetaFueraMuestra)));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        etiquetas = json.loads(resultado.stdout)
        self.assertEqual(etiquetas, [
            "1999: pendiente (2/10 ciclos)",
            "2006: +$126 (10 ciclos)",
            "2013: s/d",
        ])
        self.assertNotIn("10,896", etiquetas[0])
        self.assertIn("spxEtiquetaFueraMuestra", source)
        self.assertIn("ciclos<10", source)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test UST daily compounding")
    def test_tasa_ust_se_capitaliza_sin_anticipar_observaciones_futuras(self):
        source = leer_fuente_actualizar()
        inicio = source.index("const SPX_FRICCION=")
        fin = source.index("\nfunction spxFmtPct", inicio)
        funciones = source[inicio:fin]
        script = (
            "const SPX={ust1y_series:["
            "{date:'2020-01-01',ust1y_pct:10},"
            "{date:'2020-01-03',ust1y_pct:20}]};"
            + funciones
            + ";const m=spxPrepararMercado('1y',["
            + "{date:'2020-01-01',value:100},"
            + "{date:'2020-01-02',value:100},"
            + "{date:'2020-01-03',value:100},"
            + "{date:'2020-01-04',value:100}]);"
            + "console.log(JSON.stringify(m.indiceBonos));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        esperado = (1.10 ** (1 / 365.25)) ** 2
        self.assertAlmostEqual(datos[1], 1.10 ** (1 / 365.25), places=10)
        self.assertAlmostEqual(datos[2], esperado, places=10)
        self.assertGreater(datos[3], datos[2])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test monthly signal execution")
    def test_varias_senales_entre_cierres_se_resuelven_con_la_ultima_senal_operable(self):
        source = leer_fuente_actualizar()
        inicio = source.index("const SPX_FRICCION=")
        fin = source.index("\nfunction spxFmtPct", inicio)
        funciones = source[inicio:fin]
        precios = [
            {"date": "2020-01-31", "value": 100},
            {"date": "2020-02-28", "value": 110},
            {"date": "2020-03-31", "value": 120},
        ]
        eventos = [
            {"date": "2020-01-10", "tipo": "Venta"},
            {"date": "2020-01-20", "tipo": "Compra"},
        ]
        mercado = {"precios": precios, "indiceBonos": [1, 1, 1], "tenor": "0"}
        script = (
            funciones
            + ";const vinculados=spxVincularEventos("
            + json.dumps(eventos) + "," + json.dumps(precios) + ");"
            + "const r=spxSimularEstrategia(vinculados,"
            + json.dumps(mercado) + ",80,20);"
            + "console.log(JSON.stringify({vinculados,r}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual([x["indice"] for x in datos["vinculados"]], [0, 0])
        self.assertEqual(datos["r"]["operaciones"], 0)
        self.assertEqual(datos["r"]["cambios"], [])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the DTB3 visual projection")
    def test_proyeccion_visual_dtb3_extiende_tasa_constante_desde_ultima_observacion(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxConstruirProyeccionTasa(")
        fin = source.index("\nfunction drawSPX()", inicio)
        funcion = source[inicio:fin]
        script = (
            funcion
            + ";const ancla={date:'2026-12-24'};"
            + "const proyeccion=[{date:'2026-12-24'},{date:'2026-12-31'},{date:'2027-12-24'}];"
            + "const valida=spxConstruirProyeccionTasa(ancla,proyeccion,4.25);"
            + "const invalida=spxConstruirProyeccionTasa(ancla,proyeccion,NaN);"
            + "console.log(JSON.stringify({valida,invalida}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["valida"], [
            {"date": "2026-12-24", "ust_pct": 4.25},
            {"date": "2026-12-31", "ust_pct": 4.25},
            {"date": "2027-12-24", "ust_pct": 4.25},
        ])
        self.assertEqual(datos["invalida"], [])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to parse the embedded investment script")
    def test_script_ganancias_compila_sin_errores_sintacticos(self):
        self.assertIn("<script>", app.HTML_T)
        script = app.HTML_T.split("<script>", 1)[1].split("</script>", 1)[0]
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as archivo:
            archivo.write(script)
            archivo.flush()
            subprocess.run(
                ["node", "--check", archivo.name],
                capture_output=True,
                text=True,
                check=True,
            )


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to validate absolute signal thresholds")
    def test_umbrales_absolutos_admiten_decimales_y_exclusion_dinamica(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxNormalizarUmbrales(")
        fin = source.index("function valoresParametrosSPX", inicio)
        funcion = source[inicio:fin]
        script = (
            funcion
            + ";console.log(JSON.stringify(["
            + "spxNormalizarUmbrales(0.5,-0.5),"
            + "spxNormalizarUmbrales(0,0,'compra'),"
            + "spxNormalizarUmbrales(0,0,'venta'),"
            + "spxNormalizarUmbrales(9,-9)"
            + "]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [
            {"compra": 0.5, "venta": -0.5},
            {"compra": 0, "venta": -0.1},
            {"compra": 0.1, "venta": 0},
            {"compra": 5, "venta": -5},
        ])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test absolute breach crossings")
    def test_senales_por_cruce_no_exigen_60_observaciones(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxPrepararEventos(")
        fin = source.index("function spxFactorBono", inicio)
        funcion = source[inicio:fin]
        script = (
            "const SPX={brecha_band:{series_tbill3m:["
            "{date:'2020-01-31',brecha_pp:1.0,count_total:1},"
            "{date:'2020-02-28',brecha_pp:-0.7,count_total:2},"
            "{date:'2020-03-31',brecha_pp:0.6,count_total:3}]}};"
            + funcion
            + ";const eventos=spxCrearSenalesCruce(spxPrepararEventos('tbill3m'),0.5,-0.5);"
            + "console.log(JSON.stringify(eventos.map(x=>({date:x.date,tipo:x.tipo}))));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [
            {"date": "2020-02-28", "tipo": "Venta"},
            {"date": "2020-03-31", "tipo": "Compra"},
        ])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test stable optimizer tie-breaking")
    def test_desempate_prioriza_menos_ciclos_y_luego_centro(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxDesempatarCombinaciones(")
        fin = source.index("function spxBuscarMejorCombinacion", inicio)
        funcion = source[inicio:fin]
        candidatos = [
            {"compra": 20, "venta": 10, "diferencial": 10, "operaciones": 2},
            {"compra": 40, "venta": 30, "diferencial": 10, "operaciones": 1},
            {"compra": 60, "venta": 50, "diferencial": 10, "operaciones": 1},
            {"compra": 80, "venta": 70, "diferencial": 10, "operaciones": 1},
        ]
        script = funcion + ";console.log(JSON.stringify(spxDesempatarCombinaciones(" + json.dumps(candidatos) + ")));"
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout)["compra"], 60)
        self.assertEqual(json.loads(resultado.stdout)["venta"], 50)


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test out-of-sample position continuity")
    def test_fuera_de_muestra_conserva_la_posicion_al_corte(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxSimularEstrategia(")
        fin = source.index("function spxFmtPct", inicio)
        funcion = source[inicio:fin]
        script = (
            "const SPX_FRICCION=0;"
            + funcion
            + ";const entrenamiento=spxSimularEstrategia([{tipo:'Venta',indice:1,date:'2020-01-01'}],"
            + "{precios:[{date:'2020-01-01',value:100},{date:'2020-01-02',value:110}],"
            + "indiceBonos:[1,1.01],inicioTasa:null},80,20);"
            + "const prueba=spxSimularEstrategia([],"
            + "{precios:[{date:'2020-01-02',value:110},{date:'2020-01-03',value:121}],"
            + "indiceBonos:[1,1.02],inicioTasa:null},80,20,entrenamiento.estadoFinal);"
            + "console.log(JSON.stringify({estado:entrenamiento.estadoFinal,diferencial:prueba.diferencial}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["estado"], "BONO")
        self.assertAlmostEqual(datos["diferencial"], 0.0, places=9)


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test pre-SPY net dividends")
    def test_reinvierte_dividendos_netos_65_por_ciento_una_vez_por_mes(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxPrecioBacktest(){")
        fin = source.index("function spxBuscarFecha", inicio)
        funcion = source[inicio:fin]
        serie = [
            {"date": "1992-09-30", "price": 95, "dividend_yield_pct": 6},
            {"date": "1992-10-02", "price": 100, "dividend_yield_pct": 6},
            {"date": "1992-10-09", "price": 101, "dividend_yield_pct": 6},
            {"date": "1992-10-30", "price": 110, "dividend_yield_pct": 6},
            {"date": "1992-11-06", "price": 111, "dividend_yield_pct": 6},
            {"date": "1992-11-30", "price": 121, "dividend_yield_pct": 6},
            {"date": "1992-12-31", "price": 133.1, "dividend_yield_pct": 6},
            {"date": "1993-01-29", "price": 146.41, "dividend_yield_pct": 6},
        ]
        script = (
            "const SPX={price_series:" + json.dumps(serie) + "};"
            "const PX={a:{SPY:null},f:[]};"
            + funcion
            + ";console.log(JSON.stringify(spxPrecioBacktest()));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        factor = 1 + 0.06 * 0.65 / 12
        self.assertEqual([x["date"] for x in datos], [
            "1992-09-30", "1992-10-30", "1992-11-30", "1992-12-31", "1993-01-29"
        ])
        self.assertAlmostEqual(datos[1]["value"], 110 * factor, places=9)
        self.assertAlmostEqual(datos[2]["value"], 121 * factor ** 2, places=9)
        self.assertAlmostEqual(datos[3]["value"], 133.1 * factor ** 3, places=9)
        self.assertAlmostEqual(datos[4]["value"], 146.41 * factor ** 3, places=9)


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the monthly SPY splice")
    def test_spy_se_empalma_con_cierres_mensuales_y_sin_salto(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxPrecioBacktest(){")
        fin = source.index("function spxBuscarFecha", inicio)
        funcion = source[inicio:fin]
        serie = [
            {"date": "1992-11-30", "price": 100, "dividend_yield_pct": 6},
            {"date": "1992-12-31", "price": 110, "dividend_yield_pct": 6},
            {"date": "1993-01-29", "price": 120, "dividend_yield_pct": 6},
            {"date": "1993-02-26", "price": 121, "dividend_yield_pct": 6},
            {"date": "1993-03-31", "price": 122, "dividend_yield_pct": 6},
        ]
        fechas = ["1993-01-22", "1993-01-29", "1993-02-05", "1993-02-26", "1993-03-31"]
        valores = [50, 51, 51.5, 52, 53]
        script = (
            "const SPX={price_series:" + json.dumps(serie) + "};"
            "const PX={f:" + json.dumps(fechas) + ",a:{SPY:{s:0,v:" + json.dumps(valores) + "}}};"
            + funcion
            + ";console.log(JSON.stringify(spxPrecioBacktest()));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        factor = 1 + 0.06 * 0.65 / 12
        self.assertEqual([x["date"] for x in datos], [
            "1992-11-30", "1992-12-31", "1993-01-29", "1993-02-26", "1993-03-31"
        ])
        self.assertAlmostEqual(datos[2]["value"], 120 * factor, places=9)
        self.assertAlmostEqual(datos[3]["value"], 120 * factor * 52 / 51, places=9)
        self.assertAlmostEqual(datos[4]["value"], 120 * factor * 53 / 51, places=9)


    def test_dividendos_shiller_cubren_todos_los_meses_pre_spy(self):
        datos = pd.read_csv(app.SP500_DIVIDENDOS_CSV)
        self.assertEqual(len(datos), 168)
        self.assertEqual(datos["fecha"].iloc[0], "1979-01-01")
        self.assertEqual(datos["fecha"].iloc[-1], "1992-12-01")
        self.assertTrue((pd.to_numeric(datos["dividendo_anualizado"], errors="coerce") > 0).all())
        source = leer_fuente_actualizar()
        self.assertIn("dividend_yield_pct", source)
        self.assertIn("0.65/12", source)


    def test_optimizador_queda_dormido_y_no_modifica_senales_manuales(self):
        source = leer_fuente_actualizar()
        self.assertIn("function optimizarParametrosSPX", source)
        self.assertIn("function spxOptimizarConjunto(", source)
        self.assertNotIn('id="spxOptimo"', source)
        self.assertNotIn('id="spxEfficiency"', source)
        self.assertNotIn("function renderSPXEfficiency()", source)
        self.assertNotIn("$('spxOptimo').addEventListener", source)
        self.assertNotIn("optimo:spxOptimoVigente()?{...SPX_OPTIMO_APLICADO}:null", source)
        self.assertIn("version:10,period:SPX_RANGE.period", source)
        self.assertIn("SPX_OPTIMO_APLICADO=null", source)
        self.assertIn("function spxUmbralVariacion(p){return -3.4;}", source)
        self.assertIn("function spxCrearSenalesCruce(serie,compra,venta)", source)
        self.assertIn('id="spxBuyThreshold"', source)
        self.assertIn('id="spxSellThreshold"', source)
        self.assertIn("percentile-median", source)
        self.assertIn("signal-buy-price", source)
        self.assertIn("SPX_FRICCION", source)
        self.assertNotIn("Δ patrimonio vs. SPY", source)
        self.assertNotIn("Caída máxima · estrategia / SPY", source)

    def test_ganancias_suspende_interfaz_de_optimizador_y_conserva_senales_manual(self):
        source = leer_fuente_actualizar()
        self.assertNotIn('id="spxOptimo"', source)
        self.assertNotIn('id="spxEfficiency"', source)
        self.assertNotIn("function renderSPXEfficiency()", source)
        self.assertNotIn("$('spxOptimo').addEventListener", source)
        self.assertIn("function optimizarParametrosSPX", source)
        self.assertIn("function spxCrearSenalesCruce", source)
        self.assertIn("function spxUmbralVariacion(p){return -3.4;}", source)
        self.assertIn('id="spxBuyThreshold"', source)
        self.assertIn('id="spxSellThreshold"', source)
        self.assertIn("percentile-median", source)
        self.assertIn("signal-buy-price", source)
        self.assertIn("SPX_FRICCION", source)
        self.assertNotIn("Δ patrimonio vs. SPY", source)
        self.assertNotIn("Caída máxima · estrategia / SPY", source)

    def test_ganancias_encabezado_usa_retorno_total_del_backtest(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxRetornosAnualizados")
        fin = source.index("\nfunction renderSPXCoverage", inicio)
        funcion = source[inicio:fin]
        self.assertIn("spxPrecioBacktest().filter(dentro)", funcion)
        self.assertIn("spxCagr(precios[0].value,precios[ip].value", funcion)
        self.assertNotIn("SPX.price_series", funcion)
        self.assertIn("S&P 500 total", source)



class GananciaPasadaShillerTests(unittest.TestCase):

    def test_shiller_usa_rezago_de_tres_meses_y_cierre_del_mes_efectivo(self):
        historico = pd.DataFrame([
            {"fecha": "1979-01-01", "eps": 12.5},
            {"fecha": "1979-02-01", "eps": 12.8},
        ])
        precios = pd.DataFrame([
            {"fecha": "1979-04-01", "fecha_cierre": "1979-04-30", "precio": 101.0},
            {"fecha": "1979-05-01", "fecha_cierre": "1979-05-31", "precio": 102.0},
        ])
        serie = app.construir_serie_pasada_shiller_sp500(historico, precios)
        self.assertEqual([x["date"] for x in serie], ["1979-04-30", "1979-05-31"])
        self.assertEqual(serie[0]["report_date"], "1979-01-01")
        self.assertEqual(serie[0]["source"], "Shiller")
        self.assertAlmostEqual(serie[0]["eps"], 12.5)
        self.assertAlmostEqual(serie[0]["pe"], 101.0 / 12.5)
        self.assertIn("tres meses", serie[0]["quality"])

    def test_tbill_no_duplica_la_columna_ya_emparejada_en_shiller(self):
        serie = [{
            "date": "2020-04-30", "source": "Shiller", "price": 100.0, "eps": 4.0,
            "tbill3m_pct": 1.5, "ust1y_pct": 1.0, "ust5y_pct": 1.2, "ust10y_pct": 1.4,
            "brecha_ust1y_pp": 3.0, "brecha_ust5y_pp": 2.8, "brecha_ust10y_pp": 2.6,
            "quality": "rezago de tres meses",
        }]
        tasas = pd.DataFrame([{"fecha": "2020-04-30", "tbill3m_pct": 1.5}])
        salida = app.construir_banda_brecha_sp500(serie, tasas)
        self.assertEqual(len(salida["series_tbill3m"]), 1)
        self.assertAlmostEqual(salida["series_tbill3m"][0]["brecha_pp"], 2.5)


    def test_tbill_reemplaza_columna_embebida_por_la_serie_oficial(self):
        serie = [{
            "date": "2020-04-30", "source": "Shiller", "price": 100.0, "eps": 4.0,
            "tbill3m_pct": 99.0, "ust1y_pct": 1.0, "ust5y_pct": 1.2, "ust10y_pct": 1.4,
            "brecha_ust1y_pp": 3.0, "brecha_ust5y_pp": 2.8, "brecha_ust10y_pp": 2.6,
            "quality": "rezago de tres meses",
        }]
        tasas = pd.DataFrame([{"fecha": "2020-04-30", "tbill3m_pct": 1.5}])
        salida = app.construir_banda_brecha_sp500(serie, tasas)
        self.assertEqual(len(salida["series_tbill3m"]), 1)
        self.assertAlmostEqual(salida["series_tbill3m"][0]["brecha_pp"], 2.5)




class SectoresGICSTests(unittest.TestCase):

    def test_normaliza_los_11_sectores_gics_y_unifica_sus_aliases(self):
        casos = [
            ("Energy", "Energía"),
            ("Materials", "Materiales"),
            ("Industrials", "Industrial"),
            ("Consumer Discretionary", "Discrecional"),
            ("Consumer Staples", "Básico"),
            ("Health Care", "Salud"),
            ("Financials", "Finanzas"),
            ("Information Technology", "Tecnología"),
            ("Communication Services", "Comunicación"),
            ("Utilities", "Utilidades"),
            ("Real Estate", "Inmobiliario"),
            ("Consumo discrecional", "Discrecional"),
            ("Discrecional", "Discrecional"),
            ("Consumo básico", "Básico"),
            ("Básico", "Básico"),
            ("Servicios públicos", "Utilidades"),
        ]
        for entrada, esperado in casos:
            with self.subTest(entrada=entrada):
                self.assertEqual(app.normalizar_sector_gics(entrada), esperado)
        self.assertEqual(len({app.normalizar_sector_gics(nombre) for nombre, _ in casos[:11]}), 11)

    def test_yahoo_sector_preserva_el_sufijo_japones_t_para_los_seis_tickers(self):
        tickers = ("8058.T", "8001.T", "8031.T", "8002.T", "8053.T", "8766.T")
        sectores = {ticker: ("Financials" if ticker == "8766.T" else "Industrials") for ticker in tickers}
        consultados = []

        class FakeTicker:
            def __init__(self, simbolo):
                consultados.append(simbolo)
                self.info = {"sector": sectores[simbolo]}

        fake_yfinance = types.SimpleNamespace(Ticker=FakeTicker)
        vacio = {"w": pd.Series(dtype=float), "sectores": {}}
        brk = {"w": pd.Series({ticker: 1.0 for ticker in tickers})}

        with patch.dict(sys.modules, {"yfinance": fake_yfinance}):
            resultado = app.resolver_sectores(vacio, vacio, brk, {})

        self.assertEqual(set(consultados), set(tickers))
        self.assertEqual({ticker: resultado[ticker] for ticker in tickers}, {
            **{ticker: "Industrial" for ticker in tickers if ticker != "8766.T"},
            "8766.T": "Finanzas",
        })


class IndustriasYahooTests(unittest.TestCase):
    def test_industrias_de_tecnologia_se_muestran_en_castellano(self):
        casos = [
            ("Software - Infrastructure", "Programas de infraestructura"),
            ("Software - Application", "Programas de aplicación"),
            ("Consumer Electronics", "Electrónica de consumo"),
            ("Semiconductor Equipment & Materials", "Equipamiento y materiales para semiconductores"),
            ("Computer Hardware", "Equipos y componentes de computación"),
            ("Information Technology Services", "Servicios de tecnología de la información"),
        ]
        for entrada, esperado in casos:
            with self.subTest(entrada=entrada):
                self.assertEqual(app.normalizar_industria_yahoo(entrada), esperado)

    def test_el_cache_antiguo_se_normaliza_sin_consultas_externas(self):
        existentes = {
            "AAPL": "Electrónica de consumo",
            "MSFT": "Software e infraestructura",
            "ADBE": "Software de aplicaciones",
            "AMZN": "Software - Application",
        }
        resultado = app.resolver_industrias(list(existentes), existentes)
        self.assertEqual(resultado["AAPL"], "Electrónica de consumo")
        self.assertEqual(resultado["MSFT"], "Programas de infraestructura")
        self.assertEqual(resultado["ADBE"], "Programas de aplicación")
        self.assertEqual(resultado["AMZN"], "Programas de aplicación")


class CierreMercadoTests(unittest.TestCase):
    def test_ult_cierre_no_usa_una_rueda_de_eeuu_antes_del_cierre(self):
        original = app.AHORA
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        try:
            app.AHORA = app.datetime(2026, 12, 4, 0, 30, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2026-12-03")

            app.AHORA = app.datetime(2026, 12, 2, 10, 11, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2026-12-01")

            app.AHORA = app.datetime(2026, 12, 2, 18, 0, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2026-12-01")

            app.AHORA = app.datetime(2026, 12, 2, 18, 30, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2026-12-02")

            app.AHORA = app.datetime(2026, 12, 5, 10, 0, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2026-12-04")

            app.AHORA = app.datetime(2026, 12, 7, 10, 0, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2026-12-04")

            # El último cierre sigue el calendario local de NY y respeta feriados/cierres anticipados.
            app.AHORA = app.datetime(2026, 4, 3, 18, 30, tzinfo=zona)  # Good Friday
            self.assertEqual(app.ult_cierre(), "2026-04-02")

            app.AHORA = app.datetime(2026, 11, 27, 18, 30, tzinfo=zona)  # cierre 13:00 ET
            self.assertEqual(app.ult_cierre(), "2026-11-27")

            app.AHORA = app.datetime(2026, 11, 27, 15, 0, tzinfo=zona)  # aún antes del cierre anticipado
            self.assertEqual(app.ult_cierre(), "2026-11-25")

            app.AHORA = app.datetime(2027, 12, 31, 18, 30, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2027-12-31")

            app.AHORA = app.datetime(2028, 1, 3, 18, 30, tzinfo=zona)
            self.assertEqual(app.ult_cierre(), "2028-01-03")
        finally:
            app.AHORA = original


class PreciosTests(unittest.TestCase):
    def test_precio_mensual_sp500_se_extiende_hasta_1979_desde_cierres_diarios(self):
        with tempfile.TemporaryDirectory() as directorio:
            price_path = os.path.join(directorio, "sp500_price_monthly.csv")
            daily_price_path = os.path.join(directorio, "sp500_price_daily.csv")
            pe_path = os.path.join(directorio, "sp500_forward_pe_lseg.csv")
            pd.DataFrame({
                "fecha": ["1990-01-01"],
                "forward_pe": [11.3],
                "fuente": ["fixture"],
            }).to_csv(pe_path, index=False)
            fecha_fin = (pd.Period(app.AHORA.date(), freq="M") - 1).end_time.normalize()
            fechas = pd.date_range("1979-01-02", fecha_fin, freq="B")
            historico = pd.DataFrame({"Close": np.arange(100.0, 100.0 + len(fechas))}, index=fechas)
            llamadas = {}

            class FakeTicker:
                def history(self, **kwargs):
                    llamadas.update(kwargs)
                    return historico

            class FakeYahoo:
                def Ticker(self, ticker):
                    llamadas["ticker"] = ticker
                    return FakeTicker()

            class FakeResponse:
                status_code = 404
                content = b""

            class FakeSession:
                def __init__(self):
                    self.headers = {}
                def get(self, url, timeout):
                    return FakeResponse()

            with patch.object(app, "SP500_PRICE_CSV", price_path), patch.object(app, "SP500_PRICE_DAILY_CSV", daily_price_path), patch.object(app, "SP500_FORWARD_PE_CSV", pe_path), patch.object(app, "_yf", return_value=FakeYahoo()), patch.object(app.requests, "Session", FakeSession):
                error = app.actualizar_series_valoracion_sp500()

            guardado = pd.read_csv(price_path)
            diario_guardado = pd.read_csv(daily_price_path)
            esperado = historico.groupby(historico.index.to_period("M")).tail(1)
            esperado = esperado.loc[esperado.index.to_period("M") <= pd.Period(app.AHORA.date(), freq="M") - 1]
            esperado = esperado.loc[esperado.index >= pd.Timestamp("1979-01-01")]
            self.assertIsNone(error)
            self.assertEqual(llamadas["ticker"], "^GSPC")
            self.assertEqual(llamadas["period"], "max")
            self.assertEqual(llamadas["interval"], "1d")
            self.assertFalse(llamadas["auto_adjust"])
            self.assertFalse(llamadas["actions"])
            self.assertEqual(guardado.iloc[0]["fecha"], "1979-01-01")
            self.assertEqual(guardado.iloc[0]["fecha_cierre"], "1979-01-31")
            self.assertEqual(guardado.iloc[-1]["fecha"], (pd.Period(app.AHORA.date(), freq="M") - 1).to_timestamp().strftime("%Y-%m-%d"))
            self.assertEqual(guardado.iloc[-1]["fecha_cierre"], esperado.index[-1].strftime("%Y-%m-%d"))
            self.assertEqual(len(guardado), len(esperado))
            self.assertAlmostEqual(guardado.iloc[0]["precio"], float(esperado.iloc[0]["Close"]))
            self.assertAlmostEqual(guardado.iloc[-1]["precio"], float(esperado.iloc[-1]["Close"]))
            self.assertTrue((guardado["precio"] > 0).all())
            self.assertEqual(len(diario_guardado), len(historico))
            self.assertEqual(diario_guardado.iloc[0]["fecha"], fechas[0].strftime("%Y-%m-%d"))
            self.assertEqual(diario_guardado.iloc[-1]["fecha"], fechas[-1].strftime("%Y-%m-%d"))
            self.assertAlmostEqual(diario_guardado.iloc[0]["precio"], float(historico.iloc[0]["Close"]))
            self.assertAlmostEqual(diario_guardado.iloc[-1]["precio"], float(historico.iloc[-1]["Close"]))

    def test_volumen_brk_suma_el_valor_negociado_de_las_clases_a_y_b(self):
        fechas = pd.date_range("2026-01-01", periods=60)
        activos = {
            "SPY": (500, 1_000_000),
            "QQQ": (500, 1_000_000),
            "BRK-A": (750_000, 10),
            "BRK-B": (500, 15_000),
        }
        df = pd.concat(
            {
                ticker: pd.DataFrame(
                    {
                        "Adj Close": np.full(60, precio),
                        "Close": np.full(60, precio),
                        "Volume": np.full(60, volumen),
                    },
                    index=fechas,
                )
                for ticker, (precio, volumen) in activos.items()
            },
            axis=1,
        )

        class FakeYFinance:
            def download(self, *args, **kwargs):
                return df

        with patch.object(app, "_yf", return_value=FakeYFinance()):
            precios = app.bajar_precios(app.BASE, app.NOMBRES_ETF, [])

        self.assertEqual(precios["m"]["BRK-A"]["v"], 15)
        self.assertNotEqual(precios["m"]["BRK-A"]["v"], 10 + 15_000)
        self.assertNotIn("BRK-B", precios["a"])

    def test_bajar_precios_conserva_cierre_y_dividendos_por_rueda(self):
        fechas = pd.date_range("2026-01-01", periods=60)
        activos = {}
        for ticker, precio in (("SPY", 100), ("QQQ", 200), ("BRK-A", 300), ("RSP", 400)):
            dividendos = np.zeros(60)
            ganancias = np.zeros(60)
            if ticker == "SPY":
                dividendos[40] = 1.25
            if ticker == "QQQ":
                ganancias[30] = 0.50
            cierre = np.full(60, precio, dtype=float)
            if ticker == "RSP":
                cierre[:20] = np.nan  # RSP comienza después que las series base.
            activos[ticker] = pd.DataFrame(
                {
                    "Adj Close": cierre,
                    "Close": cierre,
                    "Dividends": dividendos,
                    "Capital Gains": ganancias,
                    "Volume": np.full(60, 1000),
                },
                index=fechas,
            )
        df = pd.concat(activos, axis=1)

        class FakeYFinance:
            def download(self, *args, **kwargs):
                self.kwargs = kwargs
                return df

        fake = FakeYFinance()
        with patch.object(app, "_yf", return_value=fake):
            precios = app.bajar_precios(["SPY", "QQQ", "BRK-A", "RSP"], app.NOMBRES_ETF, [])

        self.assertTrue(fake.kwargs["actions"])
        self.assertEqual(len(precios["a"]["SPY"]["c"]), 60)
        self.assertEqual(len(precios["a"]["SPY"]["d"]), 60)
        self.assertAlmostEqual(precios["a"]["SPY"]["c"][40], 100)
        self.assertAlmostEqual(precios["a"]["SPY"]["d"][40], 1.25)
        self.assertAlmostEqual(precios["a"]["SPY"]["v"][40] / precios["a"]["SPY"]["v"][39], 1.008125)
        self.assertAlmostEqual(precios["a"]["QQQ"]["v"][30] / precios["a"]["QQQ"]["v"][29], 1.001625)
        self.assertAlmostEqual(precios["a"]["BRK-A"]["v"][40] / precios["a"]["BRK-A"]["v"][39], 1.0)
        self.assertEqual(precios["a"]["RSP"]["s"], 20)
        self.assertEqual(len(precios["a"]["RSP"]["c"]), 40)
        self.assertEqual(precios["m"]["RSP"]["n"], "Invesco S&P 500 Equal Weight ETF")
        self.assertAlmostEqual(precios["retencion_dividendos"], 0.35)


    def test_bajar_precios_excluye_barra_diaria_abierta_de_fecha_y_volumen(self):
        fechas = pd.bdate_range("2026-01-01", periods=60)
        activos = {}
        for ticker, precio in (("SPY", 100), ("QQQ", 200)):
            volumen = np.full(60, 1_000_000, dtype=float)
            volumen[-1] = 100_000_000  # Barra parcial: no debe contaminar volumen ni fecha final.
            activos[ticker] = pd.DataFrame({
                "Close": np.full(60, precio, dtype=float),
                "Dividends": np.zeros(60),
                "Capital Gains": np.zeros(60),
                "Volume": volumen,
            }, index=fechas)
        df = pd.concat(activos, axis=1)
        fecha_limite = fechas[-2].strftime("%Y-%m-%d")

        class FakeYFinance:
            def download(self, *args, **kwargs):
                return df

        with patch.object(app, "_yf", return_value=FakeYFinance()), patch.object(
            app, "ult_cierre", return_value=fecha_limite
        ):
            precios = app.bajar_precios(["SPY", "QQQ"], app.NOMBRES_ETF, [])

        self.assertEqual(precios["f"][-1], fecha_limite)
        self.assertEqual(len(precios["f"]), 59)
        self.assertEqual(len(precios["a"]["SPY"]["c"]), 59)
        self.assertAlmostEqual(precios["m"]["SPY"]["v"], 100.0)


    def test_indice_total_reinvierte_solo_el_65_por_ciento_de_distribuciones(self):
        cierre = pd.Series([100.0, 99.0], index=pd.RangeIndex(2))
        dividendos = pd.Series([0.0, 2.0], index=cierre.index)
        bruto = app.indice_retorno_total_neto(cierre, dividendos, fraccion_neta=1.0)
        neto = app.indice_retorno_total_neto(cierre, dividendos)
        self.assertAlmostEqual(bruto.iloc[-1] / bruto.iloc[0], 1.01)
        self.assertAlmostEqual(neto.iloc[-1] / neto.iloc[0], 1.003)
        sin_dividendos = app.indice_retorno_total_neto(
            pd.Series([300.0, 303.0]), pd.Series([0.0, 0.0])
        )
        self.assertAlmostEqual(sin_dividendos.iloc[-1] / sin_dividendos.iloc[0], 1.01)


    def test_cache_recorta_rueda_abierta_y_migra_fechas_de_yahoo_y_brk(self):
        payload = {
            "PX": {
                "f": ["2026-12-24", "2026-12-28", "2026-12-29"],
                "a": {
                    "SPY": {"s": 0, "v": [99.0, 100.0, 101.0], "c": [699.0, 700.0, 701.0], "d": [0.0, 0.0, 0.0], "cg": [0.0, 0.0, 0.0]},
                    "QQQ": {"s": 1, "v": [200.0, 201.0], "c": [500.0, 501.0], "d": [0.0, 0.0], "cg": [0.0, 0.0]},
                },
                "m": {},
            },
            "meta": {"fuentes": {"brk_acciones_publicadas": "2026-10-28"}},
            "fechas": (
                "<tr><td>BRK · acciones</td><td>cantidades al 30/09/26 "
                "(13F presentado el 16/11/26), valuadas al cierre del 28/12/26</td>"
                "<td>Tenencias del último 13F</td></tr>"
                "<tr><td>Precios de la comparativa</td><td>Yahoo Finance · ajustados</td>"
                "<td>Descarga diaria completa</td></tr>"
            ),
        }
        with patch.object(app, "ult_cierre", return_value="2026-12-28"):
            fecha = app.actualizar_fechas_fuentes_desde_cache(payload)

        self.assertEqual(fecha, "2026-12-28")
        self.assertEqual(payload["PX"]["f"], ["2026-12-24", "2026-12-28"])
        self.assertEqual(payload["PX"]["a"]["SPY"]["v"], [99.0, 100.0])
        self.assertEqual(payload["PX"]["a"]["SPY"]["c"], [699.0, 700.0])
        self.assertEqual(payload["PX"]["a"]["QQQ"]["v"], [200.0])
        self.assertEqual(payload["meta"]["fuentes"]["yahoo_ultimo_cierre"], "2026-12-28")
        fuentes = app.datos_fuentes_ayuda(payload["fechas"])
        self.assertTrue(fuentes["Yahoo Finance"]["fecha"].startswith("28/12/2026"))
        self.assertTrue(fuentes["BRK · acciones A/B"]["fecha"].startswith("28/10/2026"))
        self.assertIn("data-date=\"2026-12-28\"", app.metodologia_fechas(payload["fechas"]))
        self.assertEqual(sum(1 for x in fuentes if x == "Yahoo Finance"), 1)


    def test_migra_cache_bruto_a_neto_y_es_idempotente(self):
        px = {"a": {"SPY": {"v": [100.0, 101.0], "c": [100.0, 99.0], "d": [0.0, 2.0]}}}
        self.assertTrue(app.migrar_px_a_retorno_neto(px))
        self.assertAlmostEqual(px["a"]["SPY"]["v"][1] / px["a"]["SPY"]["v"][0], 1.003)
        self.assertAlmostEqual(px["retencion_dividendos"], 0.35)
        copia = list(px["a"]["SPY"]["v"])
        self.assertFalse(app.migrar_px_a_retorno_neto(px))
        self.assertEqual(px["a"]["SPY"]["v"], copia)


    def test_dividendos_netos_reducen_spy_qqq_y_no_alteran_brk_en_historicos(self):
        px = app.leer_cache()["PX"]
        for ticker in ("SPY", "QQQ", "BRK-A"):
            activo = px["a"][ticker]
            cierre = pd.Series(activo["c"])
            dividendos = pd.Series(activo["d"])
            ganancias = pd.Series(activo.get("cg", [0.0] * len(cierre)))
            bruto = app.indice_retorno_total_neto(cierre, dividendos, ganancias, fraccion_neta=1.0)
            neto = app.indice_retorno_total_neto(cierre, dividendos, ganancias)
            bruto_total = bruto.iloc[-1] / bruto.iloc[0]
            neto_total = neto.iloc[-1] / neto.iloc[0]
            if ticker == "BRK-A":
                self.assertAlmostEqual(neto_total, bruto_total, places=8)
            else:
                self.assertLess(neto_total, bruto_total)


class ProcesamientoSpyTests(unittest.TestCase):
    def workbook(self, rows):
        return pd.DataFrame(
            [
                ["As of 18-Nov-2026", "", ""],
                ["Ticker", "Name", "Weight"],
                *rows,
            ]
        )

    def parse(self, rows):
        with patch.object(app.pd, "read_excel", return_value=self.workbook(rows)):
            return app.proc_spy(b"fixture")

    def test_conserva_posiciones_especiales_y_efectivo(self):
        out = self.parse(
            [
                ["AAPL", "Apple Inc.", 98.8],
                ["12345", "Acquisition right", 0.2],
                ["", "Unidentified instrument", 0.3],
                ["USD", "US Dollar", 0.7],
            ]
        )

        self.assertAlmostEqual(out["w"]["AAPL"], 98.8)
        self.assertAlmostEqual(out["ef"], 0.7)
        self.assertAlmostEqual(out["raro"], 0.5)
        self.assertAlmostEqual(sum(out["w"]) + out["ef"], 100)
        self.assertEqual(out["diagnostico"]["posiciones"], 98.8)
        self.assertEqual(out["diagnostico"]["efectivo"], 0.7)
        self.assertEqual(out["diagnostico"]["especiales"], 0.5)
        self.assertEqual(len([k for k in out["w"].index if k.startswith("__SPY_ESPECIAL_")]), 2)

    def test_rechaza_sobrepeso_spy_mayor_a_la_tolerancia_sin_reescalar(self):
        out = self.parse([["AAPL", "Apple Inc.", 101.01]])
        with self.assertRaisesRegex(RuntimeError, r"101.0100%.*tolerancia absoluta de 1.0%"):
            app.validar_cierre_spy(out, "State Street")

    def test_conserva_pesos_spy_y_expone_ajuste_neto_si_el_exceso_es_menor_a_uno_por_ciento(self):
        out = self.parse([
            ["AAPL", "Apple Inc.", 100.0128],
            ["USD", "US Dollar", 0.2558],
        ])
        clave = "__SPY_AJUSTE_NETO_NO_DESGLOSADO"
        self.assertAlmostEqual(out["bruto"], 100.2686, places=4)
        self.assertAlmostEqual(out["w"]["AAPL"], 100.0128, places=4)
        self.assertAlmostEqual(out["ef"], 0.2558, places=4)
        self.assertAlmostEqual(out["w"][clave], -0.2686, places=4)
        self.assertAlmostEqual(sum(out["w"]) + out["ef"], 100.0, places=6)
        self.assertAlmostEqual(out["diagnostico"]["ajuste_neto"], -0.2686, places=4)
        self.assertAlmostEqual(app.validar_cierre_spy(out, "State Street"), 100.2686, places=4)

    def test_acepta_brecha_spy_inferior_a_tolerancia_y_la_deja_sin_asignar(self):
        out = self.parse([["AAPL", "Apple Inc.", 99.8]])
        self.assertAlmostEqual(app.validar_cierre_spy(out, "State Street"), 99.8)
        self.assertAlmostEqual(100 - out["bruto"], 0.2)

    def test_conserva_contra_posicion_con_ticker_alfanumerico_como_especial(self):
        out = self.parse(
            [
                ["AAPL", "Apple Inc.", 99.999997],
                ["2602335D", "CONTRA HOLOGIC INCORPO", 0.000003],
            ]
        )

        self.assertAlmostEqual(out["raro"], 0.000003)
        self.assertTrue(any("2602335D" in k for k in out["w"].index if k.startswith("__SPY_ESPECIAL_")))

    def test_rechaza_fuente_incompleta_y_pesos_negativos(self):
        with self.assertRaisesRegex(RuntimeError, "fecha"):
            raw = self.workbook([["AAPL", "Apple Inc.", 100]])
            raw.iloc[0, 0] = ""
            with patch.object(app.pd, "read_excel", return_value=raw):
                app.proc_spy(b"fixture")

        with self.assertRaisesRegex(RuntimeError, "negativos"):
            self.parse([["AAPL", "Apple Inc.", 101], ["MSFT", "Microsoft", -1]])

    def test_corta_pies_de_pagina_tras_fila_vacia_pero_no_omite_posiciones_sin_peso(self):
        out = self.parse(
            [
                ["AAPL", "Apple Inc.", 100],
                ["", "", ""],
                ["", "State Street legal disclaimer", ""],
            ]
        )
        self.assertEqual(out["lineas"], 1)

        with self.assertRaisesRegex(RuntimeError, "no están identificadas"):
            self.parse([["AAPL", "Apple Inc.", 99], ["", "Unknown instrument", None]])

    def test_rechaza_duplicado_crudo_y_especial_material(self):
        with self.assertRaisesRegex(RuntimeError, "repetidos"):
            self.parse([["AAPL", "Apple Inc.", 50], ["AAPL", "Apple Inc.", 50]])
        with self.assertRaisesRegex(RuntimeError, "especiales"):
            self.parse([["AAPL", "Apple Inc.", 98], ["12345", "Acquisition right", 2]])

    def test_consolida_clases_conocidas_sin_perder_tickers_extranjeros(self):
        out = self.parse(
            [
                ["GOOG", "Alphabet Class C", 30],
                ["GOOGL", "Alphabet Class A", 30],
                ["BABA.SW", "Alibaba", 8],
                ["7203.T", "Toyota", 8],
                ["FOX", "Fox Corporation Class B", 5],
                ["FOXA", "Fox Corporation Class A", 5],
                ["NWS", "News Corporation Class B", 5],
                ["NWSA", "News Corporation Class A", 5],
                ["BRK.A", "Berkshire Hathaway Class A", 2],
                ["BRK.B", "Berkshire Hathaway Class B", 2],
            ]
        )
        self.assertEqual(out["w"]["GOOG"], 60)
        self.assertEqual(out["w"]["FOX"], 10)
        self.assertEqual(out["w"]["NWS"], 10)
        self.assertEqual(out["w"]["BRK"], 4)
        self.assertIn("BABA.SW", out["w"].index)
        self.assertIn("7203.T", out["w"].index)

    def test_deriva_y_separa_dividendos_pendientes_sin_porcentaje(self):
        raw = pd.DataFrame(
            [
                ["As of 18-Nov-2026", "", "", ""],
                ["Ticker", "Name", "Weight", "Market Value"],
                ["AAPL", "Apple Inc.", 99, 100],
                ["", "USD Pending Dividends", None, 1],
            ]
        )
        with patch.object(app.pd, "read_excel", return_value=raw):
            out = app.proc_spy(b"fixture")

        self.assertAlmostEqual(out["w"]["AAPL"], 99)
        self.assertNotIn("__SPY_DIVIDENDOS_PENDIENTES", out["w"].index)
        self.assertEqual(out["ef"], 1)
        self.assertAlmostEqual(out["bruto"], 100)
        self.assertAlmostEqual(out["peso_sin_tna_derivado"], 1)

    def test_spy_consolida_efectivo_sintetico_y_colateral(self):
        out = self.parse([
            ["AAPL", "Apple Inc.", 99.95],
            ["", "CASH COLLATERAL", 0.01],
            ["", "CURRENCY COLLATERAL", 0.01],
            ["", "SYNTHETIC CASH", 0.01],
            ["USD", "US Dollar", 0.01],
            ["USDPDV", "USD Pending Dividends", 0.01],
        ])

        self.assertAlmostEqual(out["ef"], 0.05)
        self.assertAlmostEqual(out["raro"], 0.0)
        self.assertAlmostEqual(out["bruto"], 100.0)

    def test_spy_netea_futuros_y_contra_futuros_sin_depender_del_mes(self):
        out = self.parse([
            ["AAPL", "Apple Inc.", 99.6],
            ["", "CME E-Mini NASDAQ 100 Index Future", 0.01],
            ["", "CONTRA FUTURE NASDAQ 100 E-MINI MAR27NQH7", -0.01],
            ["USD", "US Dollar", 0.4],
        ])

        self.assertAlmostEqual(out["w"]["__SPY_FUTUROS"], 0.0)
        self.assertAlmostEqual(out["ef"], 0.4)
        self.assertAlmostEqual(out["bruto"], 100.0)

        with self.assertRaisesRegex(RuntimeError, "exposición acumulada"):
            self.parse([
                ["AAPL", "Apple Inc.", 99.6],
                ["", "CME E-Mini NASDAQ 100 Index Future", 0.01],
                ["", "CONTRA FUTURE NASDAQ 100 E-MINI APR27NQM7", -0.02],
                ["USD", "US Dollar", 0.4],
            ])

    def test_no_reescala_pesos_validos_para_ocultar_un_dividendo_pendiente_material(self):
        raw = pd.DataFrame(
            [
                ["As of 18-Nov-2026", "", "", ""],
                ["Ticker", "Name", "Weight", "Market Value"],
                ["AAPL", "Apple Inc.", 100, 100],
                ["", "USD Pending Dividends", None, 2],
            ]
        )
        with patch.object(app.pd, "read_excel", return_value=raw):
            with self.assertRaisesRegex(RuntimeError, "ya cierran en 100"):
                app.proc_spy(b"fixture")


class ProcesamientoQqqTests(unittest.TestCase):
    FECHA = "2026-11-18"

    def procesar(self, rows):
        return app.proc_qqq(
            pd.DataFrame(rows, columns=["Ticker", "Empresa", "Tipo", "Weight"]),
            self.FECHA,
        )

    def test_separa_efectivo_de_futuros_garantias_colaterales_y_sin_ticker(self):
        out = self.procesar(
            [
                ["AAPL", "Apple Inc.", "Equity", 92.5],
                ["", "Index future", "Index Future", 1],
                ["", "Guarantee", "Guarantee", 1],
                ["", "Currency collateral", "Currency Collateral", 1],
                ["", "Synthetic cash", "Synthetic Cash", 1],
                ["", "Foreign currency", "Currency", 1],
                ["USD", "CASH &amp; EQUIVALENTS", "Currency", 1],
                ["USDPDV", "USD Pending Dividends", "Currency", 0.5],
                ["JPY", "Dollar future", "Currency", 0.5],
                ["", "Unidentified", "Other", 0.5],
            ]
        )

        self.assertEqual(out["ef"], 3.5)
        self.assertEqual(out["w"]["__QQQ_FUTUROS"], 1)
        self.assertEqual(out["w"]["__QQQ_GARANTIAS"], 1)
        self.assertNotIn("__QQQ_COLATERALES", out["w"].index)
        self.assertNotIn("__QQQ_EFECTIVO_SINTETICO", out["w"].index)
        self.assertEqual(out["w"]["__QQQ_DIVISA"], 1.5)
        self.assertNotIn("__QQQ_DIVIDENDOS_PENDIENTES", out["w"].index)
        sin_clasificar = [k for k in out["w"].index if k.startswith("__QQQ_SIN_CLASIFICAR_")]
        self.assertEqual(sum(out["w"][k] for k in sin_clasificar), 0.5)
        self.assertAlmostEqual(out["bruto"], 100)

    def test_rechaza_fecha_faltante_pesos_negativos_duplicados_y_suma_discrepante(self):
        good = pd.DataFrame(
            [[f"T{i:02}", f"Company {i}", "Equity", 2] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        with self.assertRaisesRegex(RuntimeError, "fecha"):
            app.proc_qqq(good, None)
        with self.assertRaisesRegex(RuntimeError, "pesos negativos") as error:
            self.procesar([["AAPL", "Apple", "Equity", -1]])
        self.assertIn("ticker='AAPL'", str(error.exception))
        self.assertIn("empresa='Apple'", str(error.exception))
        self.assertIn("tipo='Equity'", str(error.exception))
        self.assertIn("peso=-1.00000000%", str(error.exception))
        with self.assertRaisesRegex(RuntimeError, "repetidos"):
            self.procesar([["AAPL", "Apple", "Equity", 50], ["AAPL", "Apple", "Equity", 50]])
        with self.assertRaisesRegex(RuntimeError, "tolerancia"):
            app._validar_tabla_qqq(good.assign(Weight=1.5), "fixture")
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            app._validar_tabla_qqq(good.iloc[:49], "fixture")
        with self.assertRaisesRegex(RuntimeError, "sin clasificar"):
            self.procesar([["", "Unknown instrument", "Other", 2], ["AAPL", "Apple", "Equity", 98]])
        with self.assertRaisesRegex(RuntimeError, "sin clasificar"):
            self.procesar([["UNKN", "Unverified instrument", "", 2], ["AAPL", "Apple", "Equity", 98]])

    def test_derivados_netea_futuros_y_contra_futuros_por_suma_firmada(self):
        df = pd.DataFrame(
            [
                ["AAPL", "Apple Inc.", "Common Stock", 99.6],
                ["NQH7", "CME E-Mini NASDAQ 100 Index Future", "Currency", 0.01],
                ["", "CONTRA FUTURE NASDAQ 100 E-MINI MAR27NQH7", "Currency", -0.01],
                ["USD", "CASH &amp; EQUIVALENTS", "Currency", 0.4],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        self.assertTrue(app._es_futuro("CME E-Mini NASDAQ 100 Index Future", "Currency"))
        self.assertFalse(app._es_futuro("Dollar future", "Currency"))
        out = app.proc_qqq(df, self.FECHA)

        self.assertAlmostEqual(out["w"]["__QQQ_FUTUROS"], 0.0)
        self.assertNotIn("__QQQ_DIVISA", out["w"].index)
        self.assertAlmostEqual(out["ef"], 0.4)
        self.assertAlmostEqual(out["bruto"], 100.0)

        df.loc[2, "Weight"] = -0.02
        with self.assertRaisesRegex(RuntimeError, "exposición acumulada"):
            app.proc_qqq(df, self.FECHA)

    def test_qqq_concilia_futuros_por_rol_y_peso_aunque_tipo_sea_currency(self):
        api = pd.DataFrame(
            [
                ["AAPL", "Apple Inc.", "Common Stock", 99.6],
                ["NQH7", "CME E-Mini NASDAQ 100 Index Future MAR27NQH7", "Currency", 0.01],
                ["", "CONTRA FUTURE NASDAQ 100 E-MINI MAR27NQH7", "Currency", -0.01],
                ["USD", "CASH &amp; EQUIVALENTS", "Currency", 0.4],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible = pd.DataFrame(
            [
                ["AAPL", "Apple Inc.", "Common Stock", 99.6],
                ["", "CME E-Mini NASDAQ 100 Index Future", "Currency", 0.01],
                ["", "CONTRA FUTURE NASDAQ 100 E-MINI MAR27NQH7", "Currency", -0.01],
                ["USD", "CASH &amp; EQUIVALENTS", "Currency", 0.4],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        conciliada = app.reconciliar_metadatos_qqq_visible(visible, api)
        self.assertEqual(conciliada.loc[1, "Ticker"], "NQH7")
        self.assertEqual(conciliada.loc[1, "Tipo"], "Index Future")
        self.assertEqual(conciliada.loc[2, "Tipo"], "Synthetic Cash")
        np.testing.assert_array_equal(conciliada["Weight"].to_numpy(), visible["Weight"].to_numpy())

        out = app.proc_qqq(conciliada, self.FECHA)
        self.assertAlmostEqual(out["w"]["__QQQ_FUTUROS"], 0.0)
        self.assertAlmostEqual(out["ef"], 0.4)
        self.assertAlmostEqual(out["bruto"], 100.0)

    def test_qqq_rechaza_contra_futuro_sin_futuro_positivo(self):
        with self.assertRaisesRegex(RuntimeError, "sin ningún futuro positivo"):
            self.procesar([
                ["AAPL", "Apple Inc.", "Common Stock", 99.99],
                ["", "CONTRA FUTURE NASDAQ 100 E-MINI APR27NQM7", "Synthetic Cash", -0.01],
            ])

    def test_qqq_consolida_efectivo_sintetico_y_colateral(self):
        out = self.procesar([
            ["AAPL", "Apple Inc.", "Common Stock", 99.95],
            ["", "CASH COLLATERAL", "Collateral", 0.01],
            ["", "CURRENCY COLLATERAL", "Currency Collateral", 0.01],
            ["", "Synthetic Cash", "Synthetic Cash", 0.01],
            ["USD", "CASH &amp; EQUIVALENTS", "Currency", 0.01],
            ["USDPDV", "USD Pending Dividends", "Currency", 0.01],
        ])

        self.assertAlmostEqual(out["ef"], 0.05)
        self.assertAlmostEqual(out["bruto"], 100.0)
        self.assertNotIn("__QQQ_COLATERALES", out["w"].index)
        self.assertNotIn("__QQQ_EFECTIVO_SINTETICO", out["w"].index)

    def test_dividendo_qqq_sin_tna_se_deriva_por_valor_mercado_y_pasa_a_efectivo(self):
        df = pd.DataFrame(
            [
                ["AAPL", "Apple Inc.", "Common Stock", 50.0, 50.0],
                ["MSFT", "Microsoft Corp.", "Common Stock", 50.0, 50.0],
                ["USDPDV", "USD Pending Dividends", "Currency", None, 1.0],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight", "Market Value"],
        )

        out = app.proc_qqq(df, self.FECHA)
        esperado = 100.0 / 101.0

        self.assertAlmostEqual(out["peso_sin_tna_derivado"], esperado)
        self.assertAlmostEqual(out["ef"], esperado)
        self.assertNotIn("__QQQ_DIVIDENDOS_PENDIENTES", out["w"].index)
        self.assertAlmostEqual(out["bruto"], 100.0)

    def test_tabla_visible_concilia_ticker_y_tipo_con_api_del_mismo_corte_sin_cambiar_pesos(self):
        api = pd.DataFrame(
            [
                [f"T{i:02d}", f"Empresa {i} Inc.", "Common Stock", 2.0]
                for i in range(50)
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible = pd.DataFrame(
            [
                ["", f"Empresa {i}", "", 2.0002]
                for i in range(50)
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible.attrs.update(
            fecha_web=self.FECHA,
            tabla_visible_invesco=True,
            suma_pesos_visibles=100.01,
        )

        conciliada = app.reconciliar_metadatos_qqq_visible(visible, api)
        self.assertEqual(conciliada["Ticker"].tolist(), [f"T{i:02d}" for i in range(50)])
        self.assertEqual(set(conciliada["Tipo"]), {"Common Stock"})
        np.testing.assert_array_equal(conciliada["Weight"].to_numpy(), visible["Weight"].to_numpy())
        self.assertTrue(conciliada.attrs["metadatos_api_mismo_corte"])
        self.assertEqual(conciliada.attrs["filas_metadatos_conciliadas"], 50)

        procesada = app.proc_qqq(conciliada, self.FECHA)
        self.assertEqual(procesada["desconocido"], 0)
        self.assertAlmostEqual(procesada["bruto"], 100.01, places=8)

    def test_qqq_identifica_alphabet_por_cusip_aunque_falte_el_ticker(self):
        api = pd.DataFrame(
            [
                ["", "Alphabet Inc. Class A Common Stock", "Common Stock", 4.0, "02079K305"],
                ["", "Alphabet Inc. Class C Capital Stock", "Common Stock", 3.0, "02079K107"],
                ["OTH", "Other Holdings Inc.", "Common Stock", 93.0, ""],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight", "CUSIP"],
        )
        # La tabla visible omite ticker y CUSIP; la API aporta ambos identificadores.
        visible = pd.DataFrame(
            [
                ["", "Alphabet Inc Class A", "", 4.0],
                ["", "Alphabet Inc Class C", "", 3.0],
                ["OTH", "Other Holdings Inc.", "Common Stock", 93.0],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )

        conciliada = app.reconciliar_metadatos_qqq_visible(visible, api)
        self.assertEqual(conciliada["Ticker"].tolist(), ["GOOGL", "GOOG", "OTH"])
        self.assertEqual(conciliada["CUSIP"].tolist(), ["02079K305", "02079K107", ""])

        procesada = app.proc_qqq(conciliada, self.FECHA)
        self.assertAlmostEqual(procesada["w"]["GOOG"], 7.0)
        self.assertNotIn("GOOGL", procesada["w"].index)
        self.assertEqual(procesada["desconocido"], 0.0)

        sin_ticker = app.hold_df([
            {"cusip": "02079K305", "name": "Alphabet Inc. Class A Common Stock",
             "type": "Common Stock", "weight": 4.0}
        ])
        self.assertEqual(sin_ticker.loc[0, "CUSIP"], "02079K305")
        self.assertEqual(sin_ticker.loc[0, "Ticker"], "")

    def test_qqq_reconcilia_clases_alphabet_con_nombre_api_generico_por_cusip(self):
        api = pd.DataFrame(
            [
                ["GOOGL", "Alphabet Inc.", "Common Stock", 2.57, "02079K305"],
                ["GOOG", "Alphabet Inc.", "Common Stock", 2.40, "02079K107"],
                ["OTH", "Other Holdings Inc.", "Common Stock", 95.03, ""],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight", "CUSIP"],
        )
        # All Holdings identifica la clase; la API comparte el nombre del emisor.
        visible = pd.DataFrame(
            [
                ["", "Alphabet Inc Class A", "", 2.57],
                ["", "Alphabet Inc Class C", "", 2.40],
                ["OTH", "Other Holdings Inc.", "Common Stock", 95.03],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )

        conciliada = app.reconciliar_metadatos_qqq_visible(visible, api)

        self.assertEqual(conciliada["Ticker"].tolist(), ["GOOGL", "GOOG", "OTH"])
        self.assertEqual(
            conciliada["CUSIP"].tolist(), ["02079K305", "02079K107", ""]
        )
        np.testing.assert_array_equal(
            conciliada["Weight"].to_numpy(), visible["Weight"].to_numpy()
        )

        procesada = app.proc_qqq(conciliada, self.FECHA)
        self.assertAlmostEqual(procesada["w"]["GOOG"], 4.97)
        self.assertNotIn("GOOGL", procesada["w"].index)
        self.assertEqual(procesada["desconocido"], 0.0)
        self.assertAlmostEqual(procesada["bruto"], 100.0)

    def test_qqq_rechaza_clase_alphabet_si_cusip_y_ticker_api_se_contradicen(self):
        api = pd.DataFrame(
            [["GOOGL", "Alphabet Inc.", "Common Stock", 100.0, "02079K107"]],
            columns=["Ticker", "Empresa", "Tipo", "Weight", "CUSIP"],
        )
        visible = pd.DataFrame(
            [["", "Alphabet Inc Class A", "", 100.0]],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )

        with self.assertRaisesRegex(RuntimeError, "CUSIP API"):
            app.reconciliar_metadatos_qqq_visible(visible, api)

    def test_qqq_rechaza_cusip_y_clase_alphabet_incompatibles(self):
        df = pd.DataFrame(
            [["GOOGL", "Alphabet Inc. Class A Common Stock", "Common Stock", 100.0, "02079K107"]],
            columns=["Ticker", "Empresa", "Tipo", "Weight", "CUSIP"],
        )
        with self.assertRaisesRegex(RuntimeError, "CUSIP"):
            app.proc_qqq(df, self.FECHA)

    def test_qqq_dng_acepta_emisor_generico_si_cusip_y_ticker_confirman_clase(self):
        filas = [
            [f"T{i:02d}", f"Company {i} Inc.", "Common Stock", 2.0, ""]
            for i in range(48)
        ]
        filas.extend([
            ["GOOGL", "Alphabet Inc", "Common Stock", 2.0, "02079K305"],
            ["GOOG", "Alphabet Inc", "Common Stock", 2.0, "02079K107"],
        ])
        df = pd.DataFrame(
            filas,
            columns=["Ticker", "Empresa", "Tipo", "Weight", "CUSIP"],
        )
        df.attrs.update(
            endpoint_qqq="dng_cusip",
            fuente_qqq="Invesco DNG CUSIP respaldo",
            precision_qqq="percentageOfTotalNetAssets",
            errores_endpoint_qqq=("DNG diario intento 1: RuntimeError: HTTP 503",),
        )

        procesada = app.proc_qqq(df, self.FECHA)

        self.assertAlmostEqual(procesada["w"]["GOOG"], 4.0)
        self.assertNotIn("GOOGL", procesada["w"].index)
        self.assertEqual(procesada["desconocido"], 0.0)
        self.assertAlmostEqual(procesada["bruto"], 100.0)
        self.assertEqual(procesada["fuente"], "Invesco DNG CUSIP respaldo")
        self.assertEqual(
            procesada["errores_endpoint"],
            ("DNG diario intento 1: RuntimeError: HTTP 503",),
        )

    def test_tabla_visible_normaliza_clases_y_clasifica_posiciones_especiales(self):
        self.assertEqual(
            app._clave_empresa_qqq("Alphabet Inc. Class A", sufijos_legales=True),
            app._clave_empresa_qqq("Alphabet Inc. Class A Common Stock", sufijos_legales=True),
        )
        self.assertEqual(
            app._clave_empresa_qqq("CASH & EQUIVALENTS"),
            app._clave_empresa_qqq("Cash and Equivalents"),
        )

        api = pd.DataFrame(
            [
                ["GOOGL", "Alphabet Inc. Class A Common Stock", "Common Stock", 4.0],
                ["GOOG", "Alphabet Inc. Class C Capital Stock", "Common Stock", 3.0],
                ["OTH", "Other Holdings Inc.", "Common Stock", 90.5],
                ["", "Cash and Equivalents", "", 2.0],
                ["", "Cash Collateral", "", 0.5],
                ["NQH7", "CME E-Mini NASDAQ 100 Index Future", "Index Future", 1.0],
                ["", "CONTRA FUTURE FUTURE DEC 18 26", "Synthetic Cash", -1.0],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        api["Vencimiento"] = ["", "", "", "", "", "2027-03-19", "2026-12-18"]
        visible = pd.DataFrame(
            [
                ["", "Alphabet Inc Class A", "", 4.0],
                ["", "Alphabet Inc Class C", "", 3.0],
                ["", "Other Holdings", "", 90.5],
                ["", "CASH & EQUIVALENTS", "", 2.0],
                ["", "CASH COLLATERAL", "", 0.5],
                ["", "CME E-Mini NASDAQ 100 Index Future", "", 1.0],
                ["", "CONTRA FUTURE NASDAQ 100 E-MINI APR27NQM7", "", -1.0],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible.attrs.update(
            fecha_web=self.FECHA,
            tabla_visible_invesco=True,
            suma_pesos_visibles=100.0,
        )

        conciliada = app.reconciliar_metadatos_qqq_visible(visible, api)
        self.assertEqual(conciliada.loc[0, "Ticker"], "GOOGL")
        self.assertEqual(conciliada.loc[1, "Ticker"], "GOOG")
        self.assertEqual(conciliada.loc[3, "Tipo"], "Cash")
        self.assertEqual(conciliada.loc[4, "Tipo"], "Cash")
        self.assertEqual(conciliada.loc[6, "Tipo"], "Synthetic Cash")
        self.assertEqual(conciliada.loc[5, "Vencimiento"], "2027-03-19")
        self.assertEqual(conciliada.loc[6, "Vencimiento"], "2026-12-18")
        np.testing.assert_array_equal(
            conciliada["Weight"].to_numpy(), visible["Weight"].to_numpy()
        )

        procesada = app.proc_qqq(conciliada, self.FECHA)
        self.assertAlmostEqual(procesada["desconocido"], 0.0, places=8)
        self.assertAlmostEqual(procesada["bruto"], 100.0, places=8)
        self.assertAlmostEqual(procesada["ef"], 2.5, places=8)
        self.assertNotIn("__QQQ_COLATERALES", procesada["w"].index)
        self.assertAlmostEqual(procesada["w"]["__QQQ_FUTUROS"], 0.0, places=8)
        self.assertAlmostEqual(procesada["w"]["GOOG"], 7.0, places=8)

    def test_tabla_visible_rechaza_tipo_api_incompatible_con_categoria_especial(self):
        visible = pd.DataFrame(
            [["", "CASH COLLATERAL", "", 0.25]],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        api = pd.DataFrame(
            [["", "Cash Collateral", "Common Stock", 0.25]],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        with self.assertRaisesRegex(RuntimeError, "tipo API incompatible"):
            app.reconciliar_metadatos_qqq_visible(visible, api)

    def test_tabla_visible_rechaza_metadatos_api_ambiguos_o_incompatibles(self):
        visible = pd.DataFrame(
            [["", "Empresa 0", "", 50.0], ["", "Empresa 1", "", 50.0]],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        api_ambigua = pd.DataFrame(
            [
                ["T00", "Empresa 0 Inc.", "Common Stock", 50.0],
                ["T01", "Empresa 0 Corporation", "Common Stock", 50.0],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        with self.assertRaisesRegex(RuntimeError, "conciliación estricta"):
            app.reconciliar_metadatos_qqq_visible(visible, api_ambigua)

        api_incompatible = pd.DataFrame(
            [
                ["T00", "Empresa 0", "Common Stock", 50.0],
                ["T01", "Empresa 1", "Index Future", 50.0],
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible.loc[1, "Empresa"] = "Empresa 1"
        visible.loc[1, "Tipo"] = "Common Stock"
        with self.assertRaisesRegex(RuntimeError, "tipo visible"):
            app.reconciliar_metadatos_qqq_visible(visible, api_incompatible)


    def test_qqq_api_agrega_solo_dividendos_pendientes_subcentésima_no_visibles(self):
        api = pd.DataFrame(
            [
                [f"T{i:02d}", f"Empresa {i} Inc.", "Common Stock", 1.99998]
                for i in range(50)
            ] + [
                ["USDPDV", "USD Pending Dividends", "Currency", 0.001]
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        api.attrs["peso_sin_tna_derivado"] = 0.001
        visible = pd.DataFrame(
            [["", f"Empresa {i}", "", 1.99999] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible.attrs.update(
            fecha_web=self.FECHA,
            tabla_visible_invesco=True,
            suma_pesos_visibles=99.9995,
        )

        conciliada = app.reconciliar_metadatos_qqq_visible(visible, api)

        self.assertEqual(len(conciliada), 51)
        self.assertEqual(conciliada["Ticker"].tolist()[-1], "USDPDV")
        self.assertEqual(conciliada["Weight"].iloc[:50].tolist(), [1.99999] * 50)
        self.assertAlmostEqual(float(conciliada["Weight"].sum()), 100.0005, places=8)
        self.assertTrue(conciliada.attrs["pesos_visibles_preservados"])
        self.assertEqual(
            conciliada.attrs["posicion_adicional_api"],
            "dividendos pendientes sub-centésima",
        )
        self.assertAlmostEqual(
            conciliada.attrs["peso_posicion_adicional_api"], 0.001, places=8
        )
        procesada = app.proc_qqq(conciliada, self.FECHA)
        self.assertAlmostEqual(procesada["bruto"], 100.0005, places=8)
        self.assertAlmostEqual(procesada["desconocido"], 0.0, places=8)
        self.assertNotIn("__QQQ_DIVIDENDOS_PENDIENTES", procesada["w"].index)
        self.assertAlmostEqual(procesada["ef"], 0.001, places=8)

    def test_qqq_api_rechaza_adicionales_no_dividendos_o_no_subcentésimas(self):
        visible = pd.DataFrame(
            [["", f"Empresa {i}", "", 1.9999] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        for extra, peso, derivado in (
            (["USDPDV", "USD Pending Dividends", "Currency", 0.0051], 0.0051, 0.0051),
            (["OTHER", "Other Pending Dividends", "Currency", 0.001], 0.001, 0.001),
            (["OTHER", "USD Pending Dividends LLC", "Currency", 0.001], 0.001, 0.001),
            (["CASHX", "Other Cash Position", "Currency", 0.001], 0.001, 0.001),
            (["OTHER", "USD Pending Dividends", "Currency", 0.001], 0.001, 0.001),
            (["USDPDV", "Other Pending Dividends", "Currency", 0.001], 0.001, 0.001),
            (["T050", "Another Equity", "Common Stock", 0.001], 0.001, 0.001),
        ):
            with self.subTest(extra=extra[1]):
                api = pd.DataFrame(
                    [
                        [f"T{i:02d}", f"Empresa {i} Inc.", "Common Stock", (100-peso)/50]
                        for i in range(50)
                    ] + [extra],
                    columns=["Ticker", "Empresa", "Tipo", "Weight"],
                )
                api.attrs["peso_sin_tna_derivado"] = derivado
                with self.assertRaisesRegex(RuntimeError, "posición adicional de API"):
                    app.reconciliar_metadatos_qqq_visible(visible, api)

    def test_qqq_api_rechaza_diferencia_material_en_pesos_de_filas_visibles(self):
        api = pd.DataFrame(
            [
                [f"T{i:02d}", f"Empresa {i}", "Common Stock",
                 1.98 if i == 0 else (100.0 - 1.98) / 49]
                for i in range(50)
            ],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible = pd.DataFrame(
            [[f"T{i:02d}", f"Empresa {i}", "Common Stock", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        with self.assertRaisesRegex(RuntimeError, "peso visible"):
            app.reconciliar_metadatos_qqq_visible(visible, api)

    def test_api_oficial_reconcilia_recuento_y_dividendos_sin_peso(self):
        holdings = [
            {
                "ticker": f"T{i:02}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 1.960784,
                "securityTypeName": "American Depository Receipt - NY" if i == 0 else "Common Stock",
                "marketValueBase": 1.960784,
                "contractExpiryDate": None,
            }
            for i in range(50)
        ]
        holdings.append(
            {
                "ticker": "USDPDV",
                "issuerName": "USD Pending Dividends",
                "percentageOfTotalNetAssets": None,
                "securityTypeName": "Currency",
                "marketValueBase": 2,
                "contractExpiryDate": None,
            }
        )
        data = {
            "effectiveDate": self.FECHA,
            "totalNumberOfHoldings": len(holdings),
            "holdings": holdings,
        }
        tabla, fecha = app._tabla_qqq_oficial(data)
        procesado = app.proc_qqq(tabla, fecha)

        self.assertEqual(fecha, self.FECHA)
        self.assertEqual(len(tabla), 51)
        self.assertAlmostEqual(tabla["Weight"].sum(), 100)
        residual = 100 - 50 * 1.960784
        self.assertAlmostEqual(tabla.attrs["peso_sin_tna_derivado"], residual)
        self.assertNotIn("__QQQ_DIVIDENDOS_PENDIENTES", procesado["w"].index)
        self.assertAlmostEqual(procesado["ef"], residual)
        self.assertEqual(procesado["desconocido"], 0)
        self.assertAlmostEqual(procesado["bruto"], 100)

        data["totalNumberOfHoldings"] += 1
        with self.assertRaisesRegex(RuntimeError, "recuento incompleto"):
            app._tabla_qqq_oficial(data)

    def test_api_acepta_dng_diario_completo_y_rechaza_top10(self):
        diario = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=daily&productType=ETF"
        )
        self.assertTrue(app._es_api_qqq(diario))
        self.assertFalse(app._es_api_qqq(diario + "&loadType=initial"))
        mensual = diario.replace("interval=daily", "interval=monthly")
        self.assertTrue(app._es_api_qqq(mensual))
        self.assertFalse(app._es_api_qqq(mensual + "&loadType=initial"))
        self.assertFalse(app._es_api_qqq(diario.replace("holdings/fund", "weightedHoldings/fund")))
        legado = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "46090E103/holdings/fund?idType=cusip&productType=ETF"
        )
        self.assertTrue(app._es_api_qqq(legado))

    def test_api_descarga_la_tabla_completa_sin_parametro_de_paginacion(self):
        holdings = [
            {
                "ticker": f"T{i:02}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2,
                "securityTypeName": "Common Stock",
            }
            for i in range(50)
        ]
        data = {
            "effectiveDate": self.FECHA,
            "totalNumberOfHoldings": len(holdings),
            "holdings": holdings,
        }
        url = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF"
        )
        response = type(
            "Response",
            (),
            {"status_code": 200, "url": url, "json": lambda self: data},
        )()
        with patch.object(app.requests, "get", return_value=response) as get:
            tabla, fecha = app.qqq_api()

        self.assertEqual(len(tabla), 50)
        self.assertEqual(fecha, self.FECHA)
        self.assertIn("interval=monthly", get.call_args.args[0])
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_mensual")
        self.assertNotIn("loadType", get.call_args.args[0])
        headers = get.call_args.kwargs["headers"]
        self.assertEqual(headers["User-Agent"], app.UA_INVESCO)
        self.assertNotIn("Mozilla", headers["User-Agent"])
        self.assertIn("finanzas", headers["User-Agent"].lower())
        with self.assertRaisesRegex(RuntimeError, "recuento incompleto"):
            app._tabla_qqq_oficial(
                {"effectiveDate": self.FECHA, "totalNumberOfHoldings": 106, "holdings": holdings[:10]}
            )

    def test_qqq_api_registra_errores_mensual_y_diario_si_usa_respaldo_cusip(self):
        holdings = [
            {
                "ticker": f"T{i:02d}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2.0,
                "securityTypeName": "Common Stock",
                "cusip": f"000000{i:03d}",
            }
            for i in range(50)
        ]
        data = {
            "effectiveDate": "2026-12-28",
            "totalNumberOfHoldings": 50,
            "holdings": holdings,
        }
        base = "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
        url_mensual = base + "QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF"
        url_diario = base + "QQQ/holdings/fund?idType=ticker&interval=daily&productType=ETF"
        url_cusip = base + "46090E103/holdings/fund?idType=cusip&productType=ETF"

        def respuesta(status, url):
            return type(
                "Response",
                (),
                {"status_code": status, "url": url, "json": lambda self: data},
            )()

        with patch.object(
            app.requests,
            "get",
            side_effect=[
                respuesta(503, url_mensual),
                respuesta(503, url_mensual),
                respuesta(503, url_diario),
                respuesta(503, url_diario),
                respuesta(200, url_cusip),
            ],
        ) as get, patch.object(app.time, "sleep"):
            tabla, fecha = app.qqq_api()

        self.assertEqual(fecha, "2026-12-28")
        self.assertEqual(len(tabla), 50)
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_cusip")
        self.assertEqual(len(tabla.attrs["errores_endpoint_qqq"]), 4)
        self.assertTrue(all("HTTP 503" in x for x in tabla.attrs["errores_endpoint_qqq"]))
        self.assertTrue(all("DNG mensual" in x for x in tabla.attrs["errores_endpoint_qqq"][:2]))
        self.assertTrue(all("DNG diario" in x for x in tabla.attrs["errores_endpoint_qqq"][2:]))
        self.assertEqual(get.call_count, 5)

    def test_api_acepta_dng_mensual_primario_y_diario_de_respaldo(self):
        mensual = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF"
        )
        diario = mensual.replace("interval=monthly", "interval=daily")
        self.assertTrue(app._es_api_qqq(mensual))
        self.assertTrue(app._es_api_qqq(diario))
        self.assertFalse(app._es_api_qqq(mensual + "&loadType=initial"))
        self.assertFalse(app._es_api_qqq(mensual.replace("holdings/fund", "weightedHoldings/fund")))
        legado = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "46090E103/holdings/fund?idType=cusip&productType=ETF"
        )
        self.assertTrue(app._es_api_qqq(legado))

    def test_dng_mensual_con_fecha_futura_invalida_intenta_diario(self):
        holdings = [
            {
                "ticker": f"T{i:02d}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2.0,
                "securityTypeName": "Common Stock",
                "cusip": f"000000{i:03d}",
            }
            for i in range(50)
        ]
        hoy = "2026-12-29"
        futuro = "2026-12-30"
        url_mensual = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF"
        )
        url_diario = url_mensual.replace("interval=monthly", "interval=daily")

        def respuesta(url, fecha):
            data = {
                "effectiveDate": fecha,
                "totalNumberOfHoldings": len(holdings),
                "holdings": holdings,
            }
            return type(
                "Response",
                (),
                {"status_code": 200, "url": url, "json": lambda self: data},
            )()

        llamadas = []

        def consultar(url, **kwargs):
            llamadas.append(url)
            return respuesta(url, futuro if "interval=monthly" in url else hoy)

        ahora = app.datetime(
            2026, 12, 29, 12, 0,
            tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"),
        )
        with patch.object(app, "AHORA", ahora), patch.object(
            app.requests, "get", side_effect=consultar
        ), patch.object(app.time, "sleep"):
            tabla, fecha = app.qqq_api()

        self.assertEqual(fecha, hoy)
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_diario")
        self.assertEqual(len(llamadas), 3)
        self.assertIn("interval=monthly", llamadas[0])
        self.assertIn("interval=monthly", llamadas[1])
        self.assertIn("interval=daily", llamadas[2])
        self.assertTrue(any("posterior a hoy" in error for error in tabla.attrs["errores_endpoint_qqq"]))

    def test_qqq_api_usa_dng_diario_como_respaldo_si_falla_mensual(self):
        holdings = [
            {
                "ticker": f"T{i:02d}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2.0,
                "securityTypeName": "Common Stock",
            }
            for i in range(50)
        ]
        data = {
            "effectiveDate": self.FECHA,
            "totalNumberOfHoldings": len(holdings),
            "holdings": holdings,
        }
        url_diario = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=daily&productType=ETF"
        )
        response = type(
            "Response",
            (),
            {"status_code": 200, "url": url_diario, "json": lambda self: data},
        )()
        llamadas = []

        def responder(url, **kwargs):
            llamadas.append(url)
            if "interval=monthly" in url:
                raise app.requests.ConnectionError("DNG mensual no disponible")
            return response

        with patch.object(app.requests, "get", side_effect=responder), patch.object(
            app.time, "sleep"
        ):
            tabla, fecha = app.qqq_api()

        self.assertEqual(fecha, self.FECHA)
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_diario")
        self.assertEqual(len(llamadas), 3)
        self.assertIn("interval=monthly", llamadas[0])
        self.assertIn("interval=monthly", llamadas[1])
        self.assertIn("interval=daily", llamadas[2])

    def test_dng_mensual_usa_effective_date_y_conserva_precision_alphabet(self):
        holdings = [
            {
                "ticker": f"T{i:02d}",
                "issuerName": f"Company {i}",
                "units": 1000 + i,
                "percentageOfTotalNetAssets": 2.0,
                "securityTypeName": "Common Stock",
                "cusip": f"000000{i:03d}",
            }
            for i in range(48)
        ]
        holdings.extend([
            {
                "ticker": "GOOGL",
                "issuerName": "Alphabet Inc Class A",
                "units": 44000000,
                "percentageOfTotalNetAssets": 2.123456,
                "securityTypeName": "Common Stock",
                "cusip": "02079K305",
            },
            {
                "ticker": "GOOG",
                "issuerName": "Alphabet Inc Class C",
                "units": 41000000,
                "percentageOfTotalNetAssets": 1.876544,
                "securityTypeName": "Common Stock",
                "cusip": "02079K107",
            },
        ])
        effective_date = "2026-12-29"
        data = {
            "cusip": "QQQ",
            "effectiveDate": effective_date,
            "effectiveBusinessDate": effective_date,
            "totalNumberOfHoldings": len(holdings),
            "holdings": holdings,
        }
        url = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF"
        )
        response = type(
            "Response",
            (),
            {"status_code": 200, "url": url, "json": lambda self: data},
        )()
        with patch.object(app.requests, "get", return_value=response) as get:
            tabla, fecha = app.qqq_api()
        self.assertEqual(fecha, effective_date)
        self.assertEqual(len(tabla), 50)
        self.assertEqual(tabla.loc[tabla["Ticker"] == "GOOGL", "CUSIP"].iloc[0], "02079K305")
        self.assertEqual(tabla.loc[tabla["Ticker"] == "GOOG", "CUSIP"].iloc[0], "02079K107")
        self.assertAlmostEqual(float(tabla.loc[tabla["Ticker"] == "GOOGL", "Weight"].iloc[0]), 2.123456, places=9)
        self.assertAlmostEqual(float(tabla.loc[tabla["Ticker"] == "GOOG", "Weight"].iloc[0]), 1.876544, places=9)
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_mensual")
        self.assertEqual(tabla.attrs["precision_qqq"], "percentageOfTotalNetAssets")
        self.assertIn("interval=monthly", get.call_args.args[0])

    def test_qqq_total_usa_html_y_conserva_diagnostico_si_fallan_todos_los_dng(self):
        tabla_web = pd.DataFrame([
            {
                "Ticker": f"T{i:02d}",
                "Empresa": f"Company {i}",
                "Tipo": "Common Stock",
                "Weight": 2.0,
            }
            for i in range(50)
        ])
        tabla_web.attrs.update(fecha_web="2026-12-28", tabla_visible_invesco=True)

        async def web(_nav):
            return tabla_web, "2026-12-28"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        ahora = app.datetime(
            2026, 12, 29, 12, 0,
            tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"),
        )
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "qqq_api",
            side_effect=RuntimeError(
                "API oficial de Invesco: DNG mensual HTTP 503; DNG diario HTTP 503; DNG CUSIP HTTP 503"
            ),
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", side_effect=RuntimeError("CSV temporalmente no disponible")
        ):
            tabla, fecha = asyncio.run(run())

        self.assertIs(tabla, tabla_web)
        self.assertEqual(fecha, "2026-12-28")
        self.assertIn("DNG mensual HTTP 503", " | ".join(tabla.attrs["errores_endpoint_qqq"]))
        self.assertIn("Invesco All QQQ Holdings", tabla.attrs["fuente_qqq"])

    def test_qqq_total_prioriza_dng_mensual_y_no_consulta_fuentes_secundarias(self):
        tabla_api = pd.DataFrame([
            {"Ticker": f"T{i:02}", "Empresa": f"Company {i}", "Tipo": "Common Stock", "Weight": 2.0}
            for i in range(50)
        ])
        tabla_api.attrs.update(endpoint_qqq="dng_mensual", fuente_qqq="Invesco DNG mensual primario")

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        ahora = app.datetime(
            2026, 12, 29, 23, 0,
            tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"),
        )
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "qqq_api", return_value=(tabla_api, "2026-12-28")
        ), patch.object(
            app, "qqq_web", side_effect=AssertionError("No debe consultarse HTML con DNG mensual válido")
        ) as web, patch.object(
            app, "qqq_csv", side_effect=AssertionError("No debe consultarse CSV con DNG mensual válido")
        ) as csv:
            tabla, fecha = asyncio.run(run())
        self.assertIs(tabla, tabla_api)
        self.assertEqual(fecha, "2026-12-28")
        web.assert_not_called()
        csv.assert_not_called()

    def test_dng_mensual_gana_a_diario_aunque_diario_informe_fecha_posterior(self):
        holdings = [
            {
                "ticker": f"T{i:02d}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2.0,
                "securityTypeName": "Common Stock",
                "cusip": f"000000{i:03d}",
            }
            for i in range(50)
        ]
        fecha_mensual = "2026-12-28"
        fecha_diaria_posterior = "2026-12-29"

        def respuesta(url):
            fecha = fecha_mensual if "interval=monthly" in url else fecha_diaria_posterior
            data = {
                "effectiveDate": fecha,
                "totalNumberOfHoldings": len(holdings),
                "holdings": holdings,
            }
            return type(
                "Response",
                (),
                {"status_code": 200, "url": url, "json": lambda self: data},
            )()

        llamadas = []

        def consultar(url, **kwargs):
            llamadas.append(url)
            return respuesta(url)

        with patch.object(app.requests, "get", side_effect=consultar):
            tabla, fecha = app.qqq_api()

        self.assertEqual(fecha, fecha_mensual)
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_mensual")
        self.assertEqual(len(llamadas), 1)
        self.assertIn("interval=monthly", llamadas[0])
        self.assertFalse(any("interval=daily" in url for url in llamadas))


    def test_dng_diario_usa_effective_date_y_conserva_precision_alphabet(self):
        holdings = [
            {
                "ticker": f"T{i:02d}",
                "issuerName": f"Company {i}",
                "units": 1000 + i,
                "percentageOfTotalNetAssets": 2.0,
                "securityTypeName": "Common Stock",
                "cusip": f"000000{i:03d}",
            }
            for i in range(48)
        ]
        holdings.extend([
            {
                "ticker": "GOOGL",
                "issuerName": "Alphabet Inc Class A",
                "units": 44000000,
                "percentageOfTotalNetAssets": 2.123456,
                "securityTypeName": "Common Stock",
                "cusip": "02079K305",
            },
            {
                "ticker": "GOOG",
                "issuerName": "Alphabet Inc Class C",
                "units": 41000000,
                "percentageOfTotalNetAssets": 1.876544,
                "securityTypeName": "Common Stock",
                "cusip": "02079K107",
            },
        ])
        effective_date = "2026-12-29"
        data = {
            "cusip": "QQQ",
            "effectiveDate": effective_date,
            "effectiveBusinessDate": effective_date,
            "totalNumberOfHoldings": len(holdings),
            "holdings": holdings,
        }
        url_mensual = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF"
        )
        url_diario = url_mensual.replace("interval=monthly", "interval=daily")
        error_mensual = type(
            "Response",
            (),
            {"status_code": 503, "url": url_mensual, "json": lambda self: data},
        )()
        response_diaria = type(
            "Response",
            (),
            {"status_code": 200, "url": url_diario, "json": lambda self: data},
        )()
        with patch.object(
            app.requests, "get", side_effect=[error_mensual, error_mensual, response_diaria]
        ) as get, patch.object(app.time, "sleep"):
            tabla, fecha = app.qqq_api()
        self.assertEqual(fecha, effective_date)
        self.assertEqual(len(tabla), 50)
        self.assertEqual(tabla.loc[tabla["Ticker"] == "GOOGL", "CUSIP"].iloc[0], "02079K305")
        self.assertEqual(tabla.loc[tabla["Ticker"] == "GOOG", "CUSIP"].iloc[0], "02079K107")
        self.assertAlmostEqual(float(tabla.loc[tabla["Ticker"] == "GOOGL", "Weight"].iloc[0]), 2.123456, places=9)
        self.assertAlmostEqual(float(tabla.loc[tabla["Ticker"] == "GOOG", "Weight"].iloc[0]), 1.876544, places=9)
        self.assertEqual(tabla.attrs["endpoint_qqq"], "dng_diario")
        self.assertEqual(tabla.attrs["precision_qqq"], "percentageOfTotalNetAssets")
        self.assertIn("interval=monthly", get.call_args_list[0].args[0])
        self.assertIn("interval=daily", get.call_args_list[-1].args[0])

    def test_qqq_total_prioriza_dng_diario_y_su_effective_date_dinamica(self):
        tabla_api = pd.DataFrame([
            {"Ticker": f"T{i:02}", "Empresa": f"Company {i}", "Tipo": "Common Stock", "Weight": 2.0}
            for i in range(50)
        ])
        tabla_api.attrs.update(endpoint_qqq="dng_diario", fuente_qqq="Invesco DNG diario")
        tabla_web = pd.DataFrame({"Ticker": ["STALE"], "Weight": [100.0]})
        tabla_web.attrs.update(fecha_web="2026-12-28", tabla_visible_invesco=True)

        async def web(_nav):
            return tabla_web, "2026-12-28"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        ahora = app.datetime(
            2026, 12, 29, 23, 0,
            tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"),
        )
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "qqq_api", return_value=(tabla_api, "2026-12-29")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=(pd.DataFrame(), "2026-12-28")
        ):
            tabla, fecha = asyncio.run(run())
        self.assertIs(tabla, tabla_api)
        self.assertEqual(fecha, "2026-12-29")

    def test_qqq_total_prioriza_dng_cusip_de_precision_completa_sobre_html_redondeado(self):
        tabla_api = pd.DataFrame([
            {"Ticker": f"T{i:02d}", "Empresa": f"Company {i}", "Tipo": "Common Stock", "Weight": 2.0}
            for i in range(50)
        ])
        tabla_api.attrs.update(
            endpoint_qqq="dng_cusip",
            fuente_qqq="Invesco DNG CUSIP respaldo",
            precision_qqq="percentageOfTotalNetAssets",
            errores_endpoint_qqq=("DNG diario intento 1: RuntimeError: HTTP 503",),
        )
        tabla_web = pd.DataFrame({"Ticker": ["STALE"], "Weight": [100.0]})
        tabla_web.attrs.update(fecha_web="2026-12-28", tabla_visible_invesco=True)

        async def web(_nav):
            return tabla_web, "2026-12-28"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        ahora = app.datetime(
            2026, 12, 29, 12, 0,
            tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"),
        )
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "qqq_api", return_value=(tabla_api, "2026-12-28")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=(pd.DataFrame(), "2026-12-28")
        ):
            tabla, fecha = asyncio.run(run())
        self.assertIs(tabla, tabla_api)
        self.assertEqual(fecha, "2026-12-28")

    def test_qqq_usa_html_con_fecha_visible_si_fallan_los_dng(self):
        tabla_web = pd.DataFrame({"Ticker": ["AAPL"], "Weight": [50.0]})
        tabla_web.attrs["fecha_api"] = "2026-12-11"
        tabla_web.attrs["fecha_web"] = "2026-12-11"

        async def web(_nav):
            return tabla_web, "2026-12-11"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = app.datetime(2026, 12, 12, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ) as api, patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=("tabla csv", "2026-12-11")
        ) as csv:
            tabla, fecha = asyncio.run(run())

        self.assertIs(tabla, tabla_web)
        self.assertEqual(fecha, "2026-12-11")
        api.assert_called_once()
        csv.assert_called_once()

    def test_qqq_acepta_ultima_fecha_visible_de_invesco_a_dos_ruedas(self):
        tabla_web = pd.DataFrame({"Ticker": ["AAPL"], "Weight": [50.0]})
        tabla_web.attrs["fecha_api"] = "2026-12-16"
        tabla_web.attrs["fecha_web"] = "2026-12-16"

        async def web(_nav):
            return tabla_web, "2026-12-16"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = DateTime(2026, 12, 21, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ) as api, patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=("tabla csv", "2026-12-16")
        ) as csv:
            tabla, fecha = asyncio.run(run())

        self.assertIs(tabla, tabla_web)
        self.assertEqual(fecha, "2026-12-16")
        api.assert_called_once()
        csv.assert_called_once()


    def test_qqq_acepta_fecha_oficial_a_tres_ruedas(self):
        tabla_web = pd.DataFrame({"Ticker": ["AAPL"], "Weight": [50.0]})
        tabla_web.attrs["fecha_api"] = "2026-12-15"
        tabla_web.attrs["fecha_web"] = "2026-12-15"

        async def web(_nav):
            return tabla_web, "2026-12-15"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = DateTime(2026, 12, 21, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=("tabla csv", "2026-12-15")
        ), patch.object(
            app, "qqq_selenium", side_effect=RuntimeError("Chrome de prueba no disponible")
        ):
            tabla, fecha = asyncio.run(run())

        self.assertIs(tabla, tabla_web)
        self.assertEqual(fecha, "2026-12-15")


    def test_qqq_usa_chrome_para_confirmar_fecha_si_playwright_no_expone_fecha_visible(self):
        tabla_api = pd.DataFrame([
            {"Ticker": f"T{i:02}", "Empresa": f"Company {i}", "Tipo": "Common Stock", "Weight": 2.0}
            for i in range(50)
        ])
        tabla_chrome = tabla_api.copy()
        tabla_chrome.attrs["fecha_web"] = "2026-12-20"
        tabla_chrome.attrs["tabla_visible_invesco"] = True

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = app.datetime(
            2026, 12, 21, 15, 30,
            tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires")
        )
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ), patch.object(
            app, "qqq_web", side_effect=RuntimeError("Playwright no expuso la fecha visible")
        ), patch.object(
            app, "qqq_csv", return_value=(tabla_api, "2026-12-21")
        ), patch.object(
            app, "qqq_selenium", return_value=(tabla_chrome, "2026-12-20")
        ) as chrome:
            tabla, fecha = asyncio.run(run())

        self.assertIs(tabla, tabla_chrome)
        self.assertEqual(fecha, "2026-12-20")
        chrome.assert_called_once()

    def test_qqq_completa_metadatos_con_csv_oficial_del_mismo_corte_si_api_no_concilia(self):
        fecha = self.FECHA
        visible = pd.DataFrame(
            [["", f"Company {i}", "", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible.attrs.update(
            fecha_web=fecha,
            fecha_api=fecha,
            tabla_visible_invesco=True,
        )
        api = pd.DataFrame(
            [[f"A{i:02d}", f"Other issuer {i}", "Common Stock", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        csv = pd.DataFrame(
            [[f"T{i:02d}", f"Company {i} Inc.", "Common Stock", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        csv.attrs["peso_sin_tna_derivado"] = 0.0

        async def web(_nav):
            return visible, fecha

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        ahora = DateTime(2026, 11, 19, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=(csv, fecha)
        ):
            tabla, fecha_real = asyncio.run(run())

        self.assertEqual(fecha_real, fecha)
        self.assertEqual(tabla["Ticker"].tolist(), [f"T{i:02d}" for i in range(50)])
        self.assertEqual(set(tabla["Tipo"]), {"Common Stock"})
        np.testing.assert_array_equal(tabla["Weight"].to_numpy(), visible["Weight"].to_numpy())
        self.assertEqual(tabla.attrs["fuente_metadatos_mismo_corte"], "CSV oficial")

    def test_qqq_no_completa_metadatos_con_csv_de_otro_corte(self):
        fecha = self.FECHA
        visible = pd.DataFrame(
            [["", f"Company {i}", "", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        visible.attrs.update(
            fecha_web=fecha,
            fecha_api=fecha,
            tabla_visible_invesco=True,
        )
        api = pd.DataFrame(
            [[f"A{i:02d}", f"Other issuer {i}", "Common Stock", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )
        csv = pd.DataFrame(
            [[f"T{i:02d}", f"Company {i} Inc.", "Common Stock", 2.0] for i in range(50)],
            columns=["Ticker", "Empresa", "Tipo", "Weight"],
        )

        async def web(_nav):
            return visible, fecha

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        ahora = DateTime(2026, 11, 19, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=(csv, "2026-11-17")
        ):
            with self.assertRaisesRegex(RuntimeError, "mismo corte"):
                asyncio.run(run())


    def test_qqq_acepta_tabla_visible_completa_sin_dependencia_de_api_coincidente(self):
        tabla_web = pd.DataFrame([
            {"Ticker": f"T{i:02}", "Empresa": f"Company {i}", "Tipo": "Common Stock", "Weight": 2.0}
            for i in range(50)
        ])
        tabla_web.attrs["fecha_web"] = "2026-12-11"
        tabla_web.attrs["fecha_api"] = None
        tabla_web.attrs["tabla_visible_invesco"] = True

        async def web(_nav):
            return tabla_web, "2026-12-11"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = app.datetime(2026, 12, 12, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("API desfasada")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", side_effect=RuntimeError("CSV no disponible")
        ), patch.object(
            app, "qqq_selenium", side_effect=RuntimeError("Chrome no disponible")
        ):
            tabla, fecha = asyncio.run(run())

        self.assertIs(tabla, tabla_web)
        self.assertEqual(fecha, "2026-12-11")

    def test_qqq_rechaza_publicar_fecha_visible_sin_tabla_completa_si_falla_dng(self):
        tabla_api = pd.DataFrame({"Ticker": ["AAPL"], "Weight": [50.0]})

        async def web(_nav):
            return None, "2026-12-11"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = app.datetime(2026, 12, 12, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", side_effect=RuntimeError("CSV temporalmente no disponible")
        ), patch.object(
            app, "qqq_selenium", side_effect=RuntimeError("Chrome de prueba no disponible")
        ):
            with self.assertRaisesRegex(RuntimeError, "No se pudo obtener una tabla QQQ oficial vigente"):
                asyncio.run(run())

    def test_qqq_no_sustituye_fecha_web_ausente_por_fecha_api(self):
        tabla_api = pd.DataFrame({"Ticker": ["AAPL"], "Weight": [50.0]})
        tabla_api.attrs["fecha_api"] = "2026-12-12"

        async def web(_nav):
            return tabla_api, "2026-12-12"

        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        fecha_simulada = app.datetime(2026, 12, 12, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", fecha_simulada), patch.object(
            app, "qqq_api", side_effect=RuntimeError("DNG no validó; activar respaldo HTML/CSV")
        ), patch.object(
            app, "qqq_web", side_effect=web
        ), patch.object(
            app, "qqq_csv", return_value=(tabla_api, "2026-12-12")
        ), patch.object(
            app, "qqq_selenium", side_effect=RuntimeError("Chrome tampoco expuso fecha")
        ):
            with self.assertRaisesRegex(RuntimeError, "No se pudo leer una fecha visible verificable"):
                asyncio.run(run())

    def test_api_deriva_dividendos_pendientes_si_los_pesos_conocidos_ya_suman_100(self):
        holdings = [
            {
                "ticker": f"T{i:02}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2,
                "securityTypeName": "Common Stock",
                "marketValueBase": 100,
            }
            for i in range(50)
        ]
        holdings.append(
            {
                "ticker": "USDPDV",
                "issuerName": "USD Pending Dividends",
                "percentageOfTotalNetAssets": None,
                "securityTypeName": "Currency",
                "marketValueBase": 5.26,
            }
        )
        tabla, fecha = app._tabla_qqq_oficial(
            {
                "effectiveDate": self.FECHA,
                "totalNumberOfHoldings": len(holdings),
                "holdings": holdings,
            }
        )
        peso_dividendos = 100 * 5.26 / (50 * 100 + 5.26)

        self.assertEqual(fecha, self.FECHA)
        self.assertEqual(len(tabla), 51)
        self.assertAlmostEqual(tabla["Weight"].sum(), 100)
        self.assertAlmostEqual(tabla.iloc[-1]["Weight"], peso_dividendos, places=8)
        self.assertAlmostEqual(tabla.iloc[:-1]["Weight"].sum(), 100 - peso_dividendos, places=8)
        self.assertAlmostEqual(tabla.attrs["peso_sin_tna_derivado"], peso_dividendos, places=8)

    def test_api_no_infiere_pesos_qqq_solo_desde_valor_de_mercado(self):
        holdings = [
            {
                "ticker": f"T{i:02}",
                "issuerName": f"Company {i}",
                "securityTypeName": "Common Stock",
                "marketValueBase": 2,
            }
            for i in range(50)
        ]
        data = {
            "effectiveDate": self.FECHA,
            "totalNumberOfHoldings": len(holdings),
            "holdings": holdings,
        }

        with self.assertRaisesRegex(RuntimeError, "sin columna de peso"):
            app._tabla_qqq_oficial(data)

    def test_api_oficial_no_acepta_posicion_sin_tipo_o_ticker_como_efectivo(self):
        holdings = [
            {
                "ticker": f"T{i:02}",
                "issuerName": f"Company {i}",
                "percentageOfTotalNetAssets": 2,
                "securityTypeName": "Common Stock",
                "marketValueBase": 2,
            }
            for i in range(50)
        ]
        holdings.append(
            {
                "ticker": "",
                "issuerName": "Unidentified instrument",
                "percentageOfTotalNetAssets": None,
                "securityTypeName": "Other",
                "marketValueBase": 1,
            }
        )
        with self.assertRaisesRegex(RuntimeError, "no están identificadas"):
            app._tabla_qqq_oficial(
                {"effectiveDate": self.FECHA, "totalNumberOfHoldings": 51, "holdings": holdings}
            )

    def test_descarga_usa_el_csv_oficial_y_exige_tabla_completa(self):
        csv = "Holding Ticker,Name,Security Type,Weight,Date\n" + "".join(
            f"T{i:02},Company {i},Equity,2,2026-11-18\n" for i in range(50)
        )
        response = type(
            "Response",
            (),
            {
                "status_code": 200,
                "content": csv.encode().ljust(2100),
                "text": csv,
                "url": "https://www.invesco.com/us/financial-products/etfs/holdings/main/holdings/0",
            },
        )()
        with patch.object(app.requests, "get", return_value=response) as get, patch.object(app.time, "sleep"):
            tabla, fecha = app.qqq_csv()

        self.assertEqual(len(tabla), 50)
        self.assertEqual(fecha, self.FECHA)
        self.assertIn("www.invesco.com", get.call_args.args[0])
        self.assertEqual(get.call_count, 1)

        response.url = "https://www.invesco.com/us/en/financial-products/etfs.html"
        with patch.object(app.requests, "get", return_value=response) as get, patch.object(app.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "redirigió"):
                app.qqq_csv()
        self.assertEqual(get.call_count, 3)

    def test_csv_reintenta_un_error_transitorio_y_acepta_la_tabla_completa(self):
        csv = "Holding Ticker,Name,Security Type,Weight,Date\n" + "".join(
            f"T{i:02},Company {i},Equity,2,2026-11-18\n" for i in range(50)
        )
        no_disponible = type(
            "Response",
            (),
            {
                "status_code": 406,
                "content": b"",
                "text": "",
                "url": "https://www.invesco.com/us/financial-products/etfs/holdings/main/holdings/0",
            },
        )()
        disponible = type(
            "Response",
            (),
            {
                "status_code": 200,
                "content": csv.encode().ljust(2100),
                "text": csv,
                "url": no_disponible.url,
            },
        )()
        with patch.object(app.requests, "get", side_effect=[no_disponible, disponible]) as get, patch.object(app.time, "sleep") as sleep:
            tabla, fecha = app.qqq_csv()

        self.assertEqual(len(tabla), 50)
        self.assertEqual(fecha, self.FECHA)
        self.assertEqual(get.call_count, 2)
        sleep.assert_called_once_with(2)


    def test_qqq_web_abre_la_pagina_oficial_y_pulsa_see_all_holdings(self):
        source = leer_fuente_actualizar()
        self.assertIn('LANDINGS = ("https://www.invesco.com/qqq-etf/en/about.html",)', source)
        self.assertIn('pg.get_by_text(re.compile(r"^\\s*See all holdings\\s*>?\\s*$", re.I)).last', source)
        self.assertIn("await boton.click(timeout=15000)", source)
        self.assertIn("boton.click()", source)
        self.assertIn("totalNumberOfHoldings", source)
        self.assertLess(source.index('pg.on("response", on_resp)'), source.index('await pg.goto(LANDINGS[0]'))
        self.assertNotIn("hits.clear()", source[source.index("async def qqq_web"):source.index("async def brk_web")])
        self.assertIn("fecha_qqq_publicada", source)
        self.assertNotIn('d.get_log("performance")  # descartar la respuesta inicial del top 10', source)

    def test_fecha_qqq_publicada_concilia_landing_y_all_holdings(self):
        self.assertEqual(
            app.fecha_qqq_publicada(
                "Invesco QQQ holdings as of December 20, 2026. "
                "All QQQ holdings as of 12/20/26."
            ),
            "2026-12-20",
        )
        self.assertEqual(
            app.fecha_qqq_publicada("All QQQ holdings as of 12/20/2026."),
            "2026-12-20",
        )
        self.assertEqual(
            app.fecha_qqq_publicada("All QQQ holdings as of December 20, 2026."),
            "2026-12-20",
        )
        self.assertEqual(
            app.fecha_qqq_publicada("Invesco QQQ holdings as of December 21, 2026."),
            "2026-12-21",
        )
        self.assertEqual(
            app.fecha_qqq_publicada(
                "Invesco QQQ holdings as of diciembre 20, 2026. "
                "All QQQ holdings as of 12/20/2026."
            ),
            "2026-12-20",
        )
        self.assertEqual(
            app.fechas_qqq_publicadas(
                "Invesco QQQ holdings as of diciembre 20, 2026. "
                "All QQQ holdings as of 12/20/2026."
            ),
            {"landing": "2026-12-20", "tabla": "2026-12-20"},
        )
        self.assertEqual(
            app.fecha_qqq_publicada("All QQQ holdings as of 20/12/2026."),
            "2026-12-20",
        )
        # El resumen Top 10 puede quedar en otro corte; All Holdings gobierna la composición.
        texto_cortes_distintos = (
            "Invesco QQQ holdings as of December 28, 2026. "
            "All QQQ holdings as of 12/27/2026."
        )
        self.assertEqual(app.fecha_qqq_publicada(texto_cortes_distintos), "2026-12-27")
        self.assertEqual(
            app.fechas_qqq_publicadas(texto_cortes_distintos),
            {"landing": "2026-12-28", "tabla": "2026-12-27"},
        )
        self.assertEqual(
            app.fecha_qqq_publicada("Invesco QQQ holdings as of December 28, 2026."),
            "2026-12-28",
        )
        self.assertIsNone(app.fecha_qqq_publicada("Página de Invesco sin fecha de holdings"))

    def test_tabla_visible_qqq_acepta_100_01_por_redondeo_y_no_reescala(self):
        filas = "".join(
            f'<tr data-ticker="T{i:02d}"><td>Company {i}</td>'
            f'<td>{(2.01 if i == 0 else 2.00):.2f}%</td><td></td></tr>'
            for i in range(50)
        )
        html = (
            "<table><thead><tr><th>Company</th>"
            "<th>Selecting an option will update the content below</th>"
            "<th>Allocation</th></tr></thead><tbody>" + filas + "</tbody></table>"
        )
        referencias = pd.DataFrame([
            {"Ticker": f"T{i:02d}", "Empresa": f"Company {i}", "Tipo": "Common Stock", "Weight": 1.0}
            for i in range(50)
        ])
        tabla = app._tabla_qqq_visible([html], referencias=[referencias])
        self.assertEqual(len(tabla), 50)
        self.assertAlmostEqual(float(tabla["Weight"].sum()), 100.01, places=8)
        self.assertAlmostEqual(tabla.attrs["tolerancia_redondeo_pct"], 0.250001, places=8)
        self.assertEqual(tabla.loc[0, "Ticker"], "T00")
        self.assertEqual(tabla.loc[0, "Weight"], 2.01)

    def test_tabla_visible_qqq_rechaza_exceso_superior_al_redondeo(self):
        filas = "".join(
            f'<tr data-ticker="T{i:02d}"><td>Company {i}</td><td>2.02%</td><td></td></tr>'
            for i in range(50)
        )
        html = (
            "<table><thead><tr><th>Company</th>"
            "<th>Selecting an option will update the content below</th>"
            "<th>Allocation</th></tr></thead><tbody>" + filas + "</tbody></table>"
        )
        with self.assertRaisesRegex(RuntimeError, "fuera de tolerancia"):
            app._tabla_qqq_visible([html])

class CNBCWebTests(unittest.TestCase):
    def test_espera_y_revalida_hasta_tabla_completa_sin_recargar(self):
        class Locator:
            async def click(self, **kwargs):
                return None

            async def evaluate_all(self, _script):
                return ["<table><tr><td>TOTAL</td></tr></table>"]

            async def inner_text(self):
                return "Berkshire Cash and Market Capitalization"

        class Mouse:
            async def wheel(self, *_args):
                return None

        class Page:
            def __init__(self):
                self.reloads = 0
                self.waits = []
                self.mouse = Mouse()

            async def goto(self, *_args, **_kwargs):
                return None

            async def reload(self, **_kwargs):
                self.reloads += 1

            async def wait_for_selector(self, *_args, **_kwargs):
                return None

            async def wait_for_timeout(self, timeout):
                self.waits.append(timeout)

            async def evaluate(self, _script):
                return "Berkshire Cash and Market Capitalization"

            def locator(self, _selector):
                return Locator()

        class Context:
            def __init__(self):
                self.page = Page()
                self.closed = False

            async def new_page(self):
                return self.page

            async def close(self):
                self.closed = True

        context = Context()
        validaciones = []

        async def abrir_contexto(_nav):
            return context

        def validar(tablas, cuerpo):
            validaciones.append((tablas, cuerpo))
            if len(validaciones) == 1:
                raise RuntimeError("tabla todavía incompleta")
            return {"valid": True}

        with patch.object(app, "contexto", side_effect=abrir_contexto), patch.object(
            app, "proc_brk", side_effect=validar
        ):
            tablas, cuerpo = asyncio.run(app.brk_web(object()))

        self.assertEqual(context.page.reloads, 0)
        self.assertTrue(context.closed)
        self.assertEqual(len(validaciones), 2)
        self.assertIn(1000, context.page.waits)
        self.assertIn("TOTAL", tablas[0])
        self.assertIn("Market Capitalization", cuerpo)

@unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the embedded optimizer")
class FronteraTests(unittest.TestCase):
    def test_frontier_is_refined_and_excludes_cartera_even_for_short_ranges(self):
        js = r"""
let source = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => source += chunk);
process.stdin.on('end', () => {
  const html = JSON.parse(source);
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const start = script.indexOf('const OPT_BASE=');
  const end = script.indexOf('function drawMarkowitz(', start);
  const C = {x: '', fee: 0.1815};
  const prices = {
    SPY: [100, 102, 101, 104],
    QQQ: [100, 103, 105, 107],
    'BRK-A': [100, 101, 100.5, 102],
    IWM: [100, 99, 102, 104]
  };
  const TS = prices.SPY.map((_, i) => Date.UTC(2026, 0, i + 1));
  const MO = TS.map(d => new Date(d).getUTCMonth() + 1);
  const YM = TS.map(d => new Date(d).getUTCFullYear()*12+new Date(d).getUTCMonth());
  const WK = TS.map(d => Math.floor(d/604800000));
  const data = {BIL:{s:0,p:[100,100.01,100.02,100.03]}};
  const ser = key => data[key] || null;
  const retornosEntre = (o,first,last) => {
    if(!o || o.s>first || last<=first)return null;
    const r=[];for(let i=first+1;i<=last;i++)r.push(o.p[i]/o.p[i-1]-1);return r;
  };
  const get = key => ({s: 0, p: prices[key]});
  const markowitz = new Function('C', 'TS', 'MO', 'YM', 'WK', 'get', 'ser', 'retornosEntre',
    script.slice(start, end) + '; return markowitz;')(C, TS, MO, YM, WK, get, ser, retornosEntre);
  const result = markowitz(0, 3);
  if (result.keys.includes('CG') || result.keys.length !== 3) throw new Error('Cartera entró en la optimización');
  if (result.points.length <= result.basePoints.length) throw new Error('La frontera no agregó refinamiento');
  for (const p of result.frontier) for (const q of result.points) {
    const dominates = q.downsideVol <= p.downsideVol + 1e-10 && q.cagr >= p.cagr - 1e-10 &&
      (q.downsideVol < p.downsideVol - 1e-10 || q.cagr > p.cagr + 1e-10);
    if (dominates) throw new Error('La frontera contiene una cartera dominada');
  }
  C.x = 'IWM';
  const short = markowitz(0, 1);
  if (!short.keys.includes('IWM') || short.n !== 1) throw new Error('Falló el caso corto o el activo Otro');
});
"""
        subprocess.run(
            ["node", "-e", js],
            input=json.dumps(app.HTML_T),
            check=True,
            capture_output=True,
            text=True,
        )


class ProcesamientoBrkTests(unittest.TestCase):
    def test_formato_cnbc_nuevo_reconcilia_cada_posicion_sin_usar_pct_of_portfolio(self):
        filas = [
            ["", "Berkshire Market Capitalization:", "", "", "", 200_000_000_000, ""],
            ["TOTAL", "", "", "", "", None, None],
        ]
        for i in range(25):
            cantidad = 1000 + i
            precio = 10 + i
            valor = cantidad * precio
            # Porcentajes deliberadamente incorrectos: el parser no debe utilizarlos.
            pct = 432607.8 if i == 0 else 100.0
            filas.append(
                [f"Company {i}", f"T{i:02}", cantidad, "1.0%", precio, valor, pct]
            )
        filas.extend(
            [
                ["Berkshire Cash as of 30 Sep 26:", "", "", "", "", None, None],
                ["$10 billion (Up 3.3% from 30 Jun 26)", "", "", "", "", None, None],
                ["Excluding Rail Cash and Subtracting T-Bills Payable:", "", "", "", "", None, None],
                ["$8 billion (Down 1.9% from 30 Jun 26)", "", "", "", "", None, None],
            ]
        )
        tabla = pd.DataFrame(
            filas,
            columns=["Company", "Symbol", "Holdings", "Stake", "Mkt. price", "Value", "Pct of portfolio"],
        ).to_html(index=False)

        preliminar = app.proc_brk([tabla], self.cuerpo())
        self.assertTrue(preliminar["validacion_cnbc"])
        self.assertEqual(preliminar["lineas"], 25)

        out = app.proc_brk([tabla], self.cuerpo(), self.balance())

        esperado = sum((1000 + i) * (10 + i) for i in range(25))
        self.assertEqual(out["lineas"], 25)
        self.assertEqual(out["pub"], esperado)
        self.assertIsNone(out["total_cnbc"])
        self.assertIsNone(out["dif_total"])
        self.assertEqual(out["tipo_control"], "holdings_x_price")
        self.assertAlmostEqual(out["max_error_valor"], 0)
        self.assertAlmostEqual(out["w"]["T00"], 1000 * 10 / 200_000_000_000 * 100)

    def test_formato_cnbc_nuevo_rechaza_tabla_top10_y_valor_inconsistente(self):
        filas = [
            ["", "Berkshire Market Capitalization:", "", "", "", 200_000_000_000, ""],
            ["TOTAL", "", "", "", "", None, None],
        ]
        for i in range(10):
            cantidad, precio = 1000 + i, 10 + i
            filas.append([f"Company {i}", f"T{i:02}", cantidad, "1.0%", precio, cantidad * precio, 100])
        parcial = pd.DataFrame(
            filas,
            columns=["Company", "Symbol", "Holdings", "Stake", "Mkt. price", "Value", "Pct of portfolio"],
        ).to_html(index=False)
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            app.proc_brk([parcial], self.cuerpo(), self.balance())

        filas = [
            ["", "Berkshire Market Capitalization:", "", "", "", 200_000_000_000, ""],
            ["TOTAL", "", "", "", "", None, None],
        ]
        for i in range(25):
            cantidad, precio = 1000 + i, 10 + i
            valor = cantidad * precio + (5000 if i == 0 else 0)
            filas.append([f"Company {i}", f"T{i:02}", cantidad, "1.0%", precio, valor, 100])
        inconsistente = pd.DataFrame(
            filas,
            columns=["Company", "Symbol", "Holdings", "Stake", "Mkt. price", "Value", "Pct of portfolio"],
        ).to_html(index=False)
        with self.assertRaisesRegex(RuntimeError, "Holdings × Mkt. price no concilia"):
            app.proc_brk([inconsistente], self.cuerpo(), self.balance())

    def cuerpo(self):
        return (
            "Berkshire Cash as of November 1, 2026: $10 billion\n"
            "Excluding Rail Cash: $8 billion\n"
            "Berkshire Market Capitalization: $200 billion\n"
            "Holdings are as of November 1, 2026 and 13F filing on November 14, 2026\n"
            "except for: none. For more on Berkshire"
        )

    def balance(self):
        return {
            "fecha": "2026-09-30",
            "efectivo_insurance": 9_000_000_000,
            "efectivo_rail": 500_000_000,
            "tbills": 500_000_000,
            "tbills_pendientes": 1_500_000_000,
            "cash_bruto": 10_000_000_000,
            "cash_neto": 8_000_000_000,
            "unidad": "US$",
            "fuente": "https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf",
        }

    def tabla(self, total=100_000_000_000, posiciones=None):
        if posiciones is None:
            posiciones = [
                ["Apple Inc.", "AAPL", 60_000_000_000],
                ["Microsoft Corp.", "MSFT", 39_400_000_000],
                ["Preferred investment", "", 100_000_000],
            ]
        filas = [*posiciones, ["TOTAL", "", total]]
        return pd.DataFrame(filas, columns=["Company", "Symbol", "Value"]).to_html(index=False)

    def test_reconcilia_total_y_calcula_residual_con_efectivo_neto_oficial(self):
        out = app.proc_brk([self.tabla()], self.cuerpo(), self.balance())

        self.assertAlmostEqual(out["dif_total"], 0.5)
        self.assertAlmostEqual(out["pub"], 99_500_000_000)
        self.assertEqual(out["cash"], 10_000_000_000)
        self.assertEqual(out["cash_neto"], 8_000_000_000)
        self.assertAlmostEqual(out["ef"], 4.0)
        self.assertAlmostEqual(out["pv"], 46.25)
        self.assertTrue(any(k.startswith("__BRK_SIN_TICKER_") for k in out["w"].index))

    def test_cnbc_recalcula_valor_publico_con_cantidad_por_precio_de_mercado(self):
        filas = [
            ["", "Berkshire Market Capitalization:", "", "", "", 200_000_000_000, ""],
            ["TOTAL", "", "", "", "", None, None],
        ]
        esperado = 0
        total_valor_cnbc = 0
        for i in range(25):
            cantidad, precio = 1000 + i, 10 + i
            mercado = cantidad * precio
            valor_cnbc = mercado * (1.001 if i == 0 else 1.0)
            esperado += mercado
            total_valor_cnbc += valor_cnbc
            filas.append([f"Company {i}", f"T{i:02}", cantidad, "1.0%", precio, valor_cnbc, 100])
        tabla = pd.DataFrame(
            filas,
            columns=["Company", "Symbol", "Holdings", "Stake", "Mkt. price", "Value", "Pct of portfolio"],
        ).to_html(index=False)
        out = app.proc_brk([tabla], self.cuerpo(), self.balance())
        self.assertAlmostEqual(out["pub"], esperado)
        self.assertNotAlmostEqual(out["pub"], total_valor_cnbc)
        self.assertAlmostEqual(out["w"]["T00"], 1000 * 10 / 200_000_000_000 * 100)

    def test_capitalizacion_sin_unidad_no_toma_la_b_de_berkshire_como_billones(self):
        cuerpo = self.cuerpo().replace(
            "Berkshire Market Capitalization: $200 billion",
            "Berkshire Market Capitalization: $200,000,000,000\n"
            "Berkshire Cash as of November 1, 2026: $10 billion",
        )
        out = app.proc_brk([self.tabla()], cuerpo, self.balance())

        self.assertEqual(out["cap"], 200_000_000_000)
        self.assertAlmostEqual(out["ef"], 4)
        self.assertAlmostEqual(out["pv"], 46.25)

    def test_formatea_capitalizacion_en_mil_millones_legibles(self):
        self.assertEqual(
            app.fmt_mil_millones(1_245_800_902_047),
            "US$ 1,245.8 mil millones",
        )

    def test_efectivo_neto_no_cambia_por_texto_de_caja_de_cnbc(self):
        cuerpo = self.cuerpo().replace(
            "Excluding Rail Cash: $8 billion",
            "Excluding Rail Cash: $9 billion (Down 1.9% from Jun 30, 2026)",
        )
        out = app.proc_brk([self.tabla()], cuerpo, self.balance())
        self.assertEqual(out["cash_neto"], 8_000_000_000)
        self.assertEqual(out["cash"], 10_000_000_000)
        self.assertIsNone(out["cash_cambio"])
        self.assertIsNone(out["cash_neto_cambio"])

    def test_efectivo_neto_proviene_del_balance_y_no_de_cnbc(self):
        cuerpo = self.cuerpo().replace("Excluding Rail Cash: $8 billion\n", "")
        out = app.proc_brk([self.tabla()], cuerpo, self.balance())
        self.assertEqual(out["cash"], 10_000_000_000)
        self.assertEqual(out["cash_neto"], 8_000_000_000)
        self.assertEqual(out["fecha_efectivo"], "2026-09-30")
        self.assertEqual(out["balance"]["fuente"], self.balance()["fuente"])

    def test_rechaza_tabla_parcial_total_ausente_y_diferencia_material(self):
        incompleta = self.tabla().replace("<td>TOTAL</td>", "<td>SUMMARY</td>")
        with self.assertRaisesRegex(RuntimeError, "incompleta") as cm:
            app.proc_brk([incompleta], self.cuerpo(), self.balance())
        self.assertIn("TOTAL filas=0", str(cm.exception))

        parcial = self.tabla(posiciones=[["Apple Inc.", "AAPL", 98_000_000_000]])
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            app.proc_brk([parcial], self.cuerpo(), self.balance())

        sin_nombre = self.tabla(posiciones=[["", "AAPL", 99_500_000_000]])
        with self.assertRaisesRegex(RuntimeError, "sin nombre de posición"):
            app.proc_brk([sin_nombre], self.cuerpo(), self.balance())

        desajustada = self.tabla(total=90_000_000_000)
        with self.assertRaisesRegex(RuntimeError, r"diferencia=10\.56%"):
            app.proc_brk([desajustada], self.cuerpo(), self.balance())

        esquema_nuevo = self.tabla().replace("Symbol", "Ticker")
        with self.assertRaisesRegex(RuntimeError, "Ticker"):
            app.proc_brk([esquema_nuevo], self.cuerpo(), self.balance())

    def test_excluye_metadatos_que_cnbc_agrega_despues_de_total(self):
        tabla = self.tabla().replace(
            "</table>",
            '<tr><td></td><td>Berkshire Market Capitalization:</td><td>$200 billion</td></tr>'
            '<tr><td>Berkshire Cash as of November 1, 2026:</td><td></td><td></td></tr>'
            '<tr><td>$10 billion (Up 3% from prior quarter)</td><td></td><td></td></tr>'
            '<tr><td>Excluding Rail Cash:</td><td></td><td></td></tr>'
            '<tr><td>$8 billion</td><td></td><td></td></tr></table>',
        )
        out = app.proc_brk([tabla], self.cuerpo(), self.balance())

        self.assertAlmostEqual(out["dif_total"], 0.5)
        self.assertEqual(out["pub"], 99_500_000_000)
        self.assertEqual(out["lineas"], 3)

    def test_rechaza_tickers_duplicados_y_valores_negativos(self):
        duplicada = self.tabla(
            total=100,
            posiciones=[["Apple Inc.", "AAPL", 50], ["Other Apple", "AAPL", 49.5]],
        )
        with self.assertRaisesRegex(RuntimeError, "repetidos"):
            app.proc_brk([duplicada], self.cuerpo(), self.balance())

        negativa = self.tabla(
            total=100,
            posiciones=[["Apple Inc.", "AAPL", 101], ["Other Inc.", "MSFT", -1]],
        )
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            app.proc_brk([negativa], self.cuerpo(), self.balance())


class PosicionesJaponesasBrkTests(unittest.TestCase):
    TICKERS = list(app.BRK_JAPON_TICKERS)

    def registros(self):
        base = {
            "8058.T": ("Mitsubishi", 1000, 1, "2026-04-30"),
            "8001.T": ("Itochu", 1000, 1, "2026-02-27"),
            "8031.T": ("Mitsui", 1000, 1, "2026-06-24"),
            "8002.T": ("Marubeni", 1000, 1, "2026-06-25"),
            "8053.T": ("Sumitomo", 250, 4, "2026-05-12"),
            "8766.T": ("Tokyo Marine", 200, 15, "2026-04-13"),
        }
        return [
            {
                "ticker": ticker,
                "acciones": base[ticker][1],
                "factor_split": base[ticker][2],
                "fecha_cantidad": base[ticker][3],
                "aliases_cnbc": [base[ticker][0].lower()],
                "nombre": base[ticker][0],
                "url": "https://example.com/source",
            }
            for ticker in self.TICKERS
        ]

    def datos_brk(self):
        return {
            "w": pd.Series({ticker: 1.0 for ticker in self.TICKERS}),
            "cap": 1_000_000.0,
            "pub": 60_000.0,
            "pub_cnbc": 60_000.0,
            "cash": 100_000.0,
            "cash_neto": 80_000.0,
            "ef": 8.0,
            "pv": 86.0,
            "pv_cnbc": 86.0,
            "f13": "2025-09-30",
            "exc": [
                ("Mitsubishi Corporation", "2026-04-30"),
                ("ITOCHU Corporation", "2026-02-27"),
                ("Mitsui & Co., Ltd.", "2025-09-30"),
                ("Marubeni Corporation", "2026-05-01"),
                ("Sumitomo Corporation", "2026-05-12"),
                ("Tokyo Marine Holdings", "2026-03-23"),
            ],
            "tickers_cnbc": self.TICKERS.copy(),
        }

    def cotizaciones(self):
        return {
            "fecha": "2026-12-11",
            "fecha_fx": "2026-12-11",
            "fx": 150.0,
            "precios": {
                "8058.T": 1530.0,
                "8001.T": 1515.0,
                "8031.T": 1485.0,
                "8002.T": 1500.0,
                "8053.T": 1545.0,
                "8766.T": 505.0,
            },
        }

    def test_catalogo_contiene_las_seis_posiciones_y_fuentes_primarias(self):
        posiciones = app.cargar_posiciones_brk_japon()
        self.assertEqual({x["ticker"] for x in posiciones}, set(self.TICKERS))
        self.assertEqual(len(posiciones), 6)
        datos = {x["ticker"]: x for x in posiciones}
        self.assertEqual(datos["8053.T"]["factor_split"], 4)
        self.assertEqual(datos["8766.T"]["factor_split"], 15)
        self.assertEqual(datos["8001.T"]["factor_split"], 1)
        self.assertIn("no verificó independientemente", datos["8001.T"]["calidad_fuente"])
        self.assertIn("No es confirmación", datos["8766.T"]["calidad_fuente"])
        self.assertTrue(all(str(x["url"]).startswith("https://") for x in posiciones))

    def test_tickers_cnbc_tyo_se_normalizan_y_llegan_a_integracion_japonesa(self):
        parser = ProcesamientoBrkTests()
        posiciones_cnbc = [
            [registro["nombre"], f'{registro["ticker"][:4]}:TYO', 1_000_000]
            for registro in self.registros()
        ]
        tabla = parser.tabla(total=6_000_000, posiciones=posiciones_cnbc)
        datos = app.proc_brk([tabla], parser.cuerpo(), parser.balance())

        self.assertEqual(set(datos["tickers_cnbc"]), set(self.TICKERS))
        self.assertEqual(set(datos["w"].index) & set(self.TICKERS), set(self.TICKERS))
        integrado = app.integrar_posiciones_brk_japon(datos, self.registros(), self.cotizaciones())
        self.assertEqual(set(integrado["w"].index) & set(self.TICKERS), set(self.TICKERS))

    def test_descarta_cierre_de_tokio_si_la_rueda_aun_no_termino(self):
        fechas = pd.DatetimeIndex(["2026-12-15", "2026-12-16"]).tz_localize("Asia/Tokyo")
        datos = pd.concat({
            ticker: pd.DataFrame({"Close": [100.0, 200.0]}, index=fechas)
            for ticker in self.TICKERS
        }, axis=1)
        cambio = pd.DataFrame({"Close": [150.0, 151.0]}, index=fechas)
        yahoo = Mock()
        yahoo.download.side_effect = [datos, cambio]
        captura = DateTime(2026, 12, 15, 21, 45, tzinfo=app.AHORA.tzinfo)
        with patch.object(app, "_yf", return_value=yahoo), patch.object(app, "AHORA", captura):
            resultado = app.descargar_cotizaciones_brk_japon([{"ticker_yahoo": ticker} for ticker in self.TICKERS])
        self.assertEqual(resultado["fecha"], "2026-12-15")
        self.assertEqual(resultado["fecha_fx"], "2026-12-15")
        self.assertEqual(set(resultado["precios"].values()), {100.0})
        self.assertEqual(resultado["fx"], 150.0)


    def test_sustituye_con_cantidad_oficial_precio_y_fx_del_mismo_cierre(self):
        out = app.integrar_posiciones_brk_japon(self.datos_brk(), self.registros(), self.cotizaciones())
        self.assertAlmostEqual(out["w"]["8058.T"], 1.02)
        self.assertAlmostEqual(out["w"]["8001.T"], 1.01)
        self.assertAlmostEqual(out["w"]["8031.T"], 0.99)
        self.assertAlmostEqual(out["w"]["8053.T"], 1.03)
        self.assertEqual(out["japon_fecha"], out["japon_fecha_fx"])
        self.assertAlmostEqual(out["pub"], 60_600.0)
        self.assertAlmostEqual(out["ef"], 8.0)
        self.assertAlmostEqual(out["pv"], 85.94)
        self.assertEqual(out["japon_reemplazos"], 6)
        self.assertAlmostEqual(float(out["w"].sum()) + out["ef"] + out["pv"], 100.0)
        ajustadas = {x["ticker"]: x["acciones_ajustadas"] for x in out["japon"]}
        self.assertEqual(ajustadas["8053.T"], 1000)
        self.assertEqual(ajustadas["8766.T"], 3000)
        self.assertEqual(out["japon"][0]["fecha_precio"], "2026-12-11")

    def test_diferencia_mayor_a_cinco_por_ciento_conserva_cnbc_y_advierte(self):
        datos = self.datos_brk()
        cotizaciones = self.cotizaciones()
        cotizaciones["precios"]["8058.T"] = 1600.0
        out = app.integrar_posiciones_brk_japon(datos, self.registros(), cotizaciones)
        self.assertAlmostEqual(out["w"]["8058.T"], 1.0)
        self.assertTrue(any("8058.T" in alerta for alerta in out["japon_alertas"]))
        self.assertEqual(out["japon_reemplazos"], 5)

    def test_cantidad_oficial_anterior_a_cnbc_no_reemplaza(self):
        registros = self.registros()
        registros[0]["fecha_cantidad"] = "2026-04-29"
        out = app.integrar_posiciones_brk_japon(self.datos_brk(), registros, self.cotizaciones())
        self.assertAlmostEqual(out["w"]["8058.T"], 1.0)
        self.assertEqual(out["japon"][0]["decision"], "CNBC más reciente")
        self.assertEqual(out["japon_reemplazos"], 5)

    def test_falla_si_no_hay_efectivo_neto_para_el_residual(self):
        datos = self.datos_brk()
        datos.pop("cash_neto")
        with self.assertRaisesRegex(RuntimeError, "efectivo neto"):
            app.integrar_posiciones_brk_japon(datos, self.registros(), self.cotizaciones())

    def test_falla_si_cnbc_omite_o_duplica_un_ticker_japones(self):
        datos = self.datos_brk()
        datos["tickers_cnbc"].remove("8058.T")
        with self.assertRaisesRegex(RuntimeError, "exactamente una fila"):
            app.integrar_posiciones_brk_japon(datos, self.registros(), self.cotizaciones())
        datos = self.datos_brk()
        datos["tickers_cnbc"].append("8058.T")
        with self.assertRaisesRegex(RuntimeError, "duplicados"):
            app.integrar_posiciones_brk_japon(datos, self.registros(), self.cotizaciones())

    def test_falla_si_precio_y_tipo_de_cambio_no_comparten_fecha(self):
        cotizaciones = self.cotizaciones()
        cotizaciones["fecha_fx"] = "2026-12-10"
        with self.assertRaisesRegex(RuntimeError, "misma fecha"):
            app.integrar_posiciones_brk_japon(self.datos_brk(), self.registros(), cotizaciones)

    def test_usa_fecha_especifica_cnbc_de_cada_empresa(self):
        datos = self.datos_brk()
        fechas = {
            ticker: app._fecha_cnbc_japon(datos, posicion)
            for ticker, posicion in zip(self.TICKERS, self.registros())
        }
        self.assertEqual(fechas["8031.T"], "2025-09-30")
        self.assertEqual(fechas["8766.T"], "2026-03-23")
        self.assertEqual(fechas["8002.T"], "2026-05-01")



class ConsolidacionTests(unittest.TestCase):
    def fuentes(self, spy=None, qqq=None):
        spy = spy or {
            "w": pd.Series({"AAPL": 95.0, "BRK": 4.0}),
            "n": pd.Series({"AAPL": "Apple", "BRK": "Berkshire"}),
            "ef": 1.0,
            "raro": 0.0,
            "bruto": 100.0,
        }
        qqq = qqq or {
            "w": pd.Series({"MSFT": 99.0}),
            "n": pd.Series({"MSFT": "Microsoft"}),
            "ef": 1.0,
            "desconocido": 0.0,
            "bruto": 100.0,
        }
        brk = {
            "w": pd.Series({"KO": 70.0}),
            "n": pd.Series({"KO": "Coca-Cola"}),
            "ef": 10.0,
            "pv": 20.0,
        }
        return spy, qqq, brk

    def test_brecha_pequena_se_expone_sin_reescalar_y_brecha_material_falla(self):
        spy, qqq, brk = self.fuentes()
        spy["w"] = pd.Series({"AAPL": 99.6})
        spy["n"] = pd.Series({"AAPL": "Apple"})
        spy["ef"] = 0.0
        spy["bruto"] = 99.6

        data, _, gap = app.armar(spy, qqq, brk, [], "")
        self.assertEqual(data["s"][data["t"].index("AAPL")], 99.6)
        residual = data["t"].index("__SPY_NO_ASIGNADO")
        self.assertEqual(data["s"][residual], 0.4)
        self.assertAlmostEqual(gap["S"], 0.4)

        spy["w"] = pd.Series({"AAPL": 98.9})
        with self.assertRaisesRegex(RuntimeError, "faltan"):
            app.armar(spy, qqq, brk, [], "")

        spy["w"] = pd.Series({"AAPL": 101.0})
        with self.assertRaisesRegex(RuntimeError, "más de 100"):
            app.armar(spy, qqq, brk, [], "")

    def test_ajuste_neto_spy_negativo_se_incorpora_sin_reescalar(self):
        spy, qqq, brk = self.fuentes()
        spy["w"] = pd.Series({
            "AAPL": 100.0128,
            "__SPY_AJUSTE_NETO_NO_DESGLOSADO": -0.2686,
        })
        spy["n"] = pd.Series({
            "AAPL": "Apple",
            "__SPY_AJUSTE_NETO_NO_DESGLOSADO": "SPY · ajuste neto no desglosado",
        })
        spy["ef"] = 0.2558
        spy["bruto"] = 100.2686
        spy["ajuste_neto_no_desglosado"] = -0.2686

        data, _, gap = app.armar(spy, qqq, brk, [], "")
        ajuste = data["t"].index("__SPY_AJUSTE_NETO_NO_DESGLOSADO")
        self.assertAlmostEqual(data["s"][data["t"].index("AAPL")], 100.0128)
        self.assertAlmostEqual(data["s"][ajuste], -0.2686)
        self.assertAlmostEqual(sum(data["s"]) + data["cs"], 100.0)
        self.assertAlmostEqual(gap["ajuste_neto_S"], -0.2686)

    def test_reemplaza_brk_en_spy_sin_doble_conteo(self):
        spy, qqq, brk = self.fuentes()
        data, _, _ = app.armar(spy, qqq, brk, [], "")
        self.assertEqual(data["bs"], 4.0)
        self.assertNotIn("BRK", data["t"])

        asignacion_spy, asignacion_qqq, asignacion_brk = 60, 25, 15
        brk_total = asignacion_brk + asignacion_spy * data["bs"] / 100
        cierre = (
            asignacion_spy * (sum(data["s"]) + data["cs"]) / 100
            + asignacion_qqq * (sum(data["q"]) + data["cq"]) / 100
            + brk_total * (sum(data["b"]) + data["cb"] + data["bp"]) / 100
        )
        self.assertAlmostEqual(cierre, 100)

    def test_conserva_sufijos_de_tickers_y_cuenta_enlaces_no_empresas(self):
        self.assertEqual(app.canon("BABA.SW"), "BABA.SW")
        self.assertEqual(app.canon("7203.T"), "7203.T")
        self.assertEqual(app.canon("RDS/A"), "RDS/A")
        self.assertEqual(app.canon("BRK.B"), "BRK")
        spy, qqq, brk = self.fuentes()
        enlaces = [
            {"texto": "Negocio A", "href": "https://example.com/a"},
            {"texto": "Negocio A", "href": "https://example.com/a#about"},
            {"texto": "Negocio A", "href": "https://example.com/another"},
        ]
        _, listados, _ = app.armar(spy, qqq, brk, enlaces, "")
        self.assertEqual(len(listados), 2)
        self.assertEqual(app.contar_negocios(listados), 1)
        self.assertIn("nombre enlazado único, no por entidad legal", app.HTML_T)
        self.assertIn("__TITULO_PRIVADOS__", app.HTML_T)


class ResultadosBrkTests(unittest.TestCase):
    def texto(self, ganancias="10", antes_equity="30", antes_impuestos="32",
              impuestos="8", neto="24", atribuible="23", ingresos="100"):
        segmentos_actuales = ["10", "15", "20", "25", "5", "8", "17", ingresos]
        return "\n".join(
            [
                "CONSOLIDATED STATEMENTS OF EARNINGS",
                f"Total revenues {ingresos} 90 300 270",
                f"Investment gains {ganancias} 5 30 20",
                "Total costs and expenses 80 70 240 210",
                f"Earnings before income taxes and equity method earnings {antes_equity} 25 90 80",
                "Equity method earnings (losses) 2 1 4 2",
                f"Earnings before income taxes {antes_impuestos} 26 94 82",
                f"Income tax expense {impuestos} 6 24 20",
                f"Net earnings {neto} 20 70 62",
                "Earnings attributable to noncontrolling interests 1 1 3 2",
                f"Net earnings attributable to Berkshire shareholders {atribuible} 19 67 60",
                "CONSOLIDATED STATEMENTS OF COMPREHENSIVE INCOME",
                "Note 23. Revenues from contracts with customers",
                "Three months ended September 30, 2026",
                " ".join("$ " + value for value in segmentos_actuales),
                "Nine months ended September 30, 2026",
                "Three months ended September 30, 2025",
                "$ 9 $ 13 $ 18 $ 24 $ 4 $ 7 $ 15 $ 90",
                "Nine months ended September 30, 2025",
                "Note 24. Business segment data",
            ]
        )

    def texto_balance(self):
        return "\n".join([
            "CONSOLIDATED BALANCE SHEETS",
            "Assets",
            "Insurance and Other:",
            "Cash and cash equivalents * $ 36,034 $ 47,719",
            "Short-term investments in U.S. Treasury Bills ** $ 336,735 $ 321,434",
            "Railroad, Utilities and Energy:",
            "Cash and cash equivalents * $ 4,666 $ 4,158",
            "Liabilities",
            "Insurance and Other:",
            "Payable for purchases of U.S. Treasury Bills $ 20,489 $ 167",
            "CONSOLIDATED STATEMENTS OF EARNINGS",
            "Number of shares of common stock outstanding as of October 28, 2026:",
            "Class A 480,476 shares",
            "Class B 1,403,805,594 shares",
        ])

    def balance(self):
        return app.procesar_balance_brk(
            self.texto_balance(), 3, 2026,
            "https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf",
        )

    def test_balance_oficial_reconcilia_caja_treasury_bills_y_pagos_pendientes(self):
        balance = self.balance()
        self.assertEqual(balance["fecha"], "2026-09-30")
        self.assertEqual(balance["efectivo_insurance"], 36_034_000_000)
        self.assertEqual(balance["efectivo_rail"], 4_666_000_000)
        self.assertEqual(balance["tbills"], 336_735_000_000)
        self.assertEqual(balance["tbills_pendientes"], 20_489_000_000)
        self.assertEqual(balance["cash_bruto"], 377_435_000_000)
        self.assertEqual(balance["cash_neto"], 352_280_000_000)
        self.assertEqual(balance["fecha_acciones"], "2026-10-28")
        self.assertEqual(balance["acciones_clase_a"], 480_476)
        self.assertEqual(balance["acciones_clase_b"], 1_403_805_594)
        self.assertEqual(app.validar_balance_brk(balance), balance)

    def test_capitalizacion_cnbc_concilia_con_acciones_a_mas_b(self):
        balance = self.balance()
        with patch.object(app, "ult_cierre", return_value="2026-12-21"):
            control = app.controlar_capitalizacion_brk(
                balance, 866_610.0, 577.74,
                "2026-12-21", "2026-12-21", "2026-12-21",
                1_228_300_000_000,
            )
        self.assertEqual(control["estado"], "conciliado")
        self.assertEqual(control["fecha_acciones"], "2026-10-28")
        self.assertEqual(control["acciones_clase_a"], 480_476)
        self.assertEqual(control["acciones_clase_b"], 1_403_805_594)
        self.assertLess(control["diferencia_pct"], 0.5)

    def test_capitalizacion_rechaza_un_cierre_a_o_b_atrasado_y_un_cap_incompatible(self):
        balance = self.balance()
        with patch.object(app, "ult_cierre", return_value="2026-12-21"):
            with self.assertRaisesRegex(RuntimeError, "no coinciden"):
                app.controlar_capitalizacion_brk(
                    balance, 866_610, 577.74, "2026-12-18", "2026-12-21",
                    "2026-12-21", 1_228_300_000_000,
                )
            with self.assertRaisesRegex(RuntimeError, "no concilia"):
                app.controlar_capitalizacion_brk(
                    balance, 866_610, 577.74, "2026-12-21", "2026-12-21",
                    "2026-12-21", 1_100_000_000_000,
                )

    def test_parsea_y_reconcilia_el_trimestre_con_el_mismo_trimestre_anterior(self):
        resultado = app.procesar_resultados_brk(
            self.texto(), 3, 2026, "https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf"
        )

        self.assertEqual(resultado["periodo"], "Q3 2026")
        self.assertEqual(resultado["comparacion"], "Q3 2025")
        self.assertEqual(resultado["corte"], "2026-09-30")
        self.assertEqual([s["actual"] for s in resultado["segmentos"]], [10, 15, 20, 25, 5, 8, 17])
        self.assertEqual([s["anterior"] for s in resultado["segmentos"]], [9, 13, 18, 24, 4, 7, 15])
        self.assertEqual(resultado["actual"]["atribuible"], 23)
        self.assertEqual(resultado["operativo"], 20)
        self.assertTrue(resultado["puente_completo"])

    def test_conserva_el_ultimo_informe_brk_validado_si_falla_la_descarga(self):
        resultado = app.procesar_resultados_brk(
            self.texto(), 3, 2026, "https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf"
        )
        resultado["balance"] = self.balance()
        with tempfile.TemporaryDirectory() as directorio:
            with patch.object(app, "CACHE_DATOS", os.path.join(directorio, "cache.json")):
                app.guardar_cache({
                    "schema": 1, "D": {}, "meta": {}, "PX": {}, "BRK_FIN": resultado,
                    "fechas": "", "criterios": "", "salvedades": "", "comparativa": "",
                    "subs": "", "titulo_privados": "",
                })

                respaldo = app.resultados_brk_con_respaldo(TimeoutError("fuente no disponible"))

        self.assertEqual(respaldo["periodo"], "Q3 2026")
        self.assertEqual(respaldo["actualizacion_error"], "TimeoutError: fuente no disponible")

    def test_no_usa_como_respaldo_un_resultado_brk_que_no_reconcilia(self):
        resultado = app.procesar_resultados_brk(
            self.texto(), 3, 2026, "https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf"
        )
        resultado["balance"] = self.balance()
        resultado["actual"]["ingresos"] += 50
        with tempfile.TemporaryDirectory() as directorio:
            with patch.object(app, "CACHE_DATOS", os.path.join(directorio, "cache.json")):
                app.guardar_cache({
                    "schema": 1, "D": {}, "meta": {}, "PX": {}, "BRK_FIN": resultado,
                    "fechas": "", "criterios": "", "salvedades": "", "comparativa": "",
                    "subs": "", "titulo_privados": "",
                })

                respaldo = app.resultados_brk_con_respaldo(TimeoutError("fuente no disponible"))

        self.assertEqual(respaldo, {"err": "TimeoutError: fuente no disponible"})

    def test_limita_el_bloque_de_ingresos_aun_sin_tabla_acumulada_de_nueve_meses(self):
        texto = self.texto().replace("September 30", "March 31")
        texto = texto.replace("Nine months ended March 31, 2026\n", "")
        texto = texto.replace("Nine months ended March 31, 2025\n", "")
        resultado = app.procesar_resultados_brk(texto, 1, 2026, "fixture")

        self.assertEqual(resultado["periodo"], "Q1 2026")
        self.assertEqual(resultado["corte"], "2026-03-31")
        self.assertEqual(sum(s["actual"] for s in resultado["segmentos"]), 100)

    def test_rechaza_informe_incompleto_o_ingresos_por_segmento_no_reconciliados(self):
        texto = self.texto()
        with self.assertRaisesRegex(RuntimeError, "fila"):
            app.procesar_resultados_brk(
                texto.replace("Income tax expense 8 6 24 20\n", ""),
                3,
                2026,
                "fixture",
            )
        with self.assertRaisesRegex(RuntimeError, "segmentos contra ingresos"):
            app.procesar_resultados_brk(
                texto.replace("$ 17 $ 100", "$ 19 $ 100"),
                3,
                2026,
                "fixture",
            )
        with self.assertRaisesRegex(RuntimeError, "nota 23"):
            app.procesar_resultados_brk(
                texto.replace("Note 23. Revenues from contracts with customers", "Note 23 missing"),
                3,
                2026,
                "fixture",
            )

    def test_no_presenta_como_flujo_positivo_una_perdida_de_inversion(self):
        resultado = app.procesar_resultados_brk(
            self.texto(ganancias="(5)", antes_equity="15", antes_impuestos="17",
                       impuestos="8", neto="9", atribuible="8"),
            3,
            2026,
            "fixture",
        )

        self.assertFalse(resultado["puente_completo"])
        self.assertEqual(resultado["actual"]["ganancias_inversion"], -5)
        self.assertEqual(resultado["actual"]["neto"], 9)

    def test_no_admite_ingresos_negativos_de_segmentos_como_flujos(self):
        texto = self.texto(
            ingresos="80", antes_equity="10", antes_impuestos="12", impuestos="8",
            neto="4", atribuible="3",
        ).replace("$ 10 $ 15", "$ (10) $ 15")
        resultado = app.procesar_resultados_brk(texto, 3, 2026, "fixture")

        self.assertFalse(resultado["segmentos_no_negativos"])
        self.assertFalse(resultado["puente_completo"])
        self.assertEqual(resultado["segmentos"][0]["actual"], -10)

    def test_descubre_el_informe_mas_reciente_sin_ordenar_mal_anios_de_dos_digitos(self):
        respuestas = [
            type("Response", (), {"text": (
                '<a href="/qtrly/links3rdqtr99.html">1999</a>'
                '<a href="/qtrly/links3rdqtr25.html">2025</a>'
                '<a href="/qtrly/links2ndqtr26.html">Q2 2026</a>'
                '<a href="/qtrly/links3rdqtr26.html">Q3 2026</a>'
                '<a href="/qtrly/links1stqtr27.html">Q1 2027</a>'
            ), "content": b"", "url": "https://www.berkshirehathaway.com/reports.html",
                                  "raise_for_status": lambda self: None})(),
            type("Response", (), {"text": '<a href="1stqtr27.pdf">PDF</a>',
                                  "content": b"", "url": "https://www.berkshirehathaway.com/qtrly/links1stqtr27.html",
                                  "raise_for_status": lambda self: None})(),
            type("Response", (), {"text": "", "content": b"%PDF fixture",
                                  "url": "https://www.berkshirehathaway.com/qtrly/1stqtr27.pdf",
                                  "raise_for_status": lambda self: None})(),
        ]
        fake_reader = type("Reader", (), {"pages": []})()
        with patch.object(app.requests.Session, "get", side_effect=respuestas), \
                patch("pypdf.PdfReader", return_value=fake_reader), \
                patch.object(app, "procesar_resultados_brk", return_value={"periodo": "Q1 2027"}) as parsear, \
                patch.object(app, "procesar_balance_brk", return_value=self.balance()) as parsear_balance:
            resultado = app.bajar_resultados_brk()

        self.assertEqual(resultado["periodo"], "Q1 2027")
        self.assertEqual(resultado["balance"]["cash_neto"], self.balance()["cash_neto"])
        parsear_balance.assert_called_once()
        self.assertEqual(parsear.call_args.args[1:3], (1, 2027))
        self.assertEqual(parsear.call_args.args[3], "https://www.berkshirehathaway.com/qtrly/1stqtr27.pdf")

    def test_no_infiere_un_trimestre_si_falla_el_indice_oficial(self):
        solicitudes = []

        class Response:
            def __init__(self, url, status):
                self.url, self.status_code = url, status

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = app.requests.HTTPError(f"HTTP {self.status_code}")
                    error.response = self
                    raise error

        def get(url, **kwargs):
            solicitudes.append(url)
            return Response(url, 403)

        with patch.object(app.requests.Session, "get", side_effect=get):
            with self.assertRaisesRegex(RuntimeError, "no se pudo consultar el índice oficial"):
                app.bajar_resultados_brk()

        self.assertEqual(solicitudes, ["https://www.berkshirehathaway.com/reports.html"])


class SubsidiariasTests(unittest.TestCase):
    def test_navegador_respalda_http_403_y_exige_directorio_completo(self):
        enlaces = "".join(
            f'<a href="https://example.com/{i}">Negocio {i}</a>'
            for i in range(app.SUBS_MIN_ENLACES)
        )
        html = (
            "<html><head><title>LINKS TO BERKSHIRE HATHAWAY SUB. COMPANIES</title></head>"
            f"<body>{enlaces}</body></html>"
        )

        class Response:
            def __init__(self, status):
                self.status = status

        class Page:
            def __init__(self):
                self.url = app.URL_SUBS
                self.statuses = iter((403, 200))

            async def goto(self, *args, **kwargs):
                return Response(next(self.statuses))

            async def content(self):
                return html

            async def wait_for_timeout(self, _):
                pass

        class Context:
            async def new_page(self):
                return page

            async def close(self):
                pass

        class Browser:
            async def new_context(self, **_):
                return Context()

        page = Page()
        with patch.object(app, "descargar_subsidiarias", side_effect=RuntimeError("HTTP 403")):
            resultado = asyncio.run(app.subs_web(Browser()))

        self.assertEqual(len(resultado), app.SUBS_MIN_ENLACES)

    def test_descarga_reintenta_403_y_usa_el_host_oficial_con_www(self):
        enlaces = "".join(
            f'<a href="https://example.com/{i}">Negocio {i}</a>'
            for i in range(app.SUBS_MIN_ENLACES)
        )
        html = (
            "<html><head><title>LINKS TO BERKSHIRE HATHAWAY SUB. COMPANIES</title></head>"
            f"<body>{enlaces}</body></html>"
        )

        class Response:
            def __init__(self, status_code):
                self.status_code = status_code
                self.url = app.URL_SUBS
                self.text = html

            def raise_for_status(self):
                if self.status_code >= 400:
                    raise app.requests.HTTPError(f"HTTP {self.status_code}")

        with patch.object(app.requests, "get", side_effect=[Response(403), Response(200)]) as get, \
                patch.object(app.time, "sleep") as sleep:
            resultado = app.descargar_subsidiarias()

        self.assertEqual(len(resultado), app.SUBS_MIN_ENLACES)
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.args[0], "https://www.berkshirehathaway.com/subs/sublinks.html")
        sleep.assert_called_once_with(2)

    def test_acepta_el_directorio_oficial_y_cuenta_nombres_unicos(self):
        enlaces = "".join(
            f'<a href="https://example.com/{i}">Negocio {i // 2}</a>'
            for i in range(21)
        )
        html = (
            "<html><head><title>LINKS TO BERKSHIRE HATHAWAY SUB. COMPANIES</title></head>"
            f"<body>{enlaces}<a href='https://example.com/privacy'>Privacy Policy</a></body></html>"
        )

        resultado = app.extraer_subsidiarias(html)

        self.assertEqual(len(resultado), 21)
        self.assertEqual(app.contar_negocios([(x["texto"], x["href"]) for x in resultado]), 11)

    def test_rechaza_pagina_de_error_y_directorio_incompleto(self):
        error = '<title>GoDaddy</title><a href="https://godaddy.com">GoDaddy</a>'
        parcial = (
            "<title>LINKS TO BERKSHIRE HATHAWAY SUB. COMPANIES</title>"
            '<a href="https://supportx.sucuri.net/">open a support ticket</a>'
            '<a href="https://example.com/1">Negocio</a>'
            '<a href="https://godaddy.com/agreements/privacy">Privacy Policy</a></body></html>'
        )
        truncado = (
            "<title>LINKS TO BERKSHIRE HATHAWAY SUB. COMPANIES</title>"
            + "".join(f'<a href="https://example.com/{i}">Negocio {i}</a>' for i in range(21))
        )

        for html in (error, parcial, truncado):
            with self.subTest(html=html), self.assertRaisesRegex(RuntimeError, "directorio"):
                app.extraer_subsidiarias(html)


class CacheYRiesgoTests(unittest.TestCase):
    def test_directorio_reconstruye_primero_la_columna_izquierda_y_luego_la_derecha(self):
        enlaces = [
            {"texto": "Acme Brick Company", "href": "https://example.com/acme"},
            {"texto": "International Dairy Queen, Inc.", "href": "https://example.com/dq"},
            {"texto": "Alleghany Corporation", "href": "https://example.com/alleghany"},
            {"texto": "IPS", "href": "https://example.com/ips"},
            {"texto": "Bell Laboratories", "href": "https://example.com/bell"},
            {"texto": "Jazwares", "href": "https://example.com/jazwares"},
        ]
        ordenados = app.ordenar_subsidiarias_columnas(enlaces)
        self.assertEqual(
            [x["texto"] for x in ordenados],
            ["Acme Brick Company", "Alleghany Corporation", "Bell Laboratories",
             "International Dairy Queen, Inc.", "IPS", "Jazwares"],
        )
        # Las celdas sin hipervínculo se omiten en el directorio, pero no alteran
        # el orden alfabético de los enlaces que sí se conservan.
        con_celdas_sin_enlace = [
            {"texto": "Acme Brick Company", "href": "https://example.com/acme"},
            {"texto": "International Dairy Queen, Inc.", "href": "https://example.com/dq"},
            {"texto": "Alleghany Corporation", "href": "https://example.com/alleghany"},
            {"texto": "IMC International Metalworking Companies", "href": "https://example.com/imc"},
            {"texto": "IPS", "href": "https://example.com/ips"},
        ]
        ordenados = app.ordenar_subsidiarias_columnas(con_celdas_sin_enlace)
        self.assertEqual(
            [x["texto"] for x in ordenados],
            ["Acme Brick Company", "Alleghany Corporation",
             "IMC International Metalworking Companies",
             "International Dairy Queen, Inc.", "IPS"],
        )

    def test_orden_alfabetico_normaliza_acentos_sin_modificar_nombres(self):
        enlaces = [
            {"texto": "Zeta Holdings", "href": "https://example.com/z"},
            {"texto": "Élan Industries", "href": "https://example.com/e"},
            {"texto": "Acme Brick Company", "href": "https://example.com/a"},
            {"texto": "MármOn Group", "href": "https://example.com/m"},
        ]
        resultado = app.ordenar_subsidiarias_columnas(enlaces)
        self.assertEqual(
            [x["texto"] for x in resultado],
            ["Acme Brick Company", "Élan Industries", "MármOn Group", "Zeta Holdings"],
        )

    def test_ordena_alfabeticamente_directorio_ol_ya_numerado(self):
        lista = (
            '<li><a href="https://example.com/z">Zeta Holdings</a></li>'
            '<li><a href="https://example.com/a">Acme Brick Company</a></li>'
            '<li><a href="https://example.com/m">MármOn Group</a></li>'
        )
        resultado = app.normalizar_directorio_html(lista)
        self.assertLess(resultado.index("Acme Brick Company"), resultado.index("MármOn Group"))
        self.assertLess(resultado.index("MármOn Group"), resultado.index("Zeta Holdings"))

    def test_normaliza_destinos_canonicos_y_migra_http_a_https(self):
        lista = (
            '<li><a href="http://www.brick.com/">Acme Brick Company</a></li>'
            '<li><a href="http://www.berkshirehathawayenergyco.com/">Berkshire Hathaway Energy Company</a></li>'
            '<li><a href="http://www.larsonjuhl.com/">Larson-Juhl</a></li>'
            '<li><a href="http://www.gua-stl.com/">Gateway Underwriters Agency</a></li>'
            '<li><a href="http://www.netjets.com/">NetJets</a></li>'
        )
        resultado = app.normalizar_directorio_html(lista)
        self.assertIn('href="https://brick.com/"', resultado)
        self.assertIn('href="https://www.brkenergy.com/"', resultado)
        self.assertIn('href="https://www.larsonjuhl.com/en-US/"', resultado)
        self.assertIn('href="https://www.gua-stl.com/"', resultado)
        self.assertIn('href="https://www.netjets.com/en-us/"', resultado)
        self.assertNotIn('href="http://', resultado)

    def test_migra_directorio_de_cache_antiguo_a_ol_numerado(self):
        legado = (
            '<div>1. <a href="https://example.com/acme">Acme Brick Company</a></div>'
            '<div>2. <a href="https://example.com/dq">International Dairy Queen, Inc.</a></div>'
            '<div>3. <a href="https://example.com/alleghany">Alleghany Corporation</a></div>'
            '<div>4. <a href="https://example.com/ips">IPS</a></div>'
        )
        resultado = app.normalizar_directorio_html(legado)
        self.assertEqual(resultado.count("<li>"), 4)
        self.assertLess(resultado.index("Acme Brick Company"), resultado.index("Alleghany Corporation"))
        self.assertLess(resultado.index("Alleghany Corporation"), resultado.index("International Dairy Queen"))
        self.assertLess(resultado.index("International Dairy Queen"), resultado.index(">IPS<"))
        self.assertNotIn("<div>", resultado)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to verify logarithmic tick spacing")
    def test_escala_logaritmica_de_ganancias_usa_marcas_equiespaciadas(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function spxEscalaLogaritmica(")
        fin = source.index("\nfunction spxPrecioBacktest()", inicio)
        funcion = source[inicio:fin]
        script = (
            funcion
            + ";const e=spxEscalaLogaritmica([10,100,1000],7);"
            + "console.log(JSON.stringify(e));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        escala = json.loads(resultado.stdout)
        self.assertEqual(len(escala["tickvals"]), 7)
        self.assertLess(escala["range"][0], 1)
        self.assertGreater(escala["range"][1], 3)
        saltos = [math.log10(escala["tickvals"][i + 1]) - math.log10(escala["tickvals"][i]) for i in range(6)]
        for salto in saltos[1:]:
            self.assertAlmostEqual(salto, saltos[0], places=12)

    def test_convencion_numerica_usa_coma_miles_y_punto_decimal_en_todas_las_vistas(self):
        self.assertEqual(f"{1234567.89:,.2f}", "1,234,567.89")
        self.assertEqual(app.fmt_mil_millones(1_234_567_890_000), "US$ 1,234.6 mil millones")
        source = leer_fuente_actualizar()
        self.assertIn("new Intl.NumberFormat('en-US'", source)
        self.assertIn("name:'Precio'", source)
        self.assertIn("name:p.earningsMode==='past'?'Ganancia pasada':'Ganancia futura'", source)
        self.assertIn("name:'Venta ≤ '+spxSigned(p.sellThreshold,1)", source)
        self.assertIn("name:'Compra ≥ '+spxSigned(p.buyThreshold,1)", source)
        self.assertIn("name:'Brecha'", source)
        self.assertIn("uid:'ust-real'", source)
        self.assertIn('id="spxBuyThreshold"', source)
        self.assertIn('id="spxSellThreshold"', source)
        self.assertIn('id="spxSignalTenor"', source)
        self.assertNotIn('id="spxShowProjection"', source)
        self.assertIn('id="spxStatsWindow"', source)
        self.assertIn('id="spxStatsToggle"', source)
        self.assertIn("yaxis2:{type:'linear'", source)
        self.assertIn("title:{text:'Brecha y tasa'", source)
        self.assertIn("tickformat:',.0f'", source)
        self.assertIn("yaxis3:{visible:false", source)
        self.assertIn("yaxis5:{type:'linear',overlaying:'y',side:'right'", source)
        self.assertIn("yaxis:'y5'", source)
        self.assertIn("yaxis4:{type:'log',overlaying:'y',side:'right'", source)
        self.assertIn("uid:'rolling-bars'", source)
        self.assertIn("uid:'rolling-reference'", source)
        self.assertNotIn("uid:'rolling-current'", source)
        self.assertNotIn("uid:'rolling-threshold'", source)
        self.assertIn("daily_price_series", source)
        self.assertIn("let SPX_PRECIO_SEMANAL=null", source)
        self.assertIn("function spxSeriePrecioSemanal()", source)
        self.assertIn("function spxSerieVariacionSemanas(n)", source)
        self.assertIn("const prices=spxSeriePrecioSemanal().filter", source)
        self.assertIn("spxMaxSemanasVariacion()", source)
        self.assertIn("return Math.max(1,spxSeriePrecioSemanal().length-1);", source)
        self.assertIn("semanas.max=String(max)", source)
        self.assertNotIn("N cuenta ruedas de negociación", source)
        self.assertNotIn("spxNormalizarRuedasVariacion", source)
        self.assertIn("Cantidad de semanas para la variación del precio del índice S&P 500", source)
        self.assertNotIn("Cantidad de ruedas para la variación de SPY", source)
        self.assertIn("xaxis:'x2',yaxis:'y2',legendgroup:'tasa'", source)
        self.assertIn("xaxis2:{type:'date'", source)
        self.assertIn("overlaying:'y'", source)
        self.assertIn("const divisionesEje=Math.max(4,Math.min(6,Math.floor(altoGraficoEje/70)))", source)
        self.assertIn("nticks:divisionesEje", source)
        self.assertIn("spxEscalaLogaritmica(traces.filter(t=>t.yaxis", source)
        self.assertNotIn("dtick:2", source)
        self.assertIn("Los percentiles son estadísticos de observaciones reales", source)
        self.assertIn("const refs=[['p50','Mediana histórica de brecha',0.50,'#A2A2A0']]", source)
        self.assertNotIn("P10 histórico", source)
        self.assertNotIn("P90 histórico", source)
        self.assertIn("hovertemplate:'Brecha · %{x|%d/%m/%Y}: %{y:.1f}%", source)
        self.assertIn("peActual.toFixed(0)", source)
        self.assertNotIn("peActual.toFixed(1)", source)
        self.assertIn("hovertemplate:rateLabel+' · %{x|%d/%m/%Y}: %{y:.1f}%<extra></extra>'", source)
        self.assertIn("Proyección de Brecha · 12 meses", source)
        self.assertIn("Hipótesis: '+rateLabel+' constante en %{customdata[0]:.1f}%", source)
        self.assertIn("%{y:+.1f}%</b><br>Precio inicial: %{customdata[1]:,.0f} · final: %{customdata[2]:,.0f}", source)
        self.assertIn("zeroline:true", source)
        self.assertIn("yaxis:{type:'log'", source)
        self.assertIn("tickformat:',.0f'", source)
        self.assertIn("groupclick:'togglegroup'", source)
        self.assertIn("spxCrearSenalesCruce", source)
        self.assertIn("const brechaProjection=p.earningsMode==='forward'&&SPX_RANGE.to>=latest&&Number.isFinite(flatRate", source)
        self.assertNotIn("p.showProjection", source)
        self.assertIn("brecha_pp:Number(r.eps)/Number(r.price)*100-flatRate", source)
        self.assertIn("spxPrepararMercado('tbill3m',pricesBT)", source)
        self.assertNotIn('id="spxCheapPct"', source)
        self.assertNotIn('id="spxExpensivePct"', source)
        self.assertNotIn("percentil<=parametros.expensivePct", source)
        self.assertNotIn("evento.percentil<=venta", source)
        self.assertNotIn("const brechaProjection=Number.isFinite", source)
        self.assertIn("Las revisiones muestran los días calendario reales entre la fecha del informe anterior disponible y la última observación.", source)
        self.assertNotIn('id="spxLogToggle"', source)
        self.assertIn("ticksuffix:'%'", source)


    def test_fuentes_de_cartera_enlazan_documentacion_oficial_directa(self):
        source = leer_fuente_actualizar()
        self.assertIn("https://www.ssga.com/ch/fr/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy", source)
        self.assertIn("https://www.invesco.com/qqq-etf/en/about.html", source)
        self.assertIn("https://www.sec.gov/Archives/edgar/data/1067983/000119312526463399/0001193125-26-463399-index.html", source)
        self.assertIn("https://www.sec.gov/Archives/edgar/data/1067983/000119312526463399/60471.html", source)
        self.assertIn("ayudaFecha('BRK · acciones')", source)
        self.assertIn("ayudaFecha('BRK · acciones A/B')", source)
        self.assertIn("13F-HR SEC:", source)

    def test_actualizar_fila_ganancias_limpia_fila_legacy_y_conserva_una_sola_vigente(self):
        payload = {
            "fechas": (
                "<tr><td>S&amp;P 500 · FactSet</td><td>01/12/2026</td><td>Informe</td></tr>"
                "<tr><td>S&amp;P 500 · Ganancias esperadas</td><td>01/12/2026</td>"
                "<td>Ganancia esperada a doce meses; Brecha experimental y UST1Y DGS1 emparejadas por fecha efectiva</td></tr>"
                "<tr><td>SPY · State Street</td><td>10/12/2026</td><td>Fuente oficial</td></tr>"
            ),
            "SPX": {
                "latest": "10/12/2026",
                "updated": "12/12/2026",
                "valuation_returns": {"from": "1990-01", "to": "2026-10"},
            },
        }

        app.actualizar_fila_fecha_sp500(payload)

        self.assertEqual(payload["fechas"].count("S&amp;P 500 · Ganancias esperadas"), 1)
        self.assertIn("Brecha experimental con DTB3, convertida a rendimiento equivalente de inversión y emparejada por fecha efectiva", payload["fechas"])
        self.assertNotIn("UST1Y", payload["fechas"])
        self.assertNotIn("DGS1", payload["fechas"])
        self.assertNotIn("DGS5", payload["fechas"])
        self.assertNotIn("DGS10", payload["fechas"])
        self.assertNotIn("S&amp;P 500 · FactSet", payload["fechas"])
        self.assertIn("SPY · State Street", payload["fechas"])
        self.assertIn("S&amp;P 500 · valuación y retorno del precio", payload["fechas"])

    def test_documento_tiene_idioma_y_metadatos_sociales(self):
        documento = app.pagina("<main>Finanzas</main>")
        self.assertIn('<html lang="es-AR">', documento)
        self.assertIn('name="viewport"', documento)
        self.assertIn('property="og:title"', documento)
        self.assertIn('property="og:description"', documento)
        self.assertIn('property="og:url"', documento)

    def test_extrae_datos_de_la_pagina_publicada_para_iniciar_el_cache(self):
        payload = app.extraer_cache_pagina()
        # El payload publicado debe prevalecer sobre cualquier parser de datos embebidos en HTML.
        self.assertIn("CITAS_BUFFETT", payload)
        self.assertIn("AYUDA_FUENTES", payload)

        self.assertEqual(payload["schema"], 1)
        self.assertIn("consulta", payload["meta"])
        self.assertGreater(len(payload["D"]["t"]), 0)
        self.assertEqual(len(payload["D"]["t"]), len(payload["D"]["s"]))
        self.assertIn("<tr>", payload["fechas"])
        self.assertTrue(payload["subs"])

    def test_generacion_desde_cache_no_requiere_consultar_fuentes(self):
        # Trabaja sobre una copia: las pruebas no deben modificar docs/.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        copia = shutil.copy(app.CACHE_DATOS, tmp.name)
        parche = patch.object(app, "CACHE_DATOS", copia)
        parche.start()
        self.addCleanup(parche.stop)
        payload = app.extraer_cache_pagina()
        payload["meta"]["consulta"] = "30/12/26 08:48 (hora de Buenos Aires)"
        payload["fechas"] = (
            "<table>"
            "<tr><td>SPY · State Street</td><td>29/12/26 · 1 d</td><td>Posiciones</td></tr>"
            "<tr><td>BRK · acciones A/B</td><td>28/10/2026</td><td>Acciones del último 10-Q</td></tr>"
            "</table>"
        )
        with patch.object(app, "EN_COLAB", True):
            html = app.renderizar_payload(payload)
        inline = html.split("window.__IR_INLINE_PAYLOAD=", 1)[1].split(";</script>", 1)[0]
        publicado = app.json.loads(inline)

        self.assertEqual(publicado["meta"]["consulta"], "30/12/2026 08:48 (hora de Buenos Aires)")
        self.assertIn("29/12/2026", publicado["fechas"])
        self.assertIn("28/10/2026", publicado["fechas"])
        self.assertIsNone(app.re.search(r"(?<!\d)\d{2}/\d{2}/\d{2}(?!\d)", publicado["fechas"]))
        self.assertIn("Volatilidad negativa anual", html)
        self.assertNotIn("['Volatilidad anual','vol'", html)
        self.assertIn("const D=payload.D", html)
        self.assertIn("ultima_publicacion.json?v=", html)
        self.assertNotIn("__DATA__", html)
        self.assertNotIn("__PX__", html)
        self.assertIn("Reintentar carga", html)
        self.assertIn('<ol class="sb">', html)
        self.assertIn("<li><a href=", html)
        self.assertNotIn("The Deflated Sharpe Ratio", html)
        self.assertNotIn("Referencia metodológica", html)
        self.assertIn("Igual", html)
        self.assertIn("AYUDA_PANTALLAS", html)
        self.assertIn("Fuentes y fechas", html)
        self.assertIn("no constituye asesoramiento financiero", html)
        self.assertIn("function renderTreemapConsolidado(grupos,total,detalleOrigen,etiquetaNivel='Sector')", html)
        self.assertIn("const filasArea=gruposSector.map(g=>({sector:g.sector,etiqueta:nombres[g.sector]||g.sector", html)
        self.assertIn("renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Sectores')", html)
        self.assertIn("renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Industrias')", html)
        self.assertIn("renderTreemapConsolidado(filasArea,totalIndustria,g=>g.info,'Empresas')", html)
        self.assertIn("renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Industrias')", html)
        self.assertIn("Tecnología de la información", html)
        self.assertIn("Servicios de comunicación", html)
        self.assertIn("type:'treemap'", html)
        self.assertIn("%{percentRoot:.1%}", html)
        self.assertNotIn("Aportes por origen:", html)
        self.assertIn("clasesSector.join(' + ')", html)
        self.assertIn("gruposIndustria.length===1?'industria':'industrias'", html)
        self.assertIn("slice.style.opacity=i===p.pointNumber?'1':'.22'", html)
        self.assertIn('id="g2" role="img"', html)
        self.assertIn("renderBarrasPonderacion(visibles,scopeTotal)", html)
        self.assertNotIn("weightTable", html)
        self.assertIn("barmode:'stack'", html)
        self.assertIn("textposition:'outside'", html)
        self.assertNotIn("Aportes: '+detalleOrigen", html)
        self.assertNotIn("State Street Global Advisors',Q:'QQQ", html)
        self.assertNotIn("Activos: '+g.activos.join", html)
        self.assertNotIn("clasesSector.push('Otros')", html)
        self.assertIn("if(r.sector==='No aplica')return;", html)
        self.assertIn("'Otros':token('--gray-mid')", html)
        # La bienvenida debe estar dentro de #w para activar su overlay y animación.
        self.assertLess(html.index('<div id="w" class="app-preparing">'), html.index('<div class="fin-splash"'))
        self.assertIn("#w .fin-splash{position:fixed", html)
        with patch.object(app, "guardar_cache"):  # la prueba no debe sobrescribir archivos versionados
            html_cache = app.construir_desde_cache()
        self.assertIn("NYSE: feriados y cierres anticipados", html_cache)
        self.assertIn("Yahoo Finance", html_cache)
        self.assertIn("BRK · acciones A/B", html_cache)
        self.assertNotIn("Precios de la comparativa", html_cache)

    def test_payload_externo_se_verifica_y_reemplaza_al_html_embebido(self):
        payload = app.leer_cache()
        with tempfile.TemporaryDirectory() as directorio:
            ruta = os.path.join(directorio, "ultima_publicacion.json")
            with patch.object(app, "CACHE_DATOS", ruta):
                html = app.renderizar_payload(payload)
                self.assertFalse(os.path.exists(ruta))  # el render de pruebas no altera el caché canónico
                html = app.renderizar_payload(payload, guardar_publico=True)
                with open(ruta, encoding="utf-8") as archivo:
                    raw = archivo.read()
                import hashlib
                digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
                externo = json.loads(raw)
                ruta_gzip = os.path.join(directorio, "ultima_publicacion.json.gz")
                with open(ruta_gzip, "rb") as archivo_gzip:
                    raw_gzip = archivo_gzip.read()
                import gzip
                self.assertEqual(gzip.decompress(raw_gzip).decode("utf-8"), raw)
                self.assertLess(len(raw_gzip), len(raw.encode("utf-8")) * 0.5)
                ruta_citas = os.path.join(directorio, "buffett_citas.json")
                with open(ruta_citas, encoding="utf-8") as archivo_citas:
                    raw_citas = archivo_citas.read()
                citas_externas = json.loads(raw_citas)
                digest_citas = hashlib.sha256(raw_citas.encode("utf-8")).hexdigest()

        self.assertIn(f"const PAYLOAD_SHA256='{digest}'", html)
        self.assertIn(f"const CITAS_SHA256='{digest_citas}'", html)
        self.assertIn(f"buffett_citas.json?v={digest_citas}", html)
        self.assertEqual(citas_externas, externo["CITAS_BUFFETT"])
        self.assertIn(f"ultima_publicacion.json?v={digest}", html)
        self.assertIn("crypto.subtle.digest('SHA-256'", html)
        self.assertIn("const PAYLOAD_GZIP_URL='/InversionRacional/ultima_publicacion.json.gz?v=", html)
        self.assertIn("new DecompressionStream('gzip')", html)
        self.assertIn("const bytes=await obtenerPayloadBytes()", html)
        self.assertIn("fetch(PAYLOAD_URL,{credentials:'same-origin'})", html)
        self.assertIn("credentials:'same-origin'", html)
        self.assertIn("new TextDecoder('utf-8')", html)
        self.assertIn("Reintentar carga", html)
        self.assertIn("Ingresás en unos segundos", html)
        self.assertNotIn("Ingresando automáticamente al terminar la lectura", html)
        self.assertEqual(externo["D"], payload["D"])
        self.assertEqual(externo["PX"], payload["PX"])
        self.assertTrue(externo["AYUDA_FUENTES"])
        self.assertTrue(externo["CITAS_BUFFETT"])
        self.assertLess(len(html.encode("utf-8")), 500_000, "El shell HTML debe conservar el payload fuera del documento.")
        self.assertNotIn("__PAYLOAD_SHA256__", html)

    def test_render_colab_incrusta_payload_y_no_depende_de_pages(self):
        payload = app.leer_cache()
        with tempfile.TemporaryDirectory() as directorio:
            ruta = os.path.join(directorio, "ultima_publicacion.json")
            with patch.object(app, "EN_COLAB", True), patch.object(app, "CACHE_DATOS", ruta):
                html = app.renderizar_payload(payload, guardar_publico=True)

        self.assertIn("window.__IR_INLINE_PAYLOAD=", html)
        self.assertIn("const D=payload.D", html)
        self.assertIn("fetch(PAYLOAD_URL,{credentials:'same-origin'})", html)
        self.assertFalse(os.path.exists(ruta))
        match = re.search(r"<script>window\.__IR_INLINE_PAYLOAD=(\{.*?\});</script>", html, re.S)
        self.assertIsNotNone(match)
        inline = json.loads(match.group(1))
        self.assertEqual(inline["D"], payload["D"])
        self.assertEqual(inline["PX"], payload["PX"])
        self.assertEqual(inline["CITAS_BUFFETT"], app.leer_citas_buffett())

    def test_javascript_de_la_pagina_generada_compila_completo(self):
        payload = app.leer_cache()
        html = app.renderizar_payload(payload)
        scripts = re.findall(r"<script>([\s\S]*?)</script>", html)
        self.assertTrue(scripts, "La página debe contener el JavaScript de inicialización")
        script = scripts[-1]
        runner = (
            "const vm=require('vm');let source='';process.stdin.setEncoding('utf8');"
            "process.stdin.on('data',chunk=>source+=chunk);"
            "process.stdin.on('end',()=>new vm.Script(source,{filename:'generated-page.js'}));"
        )
        resultado = subprocess.run(
            ["node", "-e", runner], input=script, encoding="utf-8", capture_output=True
        )
        self.assertEqual(
            resultado.returncode, 0,
            "El JavaScript generado no compila en Node.\nSTDERR:\n" + resultado.stderr + "\nSTDOUT:\n" + resultado.stdout
        )


    def test_indice_neto_aplica_retencion_solo_a_distribuciones(self):
        fechas = pd.date_range("2024-01-01", periods=3, freq="D")
        cierre = pd.Series([100.0, 110.0, 120.0], index=fechas)
        sin_distribuciones = pd.Series([0.0, 0.0, 0.0], index=fechas)
        brk = app.indice_retorno_total_neto(cierre, sin_distribuciones)
        np.testing.assert_allclose(brk.to_numpy(), cierre.to_numpy(), rtol=0, atol=1e-12)

        distribuciones = pd.Series([0.0, 10.0, 0.0], index=fechas)
        neto = app.indice_retorno_total_neto(cierre, distribuciones)
        self.assertAlmostEqual(neto.iloc[1], 116.5, places=10)
        self.assertAlmostEqual(neto.iloc[2], 116.5 * 120.0 / 110.0, places=10)


    def test_resultados_brk_renderiza_con_datos_validados_sin_error_de_inicializacion(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function renderBrkFinanzas(){")
        fin = source.index("\nlet SPX_RANGE", inicio)
        funcion = source[inicio:fin]
        self.assertIn("const variacionPorcentualBrk=", funcion)
        self.assertNotIn("fmtPct(", funcion)
        self.assertLess(funcion.index("const margenActual"), funcion.index("BF.periodo+"))
        self.assertNotIn("operativoAnterior", funcion)
        datos = json.dumps(app.leer_cache()["BRK_FIN"], ensure_ascii=False)
        script = (
            "const BF=" + datos + ";"
            "const elementos={"
            "brkFinNote:{textContent:'',classList:{remove(){},add(){}},appendChild(){}},"
            "brkFinSub:{textContent:'',children:[],appendChild(n){this.children.push(n);this.textContent+=typeof n==='string'?n:(n.textContent||'');}},brkFlow:{clientHeight:520,innerHTML:''}};"
            "const $=id=>elementos[id];"
            "const window={innerWidth:1280,innerHeight:800};"
            "const document={createElement(){return {};},createTextNode(text){return text;}};"
            "const cfg={},L0={};"
            "const fmtN=(v,d=0)=>Number(v).toFixed(d);"
            "let llamadas=0,etiquetas=[],datosNodos=[];const Plotly={purge(){},react(id,trazas){"
            "if(id!=='brkFlow'||trazas[0].type!=='sankey')throw new Error('Sankey no generado');"
            "etiquetas=trazas[0].node.label;datosNodos=trazas[0].node.customdata;llamadas++;}};"
            + funcion
            + "renderBrkFinanzas();"
            "if(llamadas!==1||!elementos.brkFinSub.textContent.includes(BF.periodo))"
            "throw new Error('La vista de Berkshire no se completó');"
            "if(!datosNodos.some(x=>String(x[1]).includes('+14%')))throw new Error('No se calcularon las variaciones en customdata');if(datosNodos.some(x=>x.length!==2))throw new Error('El tooltip debe conservar solo nombre y variación interanual');if(!etiquetas.some(x=>x.startsWith('Seguros corporativos y otros · ')))throw new Error('Falta el nombre completo y la variación del segmento');"
            "const delta=elementos.brkFinSub.children.find(x=>x&&x.className&&x.className.indexOf('brk-delta-')===0);"
            "const variacion=(BF.actual.ingresos-BF.actual.gastos)/BF.actual.ingresos*100-(BF.anterior.ingresos-BF.anterior.gastos)/BF.anterior.ingresos*100;"
            "if(!delta||delta.className!==(variacion<0?'brk-delta-neg':variacion>0?'brk-delta-pos':'brk-delta-neutral'))throw new Error('No se coloreó el delta del margen operativo');"
            "if(!delta.textContent.endsWith('%)')||delta.textContent.includes('pp'))throw new Error('El delta del margen debe expresarse como porcentaje');if(/\\d+\\.\\d+%/.test(elementos.brkFinSub.textContent)||/\\d+\\.\\d+%/.test(delta.textContent))throw new Error('El margen y su diferencial deben mostrarse sin decimales');"
            "if(!elementos.brkFinNote.textContent.startsWith('Variación porcentual interanual.'))throw new Error('Falta aclarar la base interanual');"
        )
        subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)


    def test_metric_opt_admite_reglas_diarias_mensuales_y_sin_rebalanceo(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricOpt(weights,returns,dias,first,planOverride){")
        fin = source.index("\nfunction fronteraEficiente", inicio)
        funcion = source[inicio:fin]
        script = (
            "const C={fee:.1815},MO=[1,1,2],YM=[24300,24300,24301],WK=[1,1,2];"
            + funcion
            + "\nconst r=[[.10,.10],[0,0]],d=365.25;"
            + "const none=metricOpt([.5,.5],r,d,0,{kind:'none'});"
            + "const monthly=metricOpt([.5,.5],r,d,0,{kind:'months',months:1});"
            + "const daily=metricOpt([.5,.5],r,d,0,{kind:'daily'});"
            + "console.log(JSON.stringify({none:none.cagr,monthly:monthly.cagr,daily:daily.cagr}));"
        )
        resultado = subprocess.run(
            ["node", "-e", script], capture_output=True, text=True, check=True
        )
        valores = json.loads(resultado.stdout)
        self.assertGreater(valores["none"], valores["monthly"])
        self.assertGreater(valores["monthly"], valores["daily"])

    def test_optimizacion_usa_desviacion_negativa_y_no_volatilidad_total(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricOpt(weights,returns,dias,first,planOverride){")
        fin = source.index("\nfunction fronteraEficiente", inicio)
        funcion = source[inicio:fin]
        script = (
            funcion
            + "\nconst m=metricOpt([1],[[0.10,-0.10,0.05,-0.05]],365.25);"
            + "console.log(JSON.stringify(m));"
        )
        resultado = subprocess.run(
            ["node", "-e", script], capture_output=True, text=True, check=True
        )
        metrica = json.loads(resultado.stdout)
        esperado = math.sqrt((0.10 ** 2 + 0.05 ** 2) / 4 * 4)
        self.assertTrue(math.isclose(metrica["downsideVol"], esperado, rel_tol=1e-12))
        self.assertTrue(math.isclose(
            metrica["score"], metrica["cagr"] / esperado, rel_tol=1e-12
        ))
        self.assertNotIn("vol:", funcion)

    def test_friccion_se_aplica_a_compras_y_ventas_y_afecta_el_optimo(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricOpt(weights,returns,dias,first,planOverride){")
        fin = source.index("\nfunction fronteraEficiente", inicio)
        metric = source[inicio:fin]
        script = (
            "let C={fee:0},MO=[1,1,2],YM=[24300,24300,24301],WK=[1,1,2];"
            + metric
            + "\nconst r=[[.10,.10],[0,0]],d=365.25;"
            + "const sin=metricOpt([.5,.5],r,d,0,{kind:'daily'});"
            + "const sinRebalanceo=metricOpt([.5,.5],r,d,0,{kind:'none'});"
            + "C.fee=5;"
            + "const alta=metricOpt([.5,.5],r,d,0,{kind:'daily'});"
            + "const sinRebalanceoAlta=metricOpt([.5,.5],r,d,0,{kind:'none'});"
            + "console.log(JSON.stringify({sin:sin,alta:alta,sinRebalanceo:sinRebalanceo,sinRebalanceoAlta:sinRebalanceoAlta}));"
        )
        resultado = subprocess.run(
            ["node", "-e", script], capture_output=True, text=True, check=True
        )
        valores = json.loads(resultado.stdout)
        self.assertLess(valores["alta"]["cagr"], valores["sin"]["cagr"])
        self.assertGreater(valores["alta"]["transactionCostInitialPct"], 0)
        self.assertGreater(valores["alta"]["grossTradedInitial"], 0)
        self.assertEqual(valores["sinRebalanceoAlta"]["transactionCostInitialPct"], 0)
        self.assertTrue(math.isclose(
            valores["sinRebalanceoAlta"]["cagr"],
            valores["sinRebalanceo"]["cagr"],
            rel_tol=1e-12,
        ))


    def test_nube_y_frontera_factible_se_ordenan_por_volatilidad_negativa(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricOpt(weights,returns,dias,first,planOverride){")
        fin = source.index("\nfunction fronteraEficiente", inicio)
        metric = source[inicio:fin]
        inicio_f = source.index("function fronteraEficiente(points){")
        fin_f = source.index("\nfunction markowitz", inicio_f)
        frontier_fn = source[inicio_f:fin_f]
        script = (
            metric + "\n" + frontier_fn
            + "\nconst m=metricOpt([1],[[0.10,-0.10,0.05,-0.05]],365.25);"
            + "const f=fronteraEficiente(["
            + "{name:'A',downsideVol:.10,cagr:.08,vol:.60},"
            + "{name:'B',downsideVol:.20,cagr:.20,vol:.10},"
            + "{name:'C',downsideVol:.15,cagr:.07,vol:.01},"
            + "{name:'D',downsideVol:.25,cagr:.18,vol:.01},"
            + "{name:'E',downsideVol:.30,cagr:.25,vol:.90}"
            + "]);"
            + "console.log(JSON.stringify({downsideVol:m.downsideVol,score:m.score,frontier:f.map(p=>p.name)}));"
        )
        resultado = subprocess.run(
            ["node", "-e", script], capture_output=True, text=True, check=True
        )
        calculo = json.loads(resultado.stdout)
        self.assertTrue(math.isclose(calculo["downsideVol"], math.sqrt(.0125), rel_tol=1e-12))
        self.assertEqual(calculo["frontier"], ["A", "B", "E"])

        markowitz = source[source.index("function markowitz(a,b,keysOverride){"):source.index("function drawMarkowitz", source.index("function markowitz(a,b,keysOverride){"))]
        draw = source[source.index("function drawMarkowitz(a,b){"):source.index("function initC", source.index("function drawMarkowitz(a,b){"))]
        self.assertIn("markowitzAmplio(keys,returns,first,days,n)", markowitz)
        self.assertIn("for(const plan of OPT_REBALANCE_PLANS)", markowitz)
        self.assertIn("metricOpt(w,returns,days,first,plan)", markowitz)
        self.assertIn("searchMethod:'multi-start'", markowitz)
        self.assertNotIn("result.basePoints.map", draw)
        self.assertNotIn("result.frontier.map", draw)
        self.assertNotIn("Arrastrá la línea vertical", draw)
        self.assertNotIn("Rebalanceo:", draw)

    def test_arrastre_del_corte_ajusta_entrenamiento_en_pasos_de_diez(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function porcentajeEntrenamientoDesdeCorte(")
        fin = source.index("function calcularOptimo", inicio)
        funcion = source[inicio:fin]
        script = (
            "const C={trainPct:70},idx=(x)=>[Number(x),Number(x)];"
            + funcion
            + ";console.log(JSON.stringify([0,10,19,31,49,70,91,100].map(x=>porcentajeEntrenamientoDesdeCorte(x,0,100))));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [10,10,20,30,50,70,90,90])
        self.assertIn("editable:true", source)
        self.assertIn("edits:{shapePosition:true,axisTitleText:false}", source)

    def test_optimo_separa_entrenamiento_y_validacion_con_ventanas_adaptativas(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function resultadoOptimizacion(){")
        fin = source.index("\nfunction serieCombinada", inicio)
        funciones = source[inicio:fin]
        script = (
            "const N=3651,TS=Array.from({length:N},(_,i)=>i*86400000);"
            "const OPT_BASE=['SPY','QQQ','BRK-A'],C={x:'',trainPct:70};"
            "const ser=k=>({s:k==='QQQ'?30:0});let llamados=[];"
            "const universoOptimizacion=(a,b)=>({keys:OPT_BASE,excluded:[],broad:false});"
            "const markowitz=(a,b,keys)=>{llamados.push([a,b]);return {keys:keys,best:{weights:[.4,.3,.3]}};};"
            "const cache={};"
            + funciones
            + "\nconst amplio=calcularOptimo(0,N-1);"
            + "const tres=calcularOptimo(N-1096,N-1);"
            + "const cinco=calcularOptimo(N-1826,N-1);"
            + "const uno=calcularOptimo(N-366,N-1);C.trainPct=0;const cero=calcularOptimo(N-366,N-1);"
            + "console.log(JSON.stringify({llamados:llamados.length,amplio:amplio.short,"
            + "tres:tres.short,tresCorto:tres.shortSample,cinco:cinco.short,"
            + "uno:uno.short,unoInSample:uno.inSample,tresInSample:tres.inSample,"
            + "cero:cero.short,"
            + "train:tres.trainDays,test:tres.testDays,"
            + "validationFirst:tres.validationFirst,validationLast:tres.validationLast}));"
        )
        resultado = subprocess.run(
            ["node", "-e", script], capture_output=True, encoding="utf-8", check=True
        )
        ventana = json.loads(resultado.stdout)
        self.assertFalse(ventana["amplio"])
        self.assertFalse(ventana["tres"])
        self.assertTrue(ventana["tresCorto"])
        self.assertFalse(ventana["cinco"])
        self.assertFalse(ventana["uno"])
        self.assertTrue(ventana["unoInSample"])
        self.assertFalse(ventana["tresInSample"])
        self.assertEqual(ventana["llamados"], 4)
        self.assertTrue(ventana["cero"])
        self.assertGreaterEqual(ventana["train"], 2 * 365)
        self.assertGreaterEqual(ventana["test"], 0.5 * 365)
        self.assertIn("markowitz(window.first,window.trainLast,keys)", funciones)
        self.assertIn("if(trainPct===0)return null", funciones)
        self.assertIn("short:false", funciones)
        self.assertIn("validationFirst:window.inSample?window.first:window.trainLast", funciones)
        self.assertIn("En ventanas demasiado cortas, se optimiza y evalúa sobre el rango completo.", source)
        self.assertIn("No se bloquean series ni se presenta una prueba fuera de muestra ficticia.", source)
        self.assertIn("trainLast:inSample?last:corteSolicitado", source)
        self.assertIn("if(Number(C.trainPct)===0)", funciones)
        optimo = source[source.index("function resultadoOptimizacion(){"):source.index("function serieCombinada", source.index("function resultadoOptimizacion(){"))]
        self.assertIn("if(Number(C.trainPct)===0)", optimo)
        self.assertIn("font-size:11.5px", source[source.index("#w #p6 .spx-date-controls label"):source.index("@media(max-height:730px)", source.index("#w #p6 .spx-date-controls label"))])
        self.assertIn("font:650 10.5px/1.1", source)
        self.assertIn("en un gráfico conjunto con escalas independientes", source)
        self.assertIn("domain:[0,0.88]", source)
        self.assertIn("margin:{l:36,r:136,t:18,b:30}", source)

    def test_porcentaje_entrenamiento_modula_el_corte_sin_cambiar_el_rango(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function ventanaOptimizacion(a,b,series){")
        fin = source.index("\nfunction calcularOptimo", inicio)
        funcion = source[inicio:fin]
        script = (
            "const TS=Array.from({length:2001},(_,i)=>i*86400000);"
            "const C={trainPct:70};const N=TS.length;"
            "const series=[{s:0},{s:0},{s:0}];"
            + funcion
            + "\nconst set=p=>{C.trainPct=p;const r=ventanaOptimizacion(0,2000,series);return Math.round((r.trainLast-r.first)/(r.last-r.first)*100);};"
            + "console.log(JSON.stringify([set(70),set(80),set(60)]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [70, 80, 60])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test comparison date ranges")
    def test_formato_tramo_comparativa_muestra_fechas_y_anios_sin_ruedas(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function formatoTramoComparativa(desde,hasta){")
        fin = source.index("function fm(", inicio)
        funcion = source[inicio:fin]
        script = (
            "const inicio=Date.UTC(1999,2,10),fin=Date.UTC(2018,7,3);"
            "const TS=Array.from({length:2094},(_,i)=>inicio+(fin-inicio)*i/2093);"
            "const PX={f:TS.map(x=>new Date(x).toISOString().slice(0,10))};"
            "const fd=i=>{const z=PX.f[i].split('-');return z[2]+'/'+z[1]+'/'+z[0];};"
            + funcion
            + ";console.log(formatoTramoComparativa(0,2093));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(resultado.stdout.strip(), "10/03/1999 a 03/08/2018 · 19.4 años")

    def test_distancia_hasta_maximo_mide_la_suba_necesaria_para_recuperar_el_pico(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nconst OPT_BASE=", inicio)
        funcion = source[inicio:fin]
        script = (
            "const w={S:50,Q:30,B:20};"
            "const PX={m:{SPY:{v:1},QQQ:{v:1},'BRK-A':{v:1}}};"
            "const prices={SPY:[100,110,100],QQQ:[100,110,100]};"
            "const TS=[Date.UTC(2024,0,1),Date.UTC(2024,0,2),Date.UTC(2024,0,3)];"
            "const get=k=>({s:0,p:prices[k]});"
            "const mean=x=>x.reduce((s,v)=>s+v,0)/x.length;"
            "const sd=x=>{const m=mean(x);return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            + funcion
            + ";console.log(JSON.stringify(stats(['SPY','QQQ'],0,2,'SPY').res));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertTrue(math.isclose(valores["SPY"]["dist"], 10.0, abs_tol=1e-9))
        self.assertTrue(math.isclose(valores["SPY"]["mdd"], -9.0909090909, abs_tol=1e-8))

    def test_composicion_de_carteras_y_redondeo_suman_cien(self):
        source = leer_fuente_actualizar()
        self.assertNotIn('<table id="allocTable"></table>', source)
        self.assertIn('<table id="ct"></table>', source)
        self.assertIn("function renderEstadisticos(result,st)", source)
        self.assertIn("const base=['OPT','CG','EQ','SPY','QQQ','BRK-A'];", source)
        self.assertNotIn("COMPOSICIÓN (%)", source)
        self.assertIn('<div class="cmp-meta cmp-panel-head"><h2>RESULTADOS</h2>', source)
        self.assertNotIn("' pp'", source)
        self.assertNotIn(" p.p.", source)
        self.assertNotIn(" pp)", source)
        self.assertIn("fm(valor,d,u,true)", source)
        self.assertIn('id="optWeightDonut"', source)
        self.assertIn("label:OPT_LABELS[k]||nmK(k),valor:Math.max(0,Number(result.best.weights[i])*100)", source)
        bloque_optimo = source[source.index("function actualizarPanelOptimo"):source.index("function reactOpt")]
        self.assertIn("display:flex;align-items:center;justify-content:center;flex:1 1 auto", source)
        self.assertIn("#w #p2 #optWeightDonut", source)
        self.assertIn("type:'pie',hole:.58,sort:false,direction:'clockwise',rotation:0", bloque_optimo)
        self.assertIn("labels:partes.map(x=>x.label),values:partes.map(x=>x.valor)", bloque_optimo)
        self.assertIn("texttemplate:'%{text}<br>%{value:.0f}%'", bloque_optimo)
        self.assertIn("textposition:'outside',automargin:false,showlegend:false", bloque_optimo)
        self.assertNotIn("const leyenda=partes.map", bloque_optimo)
        self.assertIn("showlegend:false", source)
        self.assertNotIn("Asignación estimada para el tramo de ajuste", source)
        self.assertNotIn("fm(pesos[tipo][activos.indexOf(activo)]||0,1,'%')", source)
        self.assertIn("function serieCombinada(weights,keys,first,last,plan)", source)
        self.assertIn("searchMethod:'multi-start'", source)
        self.assertIn("Simulación retrospectiva; no es recomendación", source)
        self.assertIn("sesgo de supervivencia", source)
        self.assertNotIn("Equilibrado", source)
        self.assertNotIn("Óptimo no disponible:", source)
        self.assertNotIn("gráfico reconstruido", source)
        self.assertIn("function resultadoOptimizacion(){", source)
        inicio = source.index("function repartirPorcentaje(pesos){")
        fin = source.index("\nfunction renderEstadisticos", inicio)
        funcion = source[inicio:fin]
        script = funcion + ";console.log(JSON.stringify([repartirPorcentaje([1/3,1/3,1/3]),repartirPorcentaje([.62,.22,.16]),repartirPorcentaje([0,1,0])]));"
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores[0], [34,33,33])
        self.assertEqual(valores[1], [62,22,16])
        self.assertEqual(valores[2], [0,100,0])
        self.assertTrue(all(sum(v)==100 for v in valores))

    def test_serie_sintetica_compone_los_activos_sin_rebalanceo(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function serieCombinada(weights,keys,first,last,plan){")
        fin = source.index("\nfunction obtenerSerieOpt", inicio)
        funcion = source[inicio:fin]
        script = (
            "const N=3,MO=[1,1,1],YM=[24312,24312,24312],WK=[1,1,1],C={fee:0};"
            "const data={SPY:{s:0,p:[100,110,121],netDividend:true},QQQ:{s:0,p:[100,100,100],netDividend:true}};"
            "const ser=k=>data[k];let REBALANCE_PLAN={kind:'none'};"
            + funcion
            + ";const a=serieCombinada([.5,.5],['SPY','QQQ'],0,2,{kind:'none'});"
            + "console.log(JSON.stringify(Array.from(a.p)));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertTrue(math.isclose(valores[0],100,abs_tol=1e-9))
        self.assertTrue(math.isclose(valores[1],105,abs_tol=1e-9))
        self.assertTrue(math.isclose(valores[2],110.5,abs_tol=1e-9))


    def test_cambiar_1d_a_1s_refresca_desde_fechas_ancladas_al_ultimo_cierre(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function aplicarPeriodo(periodo,redraw=true){")
        fin = source.index("\nfunction aplicarFechas", inicio)
        funcion = source[inicio:fin]
        script = (
            "const N=40,PX={f:Array.from({length:N},(_,i)=>{const d=new Date(Date.UTC(2026,0,1+i));return d.toISOString().slice(0,10);})};"
            "const OB=['CG','SPY','QQQ','BRK-A'],OPT_BASE=['SPY','QQQ','BRK-A'];"
            "let ca=0,cb=N-1,cmpOK=true,redraws=[];"
            "const C={chk:{CG:1,SPY:1,QQQ:1,'BRK-A':1},x:'',dA:'CG',dB:'SPY',period:'all',from:'',to:''};"
            "const cache={};const ser=k=>({s:0,p:Array(N).fill(100)});"
            "const idx=(a,b)=>[PX.f.indexOf(a),PX.f.indexOf(b)];"
            "const syncPeriodControls=()=>{};const drawC=()=>redraws.push({ca,cb,period:C.period,from:C.from,to:C.to});"
            + source[source.index("function clavesBaseSeleccionadas(){"):source.index("\nfunction aplicarPeriodo",source.index("function clavesBaseSeleccionadas(){"))]
            + "\n" + funcion
            + ";aplicarPeriodo('1d');aplicarPeriodo('1w');"
            + "console.log(JSON.stringify({ca,cb,period:C.period,from:C.from,to:C.to,redraws}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["period"], "1w")
        self.assertEqual(valores["cb"], 39)
        self.assertEqual(valores["from"], valores["redraws"][-1]["from"])
        self.assertEqual(len(valores["redraws"]), 2)
        self.assertLess(valores["ca"], valores["cb"])
        self.assertNotEqual(valores["redraws"][0]["from"], valores["redraws"][1]["from"])
        draw_inicio = source.index("function drawC(){")
        draw_fin = source.index("\nfunction animarCartera", draw_inicio)
        draw = source[draw_inicio:draw_fin]
        self.assertIn("const solicitado=C.from&&C.to?idx(C.from,C.to):[ca,cb];", draw)
        self.assertIn("chartRenderQueue=chartRenderQueue.catch(()=>{}).then", draw)
        self.assertIn("const version=++chartRenderVersion;busy=true;", draw)
        self.assertIn("function reactOpt(traces,layout,options=cfg)", source)
        self.assertIn("uirevision:'comparativa-base100-v7-metrica-'+C.metric+'-rango-'+PX.f[ca]+'-'+PX.f[cb]", draw)

    def test_metricas_no_aplicables_se_muestran_como_guion_y_no_como_cero(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nconst OPT_BASE=", inicio)
        funcion = source[inicio:fin]
        script = (
            "const prices={SPY:[100,101],QQQ:[100,99],'BRK-A':[100,100.5]};"
            "const TS=[Date.UTC(2026,0,1),Date.UTC(2026,0,2)];"
            "const get=k=>({s:k==='QQQ'?1:0,p:prices[k]});"
            "const mean=x=>x.reduce((s,v)=>s+v,0)/x.length;"
            "const sd=x=>{const m=mean(x);return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            + funcion
            + ";const corto=stats(['SPY','QQQ','BRK-A'],0,1,'SPY');console.log(JSON.stringify({res:corto.res,a2:corto.a2}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertAlmostEqual(valores["res"]["SPY"]["tot"], 1.0, places=9)
        self.assertAlmostEqual(valores["res"]["SPY"]["retorno"], 1.0, places=9)
        self.assertAlmostEqual(valores["res"]["BRK-A"]["tot"], 0.5, places=9)
        self.assertIsNone(valores["res"]["QQQ"])
        self.assertEqual(valores["a2"], 0)
        for key in ("ann", "dsd", "mdd", "dist", "rr"):
            self.assertIsNone(valores["res"]["SPY"][key])
        fm_inicio = source.index("function fm(")
        fm_fin = source.index("\nfunction selK", fm_inicio)
        fm = source[fm_inicio:fm_fin]
        formatted = subprocess.run(["node", "-e", "const fmtN=(v,d)=>String(v);"+fm + ";console.log(JSON.stringify([fm(NaN,0,'%'),fm(null,0,'%'),fm(0,0,'%')]));"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(formatted.stdout), ["-","-","0%"])
        self.assertNotIn("'n/d'", source)
        self.assertIn("metricas.map(([label,key,d,u,ayuda])", source)
        self.assertIn("if(C.dA&&C.dB&&C.dA!==C.dB&&st)", source)
        self.assertIn("delta-row", source)
        weekly_script = (
            "let prices={SPY:[100,101,99,100,102,101],QQQ:[100,99,101,102,100,103],'BRK-A':[100,100.5,100.2,100.8,101,102]};"
            "let TS=Array.from({length:6},(_,i)=>Date.UTC(2026,0,1+i));"
            "const get=k=>({s:0,p:prices[k]});"
            "const mean=x=>x.reduce((s,v)=>s+v,0)/x.length;"
            "const sd=x=>{const m=mean(x);return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            + funcion
            + ";console.log(JSON.stringify(stats(['SPY','QQQ','BRK-A'],0,5,'SPY').res));"
        )
        weekly = subprocess.run(["node", "-e", weekly_script], capture_output=True, text=True, check=True)
        weekly_values = json.loads(weekly.stdout)
        self.assertIsNotNone(weekly_values["SPY"]["mdd"])
        self.assertIsNotNone(weekly_values["SPY"]["dist"])
        self.assertIsNone(weekly_values["SPY"]["dsd"])
        self.assertNotIn("cor", weekly_values["SPY"])

    def test_todos_los_rangos_secuencia_completa_y_limites_por_cobertura(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function clavesBaseSeleccionadas(){")
        fin = source.index("\nfunction aplicarPeriodo", inicio)
        cobertura = source[inicio:fin]
        inicio = fin + 1
        fin = source.index("\nfunction limpiarGraficoComparativa", inicio)
        funciones = source[inicio:fin]
        script = (
            "const N=6200,desde=Date.UTC(2000,0,1);"
            "const PX={f:Array.from({length:N},(_,i)=>new Date(desde+i*86400000).toISOString().slice(0,10))};"
            "const TS=PX.f.map(s=>Date.parse(s+'T00:00:00Z'));"
            "const OB=['CG','SPY','QQQ','BRK-A'],OPT_BASE=['SPY','QQQ','BRK-A'];"
            "let ca=0,cb=N-1,cmpOK=true;"
            "const C={chk:{CG:1,SPY:1,QQQ:1,'BRK-A':1},x:'',dA:'CG',dB:'SPY',period:'all',from:'',to:''};"
            "const starts={SPY:10,QQQ:100,'BRK-A':300,MELI:500};"
            "const ser=k=>({s:starts[k]??0,p:Array(N).fill(100)});"
            "const cache={},syncPeriodControls=()=>{},drawC=()=>{};"
            + cobertura + "\n" + funciones
            + "\nconst periodos=['1d','1w','1m','3m','6m','ytd','1y','3y','5y','10y','all'];"
            + "const estados=[];for(const p of periodos){aplicarPeriodo(p,false);estados.push({p,ca,cb,from:C.from,to:C.to});}"
            + "for(const p of periodos.slice().reverse())aplicarPeriodo(p,false);"
            + "const todosSinOtro=estados[10].ca;"
            + "C.x='MELI';C.dB='MELI';aplicarPeriodo('all',false);"
            + "console.log(JSON.stringify({estados,todosSinOtro,todosConOtro:ca,cb,from:C.from,to:C.to}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual([x["p"] for x in valores["estados"]], ["1d","1w","1m","3m","6m","ytd","1y","3y","5y","10y","all"])
        for estado in valores["estados"]:
            self.assertLess(estado["ca"], estado["cb"])
            self.assertEqual(estado["cb"], 6199)
            self.assertTrue(estado["from"])
            self.assertTrue(estado["to"])
        self.assertEqual(valores["todosSinOtro"], 300)
        self.assertEqual(valores["todosConOtro"], 500)
        self.assertEqual(valores["cb"], 6199)


    def test_comparativa_mide_metricas_en_prueba_y_grafica_dos_bases(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nconst OPT_BASE=", inicio)
        funciones = source[inicio:fin]
        script = (
            "const N=80,TS=Array.from({length:N},(_,i)=>Date.UTC(2000,0,1+i));"
            "const make=(s,rate)=>{const p=Array(N).fill(NaN);let v=100;for(let i=s;i<N;i++){p[i]=v;v*=1+rate;}return {s,p};};"
            "const data={SPY:make(0,.001),QQQ:make(0,.002),'BRK-A':make(5,.0008),CG:make(40,.0012),OPT:make(45,.0015)};"
            "const get=k=>data[k]||null;const sd=x=>{const m=x.reduce((s,v)=>s+v,0)/x.length;return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            + funciones
            + "\nconst r=stats(['OPT','CG','SPY','QQQ','BRK-A'],0,N-1,'SPY');"
            + "console.log(JSON.stringify({a2:r.a2,n:r.n,spy:r.res.SPY.start,cg:r.res.CG.start,opt:r.res.OPT.start,"
            + "spyTot:r.res.SPY.tot,cgTot:r.res.CG.tot,optTot:r.res.OPT.tot}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["a2"], 0)
        self.assertEqual(valores["spy"], 0)
        self.assertEqual(valores["cg"], 40)
        self.assertEqual(valores["opt"], 45)
        self.assertTrue(all(math.isfinite(valores[k]) for k in ("spyTot", "cgTot", "optTot")))
        draw_inicio = source.index("function drawC(){")
        draw_fin = source.index("\nfunction animarCartera", draw_inicio)
        draw = source[draw_inicio:draw_fin]
        self.assertIn("const inicioSerie=Math.max(ca,o.s),baseIdx=mostrarCorte?Math.max(splitIdx,o.s):inicioSerie,b0=o.p[baseIdx]", draw)
        self.assertIn("for(let i=inicioSerie;i<=cb;i++)", draw)
        self.assertIn("const mostrarCorte=!!(ventanaCorte&&!ventanaCorte.inSample&&Number.isInteger(splitIdx)", draw)
        self.assertIn("x0:PX.f[splitIdx],x1:PX.f[splitIdx]", draw)
        self.assertIn("...(mostrarCorte?[{type:'line'", draw)
        self.assertIn("const esPrueba=usarPeriodoPrueba;", draw)
        self.assertIn("Evaluación fuera de muestra", draw)
        self.assertNotIn("Prueba fuera de muestra de entrenamiento", draw)
        self.assertIn("formatoTramoComparativa(a2,cb)", draw)
        self.assertIn("serieMetricaExpansiva", draw)
        self.assertIn("uid:'metric-'+k", draw)
        self.assertNotIn("Brecha relativa", draw)
        self.assertIn("nticks:Math.max(4,Math.min(6,Math.floor(altoGrafico/70)))", draw)
        self.assertIn("metric:'',trainPct:70", source)
        self.assertIn('id="cmpMetric"', source)
        self.assertIn('<option value="rr">Eficiencia</option><option value="mdd">Máx. caída</option>', source)
        self.assertIn('<output id="trainPctValue"', source)
        self.assertIn('type="hidden" id="trainPct"', source)
        self.assertNotIn('<select id="trainPct"', source)
        self.assertIn("C.metric=['','rr','mdd'].includes(C.metric)?C.metric:''", source)
        self.assertIn("dias>=30*864e5", source)
        self.assertNotIn("gráfico reconstruido", draw)
        self.assertIn("nivelBaseComparativa=100", source)
        self.assertIn("indiceShapeBase100=mostrarCorte?2:0;", draw)
        self.assertIn("const baseNivel=nivelBaseComparativa;", draw)
        self.assertIn("{type:'line',editable:true,xref:'paper',yref:'y'", draw)
        self.assertIn("const claveBaseY0='shapes['+indiceShapeBase100+'].y0';", draw)
        self.assertIn("nivelBaseComparativa=nuevoBase;", draw)
        self.assertIn("Number.isFinite(nuevoBase)&&nuevoBase>0", draw)
        self.assertIn("y0:baseNivel,y1:baseNivel", draw)
        self.assertNotIn("arrowhead:", draw)
        self.assertNotIn("Datos de entrenamiento", draw)
        self.assertNotIn("Datos de prueba", draw)


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test expanding comparison metrics")
    def test_metricas_expansivas_no_miran_el_futuro_y_coinciden_con_el_resumen_final(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nfunction stats(", inicio)
        funciones = source[inicio:fin]
        script = funciones + (
            "const N=70,TS=Array.from({length:N},(_,i)=>Date.UTC(2020,0,1+i));"
            "const sd=x=>{const m=x.reduce((s,v)=>s+v,0)/x.length;"
            "return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            "const p=Array(N).fill(100);for(let i=1;i<N;i++){"
            "const r=(i%2?0.009:-0.006)+(i%9===0?-0.012:0);p[i]=p[i-1]*(1+r);}"
            "const original={s:0,p},resumen=metricasSerie(original,0,N-1);"
            "const rr=serieMetricaExpansiva(original,0,N-1,'rr');"
            "const mdd=serieMetricaExpansiva(original,0,N-1,'mdd');"
            "const futuro=p.slice();for(let i=31;i<N;i++)futuro[i]*=1.7;"
            "const alterna=serieMetricaExpansiva({s:0,p:futuro},0,N-1,'rr');"
            "const alternaMdd=serieMetricaExpansiva({s:0,p:futuro},0,N-1,'mdd');"
            "console.log(JSON.stringify({rrFinal:rr[N-1],rrResumen:resumen.rr,"
            "mddFinal:mdd[N-1],mddResumen:resumen.mdd,"
            "rrSinFuturo:[rr[30],alterna[30]],mddSinFuturo:[mdd[30],alternaMdd[30]],"
            "sinDatoInicial:rr[10]===null&&mdd[1]===null}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertAlmostEqual(valores["rrFinal"], valores["rrResumen"], places=8)
        self.assertAlmostEqual(valores["mddFinal"], valores["mddResumen"], places=8)
        self.assertAlmostEqual(valores["rrSinFuturo"][0], valores["rrSinFuturo"][1], places=8)
        self.assertAlmostEqual(valores["mddSinFuturo"][0], valores["mddSinFuturo"][1], places=8)
        self.assertTrue(valores["sinDatoInicial"])


    def test_todas_las_combinaciones_de_activos_y_delta_actualizan_estadisticos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nconst OPT_BASE=", inicio)
        funciones = source[inicio:fin]
        inicio_p = source.index("function repartirPorcentaje(pesos){")
        fin_p = source.index("\nfunction renderEstadisticos", inicio_p)
        reparto = source[inicio_p:fin_p]
        inicio_r = source.index("function renderEstadisticos(result,st){")
        fin_r = source.index("\nfunction reactOpt", inicio_r)
        render = source[inicio_r:fin_r]
        inicio_s = source.index("function selK(){")
        fin_s = source.index("\nfunction metricasSerie", inicio_s)
        seleccion = source[inicio_s:fin_s]
        script = (
            "const N=90,TS=Array.from({length:N},(_,i)=>Date.UTC(2020,0,1+i));"
            "const make=(s,r)=>{const p=Array(N).fill(NaN);let v=100;for(let i=s;i<N;i++){p[i]=v;v*=1+r+(i%7===0?-.003:(i%7)*.00001);}return {s,p};};"
            "const data={SPY:make(0,.001),QQQ:make(0,.0015),'BRK-A':make(4,.0008),IWM:make(8,.002),CG:make(45,.0011),OPT:make(50,.0013)};"
            "const get=k=>data[k]||null;const sd=x=>{const m=x.reduce((s,v)=>s+v,0)/x.length;return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            "const OPT_BASE=['SPY','QQQ','BRK-A'],OPT_LABELS={SPY:'SPY',QQQ:'QQQ','BRK-A':'BRK'};"
            "const OB=['CG','EQ','SPY','QQQ','BRK-A'],C={chk:{},x:'',dA:'CG',dB:'OPT'};let ca=0,cb=N-1;"
            "const w={S:50,Q:30,B:20},nodes={ct:{innerHTML:''}},table=nodes.ct,$=id=>nodes[id];"
            "const colK=k=>k,nmK=k=>k,fmtN=(v,d)=>Number(v).toFixed(d),fm=(v,d,u)=>Number.isFinite(v)?Number(v).toFixed(d)+(u||''):'-';"
            "const colorDelta=()=>'#eee';"
            + seleccion + "\n" + funciones + "\n" + reparto + "\n" + render
            + "\nlet probadas=0;"
            + "for(let mask=0;mask<32;mask++){for(const x of ['', 'IWM']){C.x=x;"
            + "C.chk={CG:!!(mask&1),OPT:!!(mask&2),SPY:!!(mask&4),QQQ:!!(mask&8),'BRK-A':!!(mask&16)};"
            + "const deltaOptions=['','OPT','CG','EQ','SPY','QQQ','BRK-A'].concat(x?[x]:[]);for(const da of deltaOptions)for(const db of deltaOptions){if(da&&da===db)continue;C.dA=da;C.dB=db;"
            + "const keys=['OPT','CG','SPY','QQQ','BRK-A'].concat(C.x?[C.x]:[]);"
            + "const st=stats(keys,0,N-1,db||da);if(!st)throw new Error('stats sin datos '+mask+' '+da+' '+db+' '+x);"
            + "const result={short:false,keys:OPT_BASE.concat(x?[x]:[]),best:{weights:x?[.4,.3,.15,.05]:[.4,.35,.25]}};"
            + "const sel=selK();if(sel.some(k=>!C.chk[k]))throw new Error('selector no respeta visibilidad');renderEstadisticos(result,st);const celdasEficiencia=[...table.innerHTML.matchAll(/<td([^>]*)>([^<]*)<[/]td>/g)].filter(([,attrs])=>attrs.includes('metric-highlight')).map(([,attrs,value])=>value.trim());if(sel.length&&!celdasEficiencia.some(v=>v.endsWith('%')))throw new Error('Eficiencia no expresada en porcentaje');if(celdasEficiencia.some(v=>v!=='-'&&!v.endsWith('%')))throw new Error('Eficiencia sin unidad porcentual');"
            + "if(!table.innerHTML.includes('Eficiencia')||table.innerHTML.includes('metric-target')||table.innerHTML.includes('background-color')||table.innerHTML.includes('Correlación'))throw new Error('tabla incompleta o fila objetivo destacada');"
            + "if(da&&db&&!table.innerHTML.includes('class=\"delta-row\"'))throw new Error('falta fila diferencial');"
            + "if((!da||!db||da===db)&&table.innerHTML.includes('class=\"delta-row\"'))throw new Error('diferencial inválido visible');probadas++;"
            + "}}}"
            + "console.log(JSON.stringify({probadas,ultimo:table.innerHTML.length}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["probadas"], 32 * ((7 * 7 + 8 * 8) - 6 - 7))

    def test_cache_de_comparativa_no_reoptimiza_por_cambios_de_presentacion(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function resultadoOptimizacion(){")
        fin = source.index("\nfunction ventanaOptimizacion", inicio)
        resultado_opt = source[inicio:fin]
        inicio = source.index("function obtenerSerieOpt(){")
        fin = source.index("\nfunction get(k){", inicio)
        obtener_opt = source[inicio:fin]
        get_fn = source[source.index("function get(k){"):source.index("\nconst mean=", source.index("function get(k){"))]
        script = (
            "let ca=0,cb=99,w={S:50,Q:30,B:20},C={x:'',fee:.1815,dA:'CG',dB:'SPY'},cache={};"
            "let llamadasCartera=0,llamadasOptimo=0;const cart=()=>{llamadasCartera++;return {s:0}};"
            "const calcularOptimo=()=>{llamadasOptimo++;return {keys:['SPY'],best:{weights:[1]},validationFirst:20,validationLast:99}};"
            "const serieCombinada=()=>({s:20});const ser=k=>({s:0});"
            + resultado_opt + "\n" + obtener_opt + "\n" + get_fn
            + "\nget('CG');get('CG');C.dA='QQQ';C.dB='BRK-A';get('CG');"
            + "get('OPT');get('OPT');C.dB='OPT';get('OPT');C.x='MELI';get('OPT');"
            + "ca=10;get('CG');get('OPT');"
            + "console.log(JSON.stringify({llamadasCartera,llamadasOptimo}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["llamadasCartera"], 2)
        self.assertEqual(valores["llamadasOptimo"], 3)

    def test_fechas_desde_hasta_se_muestran_y_parsean_dd_mm_aaaa(self):
        source = leer_fuente_actualizar()
        self.assertIn('id="dateFromText"', source)
        self.assertIn('id="dateToText"', source)
        self.assertIn('placeholder="dd/mm/aaaa"', source)
        self.assertIn('class="calendar-button"', source)
        self.assertIn("gap:14px", source[source.index(".date-controls{"):source.index(".date-controls label")])
        inicio = source.index("function fechaDMYtoISO(valor){")
        fin = source.index("\nfunction syncPeriodControls", inicio)
        funciones = source[inicio:fin]
        script = funciones + ";console.log(JSON.stringify({fechas:['01/12/2026','29/02/2024','31/02/2024','1/2/2026','01/12/99'].map(fechaDMYtoISO),display:fechaISOtoDMY('2026-12-01')}));"
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["fechas"], ["2026-12-01","2024-02-29",None,"2026-02-01","1999-12-01"])
        self.assertEqual(valores["display"], "01/12/2026")


    def test_resultado_operativo_se_integra_en_sankey_y_margen_en_titulo(self):
        source = leer_fuente_actualizar()
        self.assertNotIn('id="brkSummary"', source)
        self.assertIn('id="brkFinTitle">Resultados</h1>', source)
        self.assertIn('class="brk-fin-brand">Berkshire Hathaway</span>', source)
        self.assertNotIn('class="brk-ir-link"', source)
        self.assertNotIn('class="brk-ir-label"', source)
        self.assertIn("BF.periodo+' vs. '+BF.comparacion+' · Margen operativo: '", source)
        self.assertIn("panel.hidden=!activo;", source)
        self.assertIn("panel.style.removeProperty('display');", source)
        for panel in ("p1", "p2", "p4", "p5", "p6", "p7", "p8"):
            self.assertIn(f"#w #{panel}[hidden]", source)
        self.assertIn("{display:none!important}", source)
        self.assertIn("#w #p5{display:flex;flex-direction:column;min-height:0;overflow:hidden}", source)
        self.assertIn("#w #p5 #brkFlow{display:block;flex:1 1 auto;width:100%;height:auto!important;min-height:360px", source)
        self.assertIn("else if(n===5)requestAnimationFrame(()=>requestAnimationFrame(()=>{", source)
        self.assertIn("if(tab!==5)return;", source)
        self.assertIn("No se pudo dibujar el Sankey. Volvé a seleccionar Resultados para reintentar.", source)
        self.assertIn("if(typeof Plotly==='undefined'||typeof Plotly.react!=='function')", source)
        self.assertIn("if(typeof Plotly!=='undefined'&&typeof Plotly.purge==='function')Plotly.purge(contenedor);", source)
        self.assertIn("No hay datos trimestrales validados para representar en este momento.", source)
        self.assertIn("dibujado.then(()=>requestAnimationFrame(()=>{try{Plotly.Plots.resize(flow)}catch(e){}}))", source)
        self.assertIn("const resultadoOperativoActual=BF.actual.ingresos-BF.actual.gastos;", source)
        self.assertIn("const resultadoOperativoAnterior=BF.anterior.ingresos-BF.anterior.gastos;", source)
        self.assertIn("margenActual=BF.actual.ingresos>0?resultadoOperativoActual/BF.actual.ingresos*100:null", source)
        self.assertIn("margenAnterior=BF.anterior.ingresos>0?resultadoOperativoAnterior/BF.anterior.ingresos*100:null", source)
        self.assertIn("const operating=addNode('Resultado operativo',BF.operativo,resultadoOperativoAnterior,'#27966d',.38,.74)", source)
        self.assertIn("'Resultado antes de participadas':'Resultado antes de participadas'", source)
        self.assertIn("'Resultado antes de impuestos':'Resultado antes de impuestos'", source)
        self.assertIn("const height=Math.max(360,flow.clientHeight||Math.max(360,window.innerHeight-180));", source)
        self.assertIn("pad:compacto?10:12", source)
        self.assertIn("size:compacto?10:12", source)
        self.assertIn("textContent='Según el informe oficial'", source)
        self.assertIn("box.textContent='Variación porcentual interanual. '+nota;", source)
        self.assertIn("delta.textContent=' (Δ '+signo+fmtN(Math.abs(deltaMargen),0)+'%)'", source)
        self.assertNotIn("Ingresos segmentados y resultado consolidado, conciliados con el", source)
        self.assertNotIn("detalleMargen", source)
        self.assertIn("labels.push((nombresGrafico[label]||label)+\' · \'+variacion+\' i.a.\');", source)
        self.assertIn("arrangement:'fixed'", source)
        self.assertIn("x:nodeX,y:nodeY", source)
        self.assertIn("height:0!important;min-height:0!important;max-height:none!important;flex:1 1 0!important", source)
        self.assertIn("'Seguros, corporativo y otros':'Seguros corporativos y otros'", source)
        self.assertIn("segmentos_no_negativos", source)


    def test_estadisticos_no_rompen_el_historico_con_un_solo_cierre_comun(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nconst OPT_BASE=", inicio)
        funciones = source[inicio:fin]
        script = (
            "const TS=[Date.UTC(2026,0,1)];"
            "const data={SPY:{s:0,p:[100]},QQQ:{s:0,p:[100]},'BRK-A':{s:0,p:[100]}};"
            "const get=k=>data[k]||null;"
            + funciones
            + ";const r=stats(['OPT','CG','SPY','QQQ','BRK-A'],0,0,'SPY');"
            + "console.log(JSON.stringify(r));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertIsNotNone(valores)
        self.assertEqual(valores["a2"], 0)
        self.assertEqual(valores["n"], 0)
        self.assertEqual(valores["res"]["SPY"], None)
        self.assertEqual(valores["res"]["OPT"], None)


    def test_workflow_actualizacion_sin_compuerta_fantasma_ni_pruebas_duplicadas(self):
        ruta = os.path.join(os.path.dirname(app.__file__), ".github/workflows/actualizar.yml")
        with open(ruta, encoding="utf-8") as archivo:
            workflow = archivo.read()
        self.assertIn('cron: "45 18 * * *"', workflow)
        self.assertIn('cron: "7 1 * * *"', workflow)
        self.assertIn('cron: "30 7 * * *"', workflow)
        self.assertEqual(workflow.count("cron:"), 3)
        self.assertIn('timezone: "America/Argentina/Buenos_Aires"', workflow)
        self.assertNotIn("15 0 * * *", workflow)
        self.assertNotIn("steps.gate", workflow)
        self.assertNotIn("Pruebas focalizadas de captura y vigencia", workflow)
        self.assertIn("      - name: Generar página", workflow)
        self.assertIn("      - name: Validar artefactos generados", workflow)
        self.assertIn("      - name: Publicar cambios", workflow)


    def test_comparativa_respeta_el_ocultamiento_de_solapas(self):
        html = app.pagina(app.renderizar_payload(app.leer_cache()))
        reglas_p2 = re.findall(r"#w #p2\s*\{([^}]*)\}", html)

        self.assertTrue(reglas_p2)
        self.assertIn('#w #p2[style*="display: none"]{display:none!important}', html)


    def test_citas_buffett_distingue_traducciones_y_lecciones_editoriales_sin_duplicados(self):
        citas = app.leer_citas_buffett()
        self.assertGreaterEqual(len(citas), 134)
        self.assertEqual(len({c["id"] for c in citas}), len(citas))
        self.assertEqual({c["kind"] for c in citas}, {"traducción", "lección editorial"})
        traducciones = [c for c in citas if c["kind"] == "traducción"]
        lecciones = [c for c in citas if c["kind"] == "lección editorial"]
        lecciones_cartas = [c for c in lecciones if c["source"] == "Carta a los accionistas"]
        lecciones_adicionales = [c for c in lecciones if c["source"] != "Carta a los accionistas"]
        self.assertEqual(len(traducciones), 36)
        self.assertEqual(len(lecciones), 98)
        self.assertEqual(len(lecciones_cartas), 56)
        ids_editoriales_nuevos = {
            "1997-comprador-neto-caidas", "1997-recompras-participadas-precio",
            "2019-recompras-liquidez", "2019-valor-intrinseco-precision",
            "2019-no-sostener-cotizacion", "2022-controladas-precio-panico",
            "2022-pocas-decisiones-capital", "2022-dividendos-crecientes",
            "2023-liquidez-seguridad-rendimiento",
        }
        nuevas = [c for c in lecciones if c["id"] in ids_editoriales_nuevos]
        self.assertEqual(len(nuevas), 9)
        self.assertTrue(all(c.get("locator") for c in nuevas))
        self.assertGreaterEqual(len(lecciones_adicionales), 27)
        self.assertEqual(
            {c["year"] for c in lecciones_cartas},
            set(range(1977, 2025)),
        )
        self.assertTrue(all(
            c["url"].startswith("https://www.berkshirehathaway.com/") and str(c["year"]) in c["url"]
            for c in lecciones_cartas
        ))
        fuentes_adicionales = {c["source"] for c in lecciones_adicionales}
        self.assertTrue({
            "Reunión anual · CNBC",
            "Preguntas y respuestas · CNBC",
            "Artículo · Fortune",
            "Ensayo · Columbia Business School",
            "Opinión · The New York Times",
        }.issubset(fuentes_adicionales))
        hosts = {c["url"].split("/")[2] for c in citas}
        self.assertTrue({
            "buffett.cnbc.com", "www.nytimes.com", "www.hbomax.com",
            "fortune.com", "business.columbia.edu",
        }.issubset(hosts))
        self.assertTrue(any("nov1025.pdf" in c["url"] for c in citas))
        self.assertTrue(any("nov1626.pdf" in c["url"] for c in citas))
        self.assertTrue(any("sep1826.pdf" in c["url"] for c in citas))
        normalizados = [re.sub(r"\s+", " ", c["text"].strip()).casefold() for c in citas]
        self.assertEqual(len(normalizados), len(set(normalizados)))
        source = leer_fuente_actualizar()
        self.assertIn('id="finSplashQuoteCount"', source)
        self.assertIn("total.toLocaleString('en-US')", source)
        self.assertTrue("total.toLocaleString" in source and "' ideas'" in source)
        self.assertIn("function elegirIndiceCitaBuffett(", source)
        self.assertIn("Cita traducida", source)
        self.assertIn("Síntesis editorial", source)
        self.assertIn("tituloCorto", source)
        self.assertIn("const CITAS_URL='/InversionRacional/buffett_citas.json?v=__CITAS_SHA256__';", source)
        self.assertIn("const PROMESA_CITAS_BUFFETT=", source)
        self.assertIn("function mostrarCitaBuffett(citas)", source)
        self.assertNotIn("obtenerClaveHistorialBuffett", source)
        self.assertNotIn("api64.ipify.org", source)
        self.assertNotIn("ip_hash", source)
        self.assertIn("crypto.subtle.digest('SHA-256'", source)
        self.assertIn("ir_buffett_citas_v2", source)
        self.assertIn("localStorage.setItem(clave,JSON.stringify({vistos:vistos}))", source)
        self.assertIn("vistos.slice(-total)", source)
        self.assertLess(source.index("const PROMESA_CITAS_BUFFETT"), source.index("const PAYLOAD_URL"))
        self.assertIn("localStorage.removeItem(claveAnterior)", source)
        self.assertIn("prefijoAntiguo", source)
        self.assertIn("localStorage.removeItem(key)", source)
        self.assertNotIn("ir_buffett_cita_diaria_v1", source)
        self.assertNotIn("diaria.fecha===hoy", source)
        self.assertNotIn("una nueva por día", source)
        self.assertNotIn("una nueva por cada inicio", source)
        self.assertIn("total.toLocaleString('en-US')+' ideas'", source)
        # La tabla inferior de Cartera fue retirada; ya no existe ese selector de fuentes.

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test random Buffett welcome selection")
    def test_bienvenida_elije_ideas_aleatorias_sin_repetir_hasta_agotar_el_catalogo(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function elegirIndiceCitaBuffett(")
        fin = source.index("function mostrarCitaBuffett(", inicio)
        funcion = source[inicio:fin]
        script = (
            funcion
            + ";const total=4;"
            + "const a=elegirIndiceCitaBuffett(total,[],()=>0);"
            + "const b=elegirIndiceCitaBuffett(total,a.vistos,()=>0);"
            + "const c=elegirIndiceCitaBuffett(total,b.vistos,()=>0);"
            + "const d=elegirIndiceCitaBuffett(total,c.vistos,()=>0);"
            + "const e=elegirIndiceCitaBuffett(total,d.vistos,()=>0);"
            + "console.log(JSON.stringify([a.indice,b.indice,c.indice,d.indice,e.indice,e.vistos]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [0, 1, 2, 3, 0, [0]])

    def test_nuevas_ideas_buffett_tienen_fuente_y_localizador_verificables(self):
        citas = app.leer_citas_buffett()
        por_id = {cita["id"]: cita for cita in citas}
        ids_nuevos = {
            "1961-partnership-situaciones-especiales",
            "1963-partnership-horizonte",
            "1963-partnership-capitalizacion",
            "1965-partnership-diversificacion",
            "1966-partnership-capacidad",
            "1966-partnership-acumulacion",
            "1966-partnership-volatilidad",
            "1998-florida-seleccion-personas",
            "1998-florida-habitos",
            "1998-florida-trabajo",
            "1998-florida-evitar-ruina",
            "1998-florida-modelos-riesgo",
            "1998-florida-costo-atencion",
            "1998-sec-lenguaje-claro",
        }
        self.assertEqual(len(ids_nuevos), 14)
        self.assertTrue(ids_nuevos.issubset(por_id))
        for identificador in ids_nuevos:
            cita = por_id[identificador]
            self.assertTrue(cita.get("locator"), identificador)
            self.assertRegex(cita["url"], r"#page=\d+$")
            self.assertLessEqual(len(cita["text"].split()), 25)
            self.assertEqual(cita["kind"], "lección editorial")
        self.assertEqual(len(citas), 134)

    def test_control_de_avance_buffett_registra_el_lote_y_las_cartas_pendientes(self):
        ruta = os.path.join(os.path.dirname(app.__file__), "data", "buffett_pendientes.json")
        with open(ruta, encoding="utf-8") as archivo:
            control = json.load(archivo)
        lote, lote2, lote3, lote4 = control["batches"]
        self.assertEqual(lote["status"], "integrado")
        self.assertEqual(lote["years"], [1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1987])
        self.assertEqual(lote2["id"], "lote-02")
        self.assertEqual(lote2["status"], "integrado")
        self.assertEqual(lote2["years"], [1990, 1991, 1993, 1995, 1997, 1998, 1999, 2000, 2001, 2002])
        self.assertEqual(lote2["entries"], 10)
        self.assertEqual(lote3["id"], "lote-03")
        self.assertEqual(lote3["status"], "integrado")
        self.assertEqual(lote3["years"], list(range(2003, 2025)))
        self.assertEqual(lote3["entries"], 22)
        self.assertEqual(lote4["id"], "lote-04")
        self.assertEqual(lote4["status"], "integrado")
        self.assertEqual(lote4["years"], [1986, 1988, 1989, 1992, 1994, 1996])
        self.assertEqual(lote4["entries"], 6)
        self.assertEqual(len(control["official_years"]), 48)
        self.assertEqual(len(control["completed_years"]), 48)
        self.assertEqual(len(control["pending_years"]), 0)
        self.assertEqual(control["completed_years"], control["official_years"])
        self.assertEqual(control["pending_years"], [])
        self.assertEqual(control["next_batch_years"], [])
        cartas_con_entrada = {
            c["year"] for c in app.leer_citas_buffett()
            if c["source"] == "Carta a los accionistas"
        }
        self.assertEqual(cartas_con_entrada, set(control["official_years"]))
        self.assertEqual(
            {c["year"] for c in app.leer_citas_buffett() if c["kind"] == "lección editorial" and c["source"] == "Carta a los accionistas"},
            set(control["official_years"]),
        )
        self.assertEqual(
            sorted(control["completed_years"] + control["pending_years"]),
            control["official_years"],
        )
        self.assertEqual(len(set(control["completed_years"] + control["pending_years"])), 48)

    def test_ayuda_contextual_cubre_seis_pantallas_sin_scroll_y_sin_tab_metodologia(self):
        source = leer_fuente_actualizar()
        self.assertNotIn('id="nav3"', source)
        self.assertNotIn('<section id="p3"', source)
        self.assertNotIn("3:'metodologia'", source)
        self.assertIn('id="screenHelpButton"', source)
        self.assertIn('id="screenHelpBackdrop"', source)
        self.assertIn('id="screenHelpMethodLink"', source)
        self.assertIn('href="https://github.com/maurosimeonoff/InversionRacional/blob/main/README.md#metodologia-y-criterios-de-calculo"', source)
        self.assertIn('target="_blank" rel="noopener noreferrer">Metodología completa', source)
        with open(os.path.join(os.path.dirname(app.__file__), "README.md"), encoding="utf-8") as archivo:
            documentacion = archivo.read()
        self.assertIn("## Metodología y criterios de cálculo", documentacion)
        self.assertIn('<a id="metodologia-y-criterios-de-calculo"></a>', documentacion)
        for criterio in ("Retorno total:", "Comparativa:", "Ganancias del S&P 500:", "Integridad:"):
            self.assertIn(criterio, documentacion)
        self.assertIn('role="dialog" aria-modal="true"', source)
        self.assertIn('Más información sobre esta pantalla', source)
        self.assertIn('aria-label="Cerrar ayuda"', source)
        self.assertIn("AYUDA_PANTALLAS", source)
        self.assertIn("con las flechas, en pasos de 10 puntos entre 0% y 90%", source)
        inicio_ganancias = source.index('<section id="p6"')
        inicio_volatilidad = source.index('<section id="p8"')
        cierre_ganancias = source.index('</section>', source.index('id="spxCombined"', inicio_ganancias))
        self.assertLess(cierre_ganancias, inicio_volatilidad)
        self.assertIn("<li><b>Cartera:</b>", source)
        self.assertIn("Igual distribuye 34/33/33.", source)
        self.assertIn("Los pesos siempre suman 100%", source)
        self.assertIn("puede compartir su propiedad con otros accionistas", source)
        self.assertIn("Control no implica propiedad económica del 100%", source)
        self.assertIn("casas comerciales japonesas, por ejemplo, son participaciones bursátiles", source)
        inicio_ayuda = source.index("const AYUDA_PANTALLAS={")
        fin_ayuda = source.index("\n};\nconst ayudaEsc", inicio_ayuda)
        bloque_ayuda = source[inicio_ayuda:fin_ayuda]
        for campo in ("para", "lectura", "premisas"):
            listas = re.findall(campo + r":'(<ul>.*?</ul>)'", bloque_ayuda, re.S)
            self.assertEqual(len(listas), 6)
            for lista in listas:
                self.assertLessEqual(lista.count("<li>"), 2)
        self.assertNotIn("<b>Igual</b>", source)
        self.assertIn("Base 100 compara la evolución patrimonial desde un inicio común", source)
        self.assertNotIn("CAGR", source)
        for screen in ("Cartera", "Comparativa", "Privados", "Resultados de Berkshire Hathaway", "Ganancias del S&P 500", "Volatilidad"):
            self.assertIn("titulo:'" + screen + "'", source)
        self.assertNotIn('id="nav7"', source)
        self.assertNotIn('<section id="p7"', source)
        self.assertNotIn("spxRollingToggle", source)
        self.assertNotIn('id="volHeatmap"', source)
        self.assertIn("overflow:hidden", source)
        self.assertIn("grid-template-rows:repeat(4,max-content)", source)
        self.assertIn("grid-template-columns:minmax(0,1fr)", source)
        self.assertIn('class="screen-help-card-body"', source)
        self.assertIn("def datos_fuentes_ayuda(", source)
        self.assertIn("ayudaLinkFuente", source)
        self.assertIn("screenHelpButton').addEventListener('click',abrirAyudaPantalla)", source)
        self.assertIn("e.key==='Escape'", source)
        payload = app.leer_cache()
        html = app.renderizar_payload(payload)
        self.assertIn('id="screenHelpButton"', html)
        self.assertNotIn("__AYUDA_FUENTES__", html)
        self.assertIn("FactSet Earnings Insight", source)
        self.assertNotIn('<section id="p3"', html)

    def test_metodologia_resume_fuentes_enlaza_una_vez_y_actualiza_antiguedad(self):
        fragmento = (
            "<table>"
            "<tr><td>SPY · State Street</td><td>01/12/2026 · 1 d</td><td>Posiciones diarias oficiales</td></tr>"
            "<tr><td>QQQ · Invesco</td><td>01/12/2026 · 1 d</td><td>Fecha efectiva informada por la fuente</td></tr>"
            "<tr><td>BRK · acciones</td>"
            "<td>cantidades al 30/09/26 (13F presentado el 16/11/26), "
            "valuadas al cierre del 01/12/26</td>"
            "<td>Excepciones de fecha: BNSF 14/10/26, DaVita 27/10/26</td></tr>"
            "<tr><td>BRK · efectivo bruto</td><td>30/09/2026</td><td>Incluye Rail</td></tr>"
            "<tr><td>BRK · efectivo neto</td><td>30/09/2026</td><td>Excluye Rail</td></tr>"
            "<tr><td>BRK · capitalización</td><td>01/12/2026</td><td>Último cierre</td></tr>"
            "<tr><td>BRK · acciones A/B</td><td>28/10/26</td><td>Acciones del último 10-Q</td></tr>"
            "<tr><td>Yahoo Finance</td><td>01/12/2026</td><td>Último cierre diario completo</td></tr>"
            "</table>"
        )
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with patch.object(app, "AHORA", app.datetime(2026, 12, 3, 12, 0, tzinfo=zona)):
            resultado = app.metodologia_fechas(fragmento)
        self.assertIn("13F: 30/09/2026 · presentado 16/11/2026 · valuado 01/12/2026", resultado)
        self.assertIn("<details>", resultado)
        self.assertIn("<summary>2 excepciones con fecha propia</summary>", resultado)
        self.assertIn("BNSF 14/10/2026", resultado)
        self.assertIn("DaVita 27/10/2026", resultado)
        self.assertIn('data-date="2026-12-01"', resultado)
        self.assertEqual(resultado.count("· 2 d"), 3)
        self.assertIn('href="https://www.ssga.com/ch/fr/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy"', resultado)
        self.assertIn('href="https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/QQQ/holdings/fund?idType=ticker&amp;interval=monthly&amp;productType=ETF"', resultado)
        self.assertEqual(resultado.count('href="https://www.cnbc.com/berkshire-hathaway-portfolio/"'), 1)
        fuentes = app.datos_fuentes_ayuda(fragmento)
        self.assertTrue(fuentes["BRK · acciones A/B"]["fecha"].startswith("28/10/2026"))
        self.assertTrue(fuentes["Yahoo Finance"]["fecha"].startswith("01/12/2026"))
        self.assertEqual(app.dmy("2026-12-01"), "01/12/2026")


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test dynamic source ages")
    def test_actualizar_antiguedad_refresca_spans_de_tabla_y_ayuda(self):
        source = leer_fuente_actualizar()
        inicio_fechas = source.index("function diasDesdeFecha(")
        fin_fechas = source.index("function ayudaFecha(", inicio_fechas)
        funciones_fechas = source[inicio_fechas:fin_fechas]
        inicio_refresh = source.index("function actualizarAntiguedad(){")
        fin_refresh = source.index("\nactualizarAntiguedad();", inicio_refresh)
        funcion_refresh = source[inicio_refresh:fin_refresh]
        script = (
            "const NativeDate=Date;"
            "global.Date=class extends NativeDate{constructor(...args){super(...(args.length?args:['2026-12-29T15:00:00-03:00']))}};"
            "const estados=[{alerta:false},{alerta:false}];"
            "const elementos=["
            "{dataset:{date:'2026-12-24',threshold:'4'},textContent:'anterior',"
            "classList:{toggle(nombre,valor){if(nombre==='w')estados[0].alerta=valor;}}},"
            "{dataset:{date:'2026-12-28',threshold:'4'},textContent:'anterior',"
            "classList:{toggle(nombre,valor){if(nombre==='w')estados[1].alerta=valor;}}}"
            "];"
            "let selector='';"
            "global.document={querySelectorAll(valor){selector=valor;"
            "if(valor!=='.data-age[data-date]')throw new Error('Selector de antigüedad incorrecto: '+valor);"
            "return elementos;}};"
            + funciones_fechas + funcion_refresh
            + "actualizarAntiguedad();"
            + "console.log(JSON.stringify({selector,items:elementos.map((el,i)=>"
            "({texto:el.textContent,alerta:estados[i].alerta}))}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["selector"], ".data-age[data-date]")
        self.assertEqual(datos["items"], [
            {"texto": "· 5 d", "alerta": True},
            {"texto": "· 1 d", "alerta": False},
        ])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test dynamic source ages")
    def test_antiguedad_de_fuentes_se_calcula_al_abrir_la_ayuda(self):
        source = leer_fuente_actualizar()
        inicio_esc = source.index("const ayudaEsc=")
        fin_esc = source.index("function ayudaEnlace(", inicio_esc)
        ayuda_esc = source[inicio_esc:fin_esc]
        inicio_fechas = source.index("function diasDesdeFecha(")
        fin_fechas = source.index("function ayudaLinkFuente(", inicio_fechas)
        funciones = source[inicio_fechas:fin_fechas]
        script = (
            "const AYUDA_FUENTES={"
            "'SPY · State Street':{fecha:'21/12/26 · 2 d'},"
            "'QQQ · Invesco':{fecha:'24/12/26 · 1 d'},"
            "'Yahoo Finance':{fecha:'23/12/26'},"
            "'BRK · acciones':{fecha:'13F: 30/09/26 · presentado 16/11/26 · valuado 21/12/26'},"
            "'BRK · efectivo neto':{fecha:'30/09/26'},"
            "'BRK · acciones A/B':{fecha:'28/10/26'},"
            "'BRK · Japón':{fecha:'24/12/26'},"
            "'BRK · capitalización':{fecha:'21/12/26'}};"
            + ayuda_esc + funciones
            + "const NativeDate=Date;"
            + "global.Date=class extends NativeDate{constructor(...args){super(...(args.length?args:['2026-12-28T15:00:00Z']))}};"
            + "console.log(JSON.stringify({"
            + "spy:ayudaFecha('SPY · State Street'),"
            + "qqq:ayudaFecha('QQQ · Invesco'),"
            + "yahoo:ayudaFecha('Yahoo Finance'),"
            + "acciones:ayudaFecha('BRK · acciones'),"
            + "efectivo:ayudaFecha('BRK · efectivo neto'),"
            + "accionesAB:ayudaFecha('BRK · acciones A/B'),"
            + "japon:ayudaFecha('BRK · Japón'),"
            + "capitalizacion:ayudaFecha('BRK · capitalización')}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        fechas = json.loads(resultado.stdout)
        self.assertIn('data-date="2026-12-21"', fechas["spy"])
        self.assertIn("· 7 d", fechas["spy"])
        self.assertIn('class="data-age w"', fechas["spy"])
        self.assertIn('data-date="2026-12-24"', fechas["qqq"])
        self.assertIn("· 4 d", fechas["qqq"])
        self.assertIn('class="data-age"', fechas["qqq"])
        self.assertNotIn("verificar", fechas["qqq"])
        self.assertIn('data-date="2026-12-23"', fechas["yahoo"])
        self.assertIn("· 5 d", fechas["yahoo"])
        self.assertIn('data-date="2026-09-30"', fechas["acciones"])
        self.assertIn("· 89 d", fechas["acciones"])
        self.assertIn('data-date="2026-11-16"', fechas["acciones"])
        self.assertIn("· 42 d", fechas["acciones"])
        self.assertIn('data-date="2026-12-21"', fechas["acciones"])
        self.assertIn("· 7 d", fechas["acciones"])
        self.assertIn("· 89 d", fechas["efectivo"])
        self.assertNotIn("verificar", fechas["efectivo"])
        self.assertIn("· 61 d", fechas["accionesAB"])
        self.assertNotIn("verificar", fechas["accionesAB"])
        self.assertIn("· 4 d", fechas["japon"])
        self.assertNotIn("verificar", fechas["japon"])
        self.assertIn("· 7 d", fechas["capitalizacion"])

    def test_selector_fechas_acepta_anios_de_dos_y_cuatro_digitos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function fechaDMYtoISO(")
        fin = source.index("function fechaISOtoDMY(", inicio)
        funcion = source[inicio:fin]
        script = funcion + """
console.log(JSON.stringify(["01/12/99","01/12/26","01/12/2026"].map(fechaDMYtoISO)));
"""
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), ["1999-12-01", "2026-12-01", "2026-12-01"])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the comparison selector")
    def test_portafolio_excluye_optimo_si_no_hay_resultado_en_cache(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function selK(){")
        fin = source.index("function metricasSerie", inicio)
        funcion = source[inicio:fin]
        script = (
            "const C={trainPct:70,x:'',chk:{CG:1,OPT:1,SPY:1,QQQ:1,'BRK-A':1}};"
            "let omitirOptimizacion=true;"
            "const get=k=>({s:0,p:[100,101]});"
            + funcion
            + ";const sin=selK();omitirOptimizacion=false;const con=selK();"
            + "console.log(JSON.stringify({sin,con}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["sin"], ["CG", "SPY", "QQQ", "BRK-A"])
        self.assertEqual(valores["con"], ["CG", "OPT", "SPY", "QQQ", "BRK-A"])


@unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the continuous wide-universe optimizer")
class OptimizadorAmplioTests(unittest.TestCase):
    def test_todos_distribuye_el_capital_en_el_simplex_sin_incrementos_fijos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("const OPT_BASE=")
        fin = source.index("function drawMarkowitz(", inicio)
        codigo = source[inicio:fin]
        script = r"""
const C={fee:0};
const YM=Array.from({length:181},(_,i)=>Math.floor(i/21));
const MO=YM.map(x=>x%12+1);
const WK=Array.from({length:181},(_,i)=>Math.floor(i/5));
""" + codigo + r"""
const keys=['A','B','C','D','E','F'];
const returns=keys.map((_,k)=>Array.from({length:180},(_,i)=>(((i*13+k*17)%29)-14)*0.0007+(k-2)*0.00001));
const mar=Array(180).fill(0.00005);
const r=markowitzAmplio(keys,returns,0,365.25,180,mar);
const suma=r.best.weights.reduce((a,b)=>a+b,0);
const dentro=r.best.weights.every(x=>x>=0&&x<=1);
console.log(JSON.stringify({approximate:r.approximate,method:r.searchMethod,sum:suma,
  dentro,starts:r.searchStarts,evaluations:r.searchEvaluations,weights:r.best.weights}));
"""
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertTrue(valores["approximate"])
        self.assertEqual(valores["method"], "multi-start")
        self.assertTrue(math.isclose(valores["sum"], 1.0, abs_tol=1e-10))
        self.assertTrue(valores["dentro"])
        self.assertGreaterEqual(valores["starts"], 7)
        self.assertGreater(valores["evaluations"], valores["starts"])
        self.assertLess(valores["evaluations"], 1000)

    def test_ratio_es_cagr_sobre_volatilidad_negativa_propia(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricOpt(weights,returns,dias,first,planOverride){")
        fin = source.index("\nfunction fronteraEficiente", inicio)
        metric = source[inicio:fin]
        script = (
            "const C={fee:0},MO=[1,1,2],YM=[24300,24300,24301];"
            "const ret=[[-.02,.01,.04,-.03]];"
            + metric
            + ";const m=metricOpt([1],ret,365.25,0,{kind:'none'});"
            + "const nav=.98*1.01*1.04*.97;"
            + "const expectedVol=Math.sqrt(.02*.02+.03*.03);"
            + "console.log(JSON.stringify({vol:m.downsideVol,score:m.score,cagr:m.cagr,expectedVol:expectedVol,expectedScore:(nav-1)/expectedVol}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertTrue(math.isclose(valores["vol"], valores["expectedVol"], rel_tol=1e-12))
        self.assertTrue(math.isclose(valores["score"], valores["expectedScore"], rel_tol=1e-12))
        self.assertTrue(math.isclose(valores["score"], valores["cagr"] / valores["vol"], rel_tol=1e-12))


class UniversoComparativaTests(unittest.TestCase):
    def test_otro_solo_incluye_el_universo_etf_ordenado(self):
        esperado = [
            "BND", "CWB", "DBC", "EEM", "EFA", "EMB", "GBTC", "GLD",
            "HYG", "IWD", "IWF", "IWM", "LQD", "MDY", "PFF", "RSP", "TIP", "TLT",
            "VNQ", "VWO",
        ]
        self.assertEqual(app.ETFS_EXTRA, esperado)
        self.assertEqual(app.ETFS_EXTRA, sorted(app.ETFS_EXTRA))
        self.assertNotIn("AAPL", app.ETFS_EXTRA)
        self.assertNotIn("BTC-USD", app.ETFS_EXTRA)
        self.assertIn("no ETF", app.NOMBRES_ETF["BTC-USD"])
        self.assertIn("Bitcoin Trust ETF", app.NOMBRES_ETF["GBTC"])
        self.assertEqual(app.NOMBRES_ETF["RSP"], "Invesco S&P 500 Equal Weight ETF")


@unittest.skipUnless(shutil.which("node"), "Node.js is required to test the browser-side series cache")
class CacheComparativaTests(unittest.TestCase):
    def test_equiponderada_se_cachea_y_se_invalida_solo_por_insumos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function obtenerSerieEquiponderada(){")
        fin = source.index("\nfunction get(k){", inicio)
        funcion = source[inicio:fin]
        script = (
            "let calls=0,ca=0,cb=99,cache={};"
            "const C={x:'',fee:.1815,trainPct:70};"
            "const clavesOptimizacion=()=>['SPY','QQQ'];"
            "const ser=k=>({s:0});"
            "const ventanaOptimizacion=()=>({short:false,first:10,trainLast:40,inSample:true});"
            "const serieCombinada=(weights,keys,first,last,plan)=>({id:++calls,weights,keys,first,last,plan});"
            + funcion +
            "\nconst a=obtenerSerieEquiponderada(),b=obtenerSerieEquiponderada();"
            + "C.x='IWM';const c=obtenerSerieEquiponderada();"
            + "C.fee=1;const d=obtenerSerieEquiponderada();"
            + "ca=5;const e=obtenerSerieEquiponderada();"
            + "C.trainPct=0;const f=obtenerSerieEquiponderada();"
            + "console.log(JSON.stringify({calls,same:a===b,changed:[a!==c,c!==d,d!==e,e!==f],first:f.first,firstInSample:a.first}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["calls"], 5)
        self.assertTrue(valores["same"])
        self.assertEqual(valores["changed"], [True, True, True, True])
        self.assertEqual(valores["first"], 5)
        self.assertEqual(valores["firstInSample"], 10)

    def test_boton_optimo_se_bloquea_si_la_frontera_incluye_otro_activo(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function sincronizarAplicarOptimo(){")
        fin = source.index("\nfunction initC", inicio)
        funcion = source[inicio:fin]
        script = (
            "const TODOS_ETF='__TODOS__',button={disabled:false,title:''};"
            "const $=()=>button;let C={x:''};"
            + funcion +
            "\nsincronizarAplicarOptimo();const ninguno={disabled:button.disabled,title:button.title};"
            + "C.x='IWM';sincronizarAplicarOptimo();const otro={disabled:button.disabled,title:button.title};"
            + "C.x=TODOS_ETF;sincronizarAplicarOptimo();const todos={disabled:button.disabled,title:button.title};"
            + "console.log(JSON.stringify({ninguno,otro,todos}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertFalse(valores["ninguno"]["disabled"])
        self.assertTrue(valores["otro"]["disabled"])
        self.assertTrue(valores["todos"]["disabled"])
        self.assertIn("Ninguno", valores["otro"]["title"])


class GraficoComparativaRenderTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test chart recovery")
    def test_reconstruye_el_grafico_si_plotly_react_falla(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function renderizarGraficoComparativa(")
        fin = source.index("\nfunction drawC(){", inicio)
        funcion = source[inicio:fin]
        script = (
            "let calls={react:0,purge:0,newPlot:0},nombres=[];"
            "let chartRenderVersion=1;"
            "const $=()=>({clientHeight:320});"
            "const Plotly={"
            "react:()=>{calls.react++;return Promise.reject(new Error('fallo simulado'));},"
            "purge:()=>{calls.purge++;},"
            "newPlot:(_id,traces)=>{calls.newPlot++;if(calls.newPlot===1)return Promise.reject(new Error('fallo completo simulado'));nombres=traces.map(t=>t.name);return Promise.resolve();}"
            "};"
            + funcion
            + "\nrenderizarGraficoComparativa(["
            + "{x:['2026-01-01'],y:[100],name:'SPY',line:{color:'#A100FF'}},"
            + "{x:['2026-01-01'],y:[2],name:'Delta',yaxis:'y2'}"
            + "],{xaxis:{range:['2026-01-01','2026-12-01']},yaxis:{type:'log',range:[1,2]}},1)"
            + ".then(estado=>console.log(JSON.stringify({calls,nombres,estado})));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["calls"], {"react": 1, "purge": 2, "newPlot": 2})
        self.assertEqual(valores["nombres"], ["SPY"])
        self.assertTrue(valores["estado"]["recuperado"])


class RegresionesInterfazTests(unittest.TestCase):
    def test_comparativa_define_fuente_grafico_antes_de_la_anotacion_del_corte(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function drawC(){")
        fin = source.index("function animarCartera", inicio)
        draw = source[inicio:fin]
        self.assertLess(draw.index("const fuenteGrafico="), draw.index("const annotations="))
        self.assertIn("size:fuenteGrafico", draw)


class GananciasSP500Tests(unittest.TestCase):

    # La fecha de fuente del Tesoro no debe confundirse con el corte FactSet del gráfico.
    def test_fecha_forward_fuente_no_se_recorta_por_fecha_factset(self):
        curva = pd.DataFrame({
            "fecha": ["2026-12-10", "2026-12-16", "2026-12-17"],
            "fwd_ust1y_1y_pct": [4.0, 4.1, 4.2],
            "fwd_ust5y_1y_pct": [4.2, 4.3, 4.4],
            "fwd_ust10y_1y_pct": [4.4, 4.5, 4.6],
            "curve_source": ["U.S. Treasury · curva par diaria"] * 3,
        })
        resultado = app._curva_forward_tesoro_para_spx(
            curva, pd.Timestamp("2026-12-10")
        )
        self.assertEqual(resultado["date"], "2026-12-10")
        self.assertEqual(resultado["source_date"], "2026-12-17")
        self.assertEqual(resultado["ust1y_pct"], 4.0)

    def test_percentiles_de_brecha_no_usan_datos_futuros(self):
        serie = [
            {"date": "1980-01-31", "source": "Yardeni", "brecha_ust1y_pp": 1.0, "ust1y_pct": 4.0},
            {"date": "1980-04-30", "source": "Yardeni", "brecha_ust1y_pp": 3.0, "ust1y_pct": 4.1},
            {"date": "1980-07-31", "source": "Yardeni", "brecha_ust1y_pp": 2.0, "ust1y_pct": 4.2},
        ]
        original = app.construir_banda_brecha_sp500(serie)["series_ust1y"]
        ampliada = app.construir_banda_brecha_sp500(
            serie + [
                {"date": "1980-10-31", "source": "Yardeni", "brecha_ust1y_pp": 100.0, "ust1y_pct": 4.3}
            ]
        )["series_ust1y"]

        self.assertEqual(len(original), 3)
        self.assertEqual([x["count_total"] for x in original], [1, 2, 3])
        self.assertAlmostEqual(original[1]["stats_total"]["p50"], 2.0)
        self.assertAlmostEqual(original[1]["percentil"], 75.0)
        for antes, despues in zip(original, ampliada[:3]):
            for campo in ("date", "brecha_pp", "percentil", "p10", "p50", "p90", "mean"):
                self.assertEqual(antes[campo], despues[campo])

    def test_brecha_ust5y_construye_percentiles_independientes(self):
        serie = [
            {"date": "1980-01-31", "source": "Yardeni", "brecha_ust5y_pp": -2.0, "ust5y_pct": 6.0},
            {"date": "1980-04-30", "source": "Yardeni", "brecha_ust5y_pp": 1.0, "ust5y_pct": 5.0},
            {"date": "1980-07-31", "source": "Yardeni", "brecha_ust5y_pp": 3.0, "ust5y_pct": 4.0},
        ]
        banda = app.construir_banda_brecha_sp500(serie)["series_ust5y"]
        self.assertEqual(len(banda), 3)
        self.assertEqual([r["ust_pct"] for r in banda], [6.0, 5.0, 4.0])
        self.assertEqual([r["count_total"] for r in banda], [1, 2, 3])
        self.assertAlmostEqual(banda[-1]["brecha_pp"], 3.0)
        self.assertIsNotNone(banda[-1]["stats_total"]["p50"])
        self.assertIsNotNone(banda[-1]["percentil"])


    def test_rendimiento_ganancias_tasa_cero_y_ventana_movil_un_ano(self):
        serie = [
            {"date": "1980-01-31", "source": "Yardeni", "price": 100.0, "eps": 5.0},
            {"date": "1980-07-31", "source": "Yardeni", "price": 100.0, "eps": 6.0},
            {"date": "1981-01-31", "source": "Yardeni", "price": 100.0, "eps": 7.0},
        ]
        base = app.construir_banda_brecha_sp500(serie)["series_0"]
        self.assertEqual(len(base), 3)
        for actual, esperado in zip([r["brecha_pp"] for r in base], [5.0, 6.0, 7.0]):
            self.assertAlmostEqual(actual, esperado, places=12)
        self.assertEqual([r["ust_pct"] for r in base], [0.0, 0.0, 0.0])
        self.assertEqual([r["count_total"] for r in base], [1, 2, 3])
        self.assertEqual(base[-1]["count_1y"], 2)
        self.assertAlmostEqual(base[-1]["stats_1y"]["p50"], 6.5)
        self.assertEqual(base[-1]["categoria"], "Compra")


    def test_tasa_de_senal_fija_tbill3m(self):
        source = leer_fuente_actualizar()
        self.assertIn('"DTB3"', source)
        self.assertIn('1954-01-04', source)
        self.assertIn('"tbill3m_series": tbill3m_series', source)
        self.assertIn('"series_tbill3m": serie_tbill3m', source)
        self.assertIn('id="spxSignalTenor"', source)
        self.assertIn("$('spxSignalTenor').value='tbill3m';", source)
        self.assertIn("$('spxStatsWindow').value='total';", source)
        self.assertNotIn('value="1y"', source)
        self.assertNotIn('value="5y"', source)
        self.assertNotIn('value="10y"', source)
        self.assertIn("const mercado=spxPrepararMercado('tbill3m',precios)", source)
        self.assertIn("const serie=spxPrepararEventos('tbill3m',true,parametros.earningsMode)", source)
        self.assertIn("spxPrepararMercado('tbill3m',precios)", source)
        self.assertIn("spxPrepararMercado('tbill3m',pricesBT)", source)
        self.assertIn("spxEficienciaRelativa", source)
        self.assertIn("annotations.push", source)
        self.assertIn("Letra del Tesoro de Estados Unidos a 3 meses", source)
        self.assertIn('"tbill3m_pct": "DTB3"', source)
        self.assertNotIn('id="spxShowProjection"', source)
        self.assertIn("const mercado=spxPrepararMercado('tbill3m',precios)", source)
        self.assertIn("const serie=spxPrepararEventos('tbill3m',true,parametros.earningsMode)", source)
        self.assertNotIn("La estrategia mantiene SPY por defecto", source)


    def test_descarga_ust1y_5y_10y_y_deriva_forward_desde_curva_par_tesoro(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = os.path.join(directorio, "ust.csv")
            ruta_forward = os.path.join(directorio, "forward.csv")
            fechas10 = pd.date_range("1979-01-02", app.AHORA.date(), freq="B")
            fechas1 = pd.date_range("1979-01-02", app.AHORA.date(), freq="B")
            fechas_tbill = pd.date_range("1954-01-04", app.AHORA.date(), freq="B")
            par = {columna: "4.00" for columna in app.SP500_TREASURY_TENORS.values()}
            nodos = "".join(f"<d:{campo}>{valor}</d:{campo}>" for campo, valor in {
                "NEW_DATE": "datetime'2026-12-11T00:00:00'",
                **par,
            }.items())
            xml_tesoro = (
                '<feed xmlns="http://www.w3.org/2005/Atom"><entry><content>'
                '<m:properties xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata" '
                'xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">'
                + nodos +
                '</m:properties></content></entry></feed>'
            )
            respuestas = {
                "DGS10": pd.DataFrame({
                    "observation_date": fechas10.strftime("%Y-%m-%d"),
                    "DGS10": ["3.50"] * len(fechas10),
                }).to_csv(index=False),
                "DGS5": pd.DataFrame({
                    "observation_date": fechas10.strftime("%Y-%m-%d"),
                    "DGS5": ["3.75"] * len(fechas10),
                }).to_csv(index=False),
                "DGS1": pd.DataFrame({
                    "observation_date": fechas1.strftime("%Y-%m-%d"),
                    "DGS1": ["4.00"] * len(fechas1),
                }).to_csv(index=False),
                "DTB3": pd.DataFrame({
                    "observation_date": fechas_tbill.strftime("%Y-%m-%d"),
                    "DTB3": ["3.00"] * len(fechas_tbill),
                }).to_csv(index=False),
                "curve": xml_tesoro,
            }

            def respuesta_para(url, timeout, params=None):
                clave = "DGS10" if "id=DGS10" in url else "DGS5" if "id=DGS5" in url else "DTB3" if "id=DTB3" in url else "DGS1" if "id=DGS1" in url else "curve"
                respuesta = Mock()
                if clave == "curve":
                    contenido = respuestas[clave]
                else:
                    desde = url.split("cosd=", 1)[1].split("&", 1)[0]
                    hasta = url.split("coed=", 1)[1].split("&", 1)[0]
                    bloque = pd.read_csv(io.StringIO(respuestas[clave]))
                    fechas = pd.to_datetime(bloque["observation_date"])
                    bloque = bloque[(fechas >= desde) & (fechas <= hasta)]
                    contenido = bloque.to_csv(index=False)
                respuesta.text = contenido
                respuesta.content = contenido.encode("utf-8")
                respuesta.raise_for_status = Mock()
                return respuesta

            sesion = Mock()
            sesion.get.side_effect = respuesta_para
            with patch.object(app, "SP500_UST10Y_CSV", ruta), \
                 patch.object(app, "SP500_FORWARD_CURVE_CSV", ruta_forward), \
                 patch.object(app.requests, "Session", return_value=sesion):
                error = app.actualizar_tasa_ust10y_sp500()

            self.assertIsNone(error)
            self.assertEqual(sesion.get.call_count, 24)
            self.assertIn("ust1y_pct", app.SP500_UST_SERIES)
            self.assertIn("tbill3m_pct", app.SP500_UST_SERIES)
            self.assertEqual(
                sesion.get.call_args_list[-1].kwargs["params"],
                {"data": "daily_treasury_yield_curve", "field_tdr_date_value": str(app.AHORA.year)},
            )
            guardado = pd.read_csv(ruta)
            self.assertGreaterEqual(len(guardado), 8000)
            self.assertEqual(guardado.iloc[0]["fecha"], "1954-01-04")
            self.assertGreaterEqual(pd.Timestamp(guardado["fecha"].max()), pd.Timestamp(app.AHORA.date()) - pd.Timedelta(days=10))
            self.assertAlmostEqual(guardado.loc[guardado["ust10y_pct"].notna(), "ust10y_pct"].iloc[0], 3.50)
            self.assertAlmostEqual(guardado.loc[guardado["ust1y_pct"].notna(), "ust1y_pct"].iloc[0], 4.00)
            self.assertAlmostEqual(guardado.loc[guardado["ust5y_pct"].notna(), "ust5y_pct"].iloc[0], 3.75)
            self.assertAlmostEqual(guardado.loc[guardado["tbill3m_pct"].notna(), "tbill3m_pct"].iloc[0], 365 * 0.03 / (360 - 91 * 0.03) * 100, places=6)
            self.assertEqual(guardado.loc[guardado["tbill3m_pct"].notna(), "fecha"].iloc[0], "1954-01-04")
            forward = pd.read_csv(ruta_forward)
            ultima = forward.iloc[-1]
            self.assertEqual(ultima["fecha"], "2026-12-11")
            self.assertAlmostEqual(ultima["fwd_ust1y_1y_pct"], 4.0, places=8)
            self.assertAlmostEqual(ultima["fwd_ust5y_1y_pct"], 4.0, places=8)
            self.assertAlmostEqual(ultima["fwd_ust10y_1y_pct"], 4.0, places=8)
            self.assertIn("U.S. Treasury", ultima["curve_source"])

    def test_forward_tesoro_responde_a_la_pendiente_de_la_curva_par(self):
        curva_plana = {columna: 4.0 for columna in app.SP500_TREASURY_TENORS.values()}
        forward_1y_plano, forward_5y_plano, forward_10y_plano = app._derivar_forward_tesoro(curva_plana)
        self.assertAlmostEqual(forward_1y_plano, 4.0, places=8)
        self.assertAlmostEqual(forward_5y_plano, 4.0, places=8)
        self.assertAlmostEqual(forward_10y_plano, 4.0, places=8)

        curva_ascendente = {
            "BC_6MONTH": 3.50, "BC_1YEAR": 3.80, "BC_2YEAR": 4.00,
            "BC_3YEAR": 4.10, "BC_5YEAR": 4.20, "BC_7YEAR": 4.30,
            "BC_10YEAR": 4.40, "BC_20YEAR": 4.60, "BC_30YEAR": 4.70,
        }
        forward_1y, forward_5y, forward_10y = app._derivar_forward_tesoro(curva_ascendente)
        self.assertGreater(forward_1y, 3.80)
        self.assertGreater(forward_5y, forward_1y)
        self.assertLess(forward_5y, forward_10y)
        self.assertGreater(forward_10y, forward_1y)

    def test_brecha_empareja_tasa_solo_con_fecha_efectiva_exacta(self):
        with tempfile.TemporaryDirectory() as directorio:
            rutas = {
                "SP500_PRICE_CSV": os.path.join(directorio, "precios.csv"),
                "SP500_PRE_FACTSET_CSV": os.path.join(directorio, "fed.csv"),
                "SP500_LSEG_EXTENDIDO_CSV": os.path.join(directorio, "lseg.csv"),
                "SP500_HISTORICO_CSV": os.path.join(directorio, "historico.csv"),
                "SP500_UST10Y_CSV": os.path.join(directorio, "ust.csv"),
                "SP500_YARDENI_CSV": os.path.join(directorio, "yardeni-no-existe.csv"),
            }
            pd.DataFrame([
                {"fecha": "1988-01-01", "fecha_cierre": "1988-01-29", "precio": 100.0},
                {"fecha": "1988-02-01", "fecha_cierre": "1988-02-29", "precio": 120.0},
            ]).to_csv(rutas["SP500_PRICE_CSV"], index=False)
            pd.DataFrame([
                {"fecha": "1988-01-01", "precio_indice": 100, "forward_pe": 10, "forward_eps": 10},
                {"fecha": "1988-02-01", "precio_indice": 120, "forward_pe": 12, "forward_eps": 10},
            ]).to_csv(rutas["SP500_PRE_FACTSET_CSV"], index=False)
            pd.DataFrame(columns=["fecha", "precio_indice", "forward_pe", "forward_eps"]).to_csv(
                rutas["SP500_LSEG_EXTENDIDO_CSV"], index=False
            )
            pd.DataFrame([
                {"fecha": "1988-01-29", "ust10y_pct": 5.0},
                {"fecha": "1988-03-04", "ust10y_pct": 4.0},
            ]).to_csv(rutas["SP500_UST10Y_CSV"], index=False)
            factset = pd.DataFrame([{
                "fecha": pd.Timestamp("1988-03-04"), "fecha_precio": pd.NaT,
                "fecha_efectiva": pd.Timestamp("1988-03-04"),
                "price_clean": 200.0, "forward_pe": 20.0, "eps": 10.0,
                "url": "https://example.test/report.pdf",
            }])
            with patch.multiple(app, **rutas):
                series, precios, _ = app.compilar_historico_ganancias_sp500(factset, factset)
            enero = next(f for f in series if f["source"] == "FED / LSEG" and f["report_date"] == "1988-01-01")
            febrero = next(f for f in series if f["source"] == "FED / LSEG" and f["report_date"] == "1988-02-01")
            marzo = next(f for f in series if f["source"] == "FactSet")
            self.assertEqual(enero["date"], "1988-01-29")
            self.assertEqual(enero["fecha_tasa_ust10y"], "1988-01-29")
            self.assertAlmostEqual(enero["rendimiento_ganancias_pct"], 10.0)
            self.assertAlmostEqual(enero["ust10y_pct"], 5.0)
            self.assertAlmostEqual(enero["brecha_pp"], 5.0)
            self.assertEqual(febrero["date"], "1988-02-29")
            self.assertIsNone(febrero["brecha_pp"])
            self.assertIsNone(marzo["fecha_tasa_ust10y"])
            self.assertIsNone(marzo["brecha_pp"])

    def test_brecha_cubre_yardeni_1979_y_lseg_posterior_a_2017_con_cierres_verificados(self):
        with tempfile.TemporaryDirectory() as directorio:
            rutas = {
                "SP500_PRICE_CSV": os.path.join(directorio, "precios.csv"),
                "SP500_PRE_FACTSET_CSV": os.path.join(directorio, "fed.csv"),
                "SP500_LSEG_EXTENDIDO_CSV": os.path.join(directorio, "lseg.csv"),
                "SP500_HISTORICO_CSV": os.path.join(directorio, "historico.csv"),
                "SP500_UST10Y_CSV": os.path.join(directorio, "ust.csv"),
                "SP500_YARDENI_CSV": os.path.join(directorio, "yardeni.csv"),
            }
            pd.DataFrame([
                {"fecha": "1979-01-01", "fecha_cierre": "1979-01-31", "precio": 100.0},
                {"fecha": "2017-06-01", "fecha_cierre": "2017-06-30", "precio": 300.0},
                {"fecha": "2017-07-01", "fecha_cierre": "2017-07-31", "precio": 310.0},
                {"fecha": "2026-11-01", "fecha_cierre": "2026-11-30", "precio": 7344.73},
                {"fecha": "2026-12-01", "fecha_cierre": "2026-12-31", "precio": 7400.0},
            ]).to_csv(rutas["SP500_PRICE_CSV"], index=False)
            pd.DataFrame(columns=["fecha", "precio_indice", "forward_pe", "forward_eps"]).to_csv(
                rutas["SP500_PRE_FACTSET_CSV"], index=False
            )
            pd.DataFrame([
                {"fecha": "2017-06-01", "precio_indice": 300, "forward_pe": 15, "forward_eps": 20,
                 "definicion": "LSEG mensual"},
                {"fecha": "2017-07-01", "precio_indice": 310, "forward_pe": 15.5, "forward_eps": 20,
                 "definicion": "LSEG mensual"},
            ]).to_csv(rutas["SP500_LSEG_EXTENDIDO_CSV"], index=False)
            pd.DataFrame([
                {"fecha": "1979-01-01", "eps_operativo_forward_yardeni_usd_estimado": 10,
                 "frecuencia_muestra": "trimestral", "url_fuente": "https://example.test/yardeni.pdf"},
            ]).to_csv(rutas["SP500_YARDENI_CSV"], index=False)
            pd.DataFrame([
                {"fecha": "1979-01-31", "ust10y_pct": 10.0},
                {"fecha": "2017-06-30", "ust10y_pct": 2.0},
                {"fecha": "2017-07-31", "ust10y_pct": 2.1},
                {"fecha": "2026-11-30", "ust10y_pct": 4.64},
            ]).to_csv(rutas["SP500_UST10Y_CSV"], index=False)
            factset = pd.DataFrame([{
                "fecha": pd.Timestamp("2017-06-30"), "fecha_precio": pd.Timestamp("2017-06-30"),
                "fecha_efectiva": pd.Timestamp("2017-06-30"),
                "price_clean": 300.0, "forward_pe": 15.0, "eps": 20.0,
                "url": "https://example.test/factset.pdf",
            }, {
                "fecha": pd.Timestamp("2026-11-06"), "fecha_precio": pd.NaT,
                "fecha_efectiva": pd.Timestamp("2026-11-06"), "price_clean": 7353.73,
                "forward_pe": 17.7, "eps": 415.4649717514124,
                "url": "https://example.test/factset-1106.pdf",
            }, {
                "fecha": pd.Timestamp("2026-11-13"), "fecha_precio": pd.NaT,
                "fecha_efectiva": pd.Timestamp("2026-11-13"), "price_clean": 7592.40,
                "forward_pe": 18.3, "eps": 414.8852459016393,
                "url": "https://example.test/factset-1113.pdf",
            }, {
                "fecha": pd.Timestamp("2026-11-20"), "fecha_precio": pd.NaT,
                "fecha_efectiva": pd.Timestamp("2026-11-20"), "price_clean": 7175.83,
                "forward_pe": 17.1, "eps": 419.6391812865497,
                "url": "https://example.test/factset-1120.pdf",
            }, {
                "fecha": pd.Timestamp("2026-12-18"), "fecha_precio": pd.NaT,
                "fecha_efectiva": pd.Timestamp("2026-12-18"), "price_clean": 7400.0,
                "forward_pe": 17.3, "eps": 427.7456647398844,
                "url": "https://example.test/factset-1218.pdf",
            }])
            with patch.multiple(app, **rutas):
                series, precios, _ = app.compilar_historico_ganancias_sp500(factset, factset)
                historico = pd.read_csv(rutas["SP500_HISTORICO_CSV"])
            yardeni = next(f for f in series if f["source"] == "Yardeni")
            junio = next(f for f in series if f["source"] == "FactSet")
            julio = next(f for f in series if f["source"] == "FED / LSEG" and f["date"] == "2017-07-31")
            self.assertEqual(yardeni["date"], "1979-01-31")
            self.assertAlmostEqual(yardeni["rendimiento_ganancias_pct"], 10.0)
            self.assertAlmostEqual(yardeni["ust10y_pct"], 10.0)
            self.assertAlmostEqual(yardeni["brecha_pp"], 0.0)
            self.assertAlmostEqual(junio["brecha_pp"], 4.666667, places=5)
            self.assertAlmostEqual(julio["brecha_pp"], 4.351613, places=5)
            noviembre = next(f for f in series if f["source"] == "FactSet" and f["date"] == "2026-11-30")
            self.assertEqual(noviembre["report_date"], "2026-11-20")
            self.assertAlmostEqual(noviembre["price"], 7344.73, places=2)
            self.assertAlmostEqual(noviembre["eps"], 419.6391812865497, places=6)
            self.assertAlmostEqual(noviembre["ust10y_pct"], 4.64, places=2)
            self.assertAlmostEqual(noviembre["brecha_pp"], 1.073473, places=5)
            self.assertFalse(any(f["source"] == "FED / LSEG" and f["date"] == "2017-06-30" for f in series))
            self.assertFalse(any(f["date"] == "2026-12-31" and f.get("brecha_pp") is not None for f in series))
            self.assertTrue(any(p["date"] == "2026-11-30" and abs(p["price"] - 7344.73) < 0.01 for p in precios))
            self.assertTrue(((historico["fuente"] == "FED / LSEG · control de empalme")
                             & (historico["fecha"] == "2017-06-30")).any())
            self.assertTrue(((historico["fuente"] == "FactSet")
                             & (historico["fecha"] == "2026-11-30")
                             & (historico["tipo_dato"] == "consenso_factset_anclaje_cierre_mensual")).any())
            banda = app.construir_banda_brecha_sp500(series)
            self.assertEqual(banda["count"], 4)
            self.assertEqual(banda["from"], "1979-01-31")
            self.assertEqual(banda["to"], "2026-11-30")

    def test_banda_brecha_inicia_con_yardeni_y_prioriza_factset_en_el_mes(self):
        series = [
            {"date": "1979-01-31", "source": "Yardeni", "brecha_pp": 99.0,
             "quality": "aproximado digitalizado", "frequency": "trimestral"},
            {"date": "1988-01-29", "source": "FED / LSEG", "brecha_pp": -1.0},
            {"date": "1988-01-29", "source": "FactSet", "brecha_pp": -2.0},
            {"date": "1988-02-29", "source": "FED / LSEG", "brecha_pp": 2.0},
        ]
        banda = app.construir_banda_brecha_sp500(series)
        self.assertEqual(banda["count"], 3)
        self.assertEqual([r["brecha_pp"] for r in banda["series"]], [99.0, -2.0, 2.0])
        self.assertEqual(banda["from"], "1979-01-31")
        self.assertEqual(banda["to"], "1988-02-29")
        self.assertEqual(banda["series"][0]["source"], "Yardeni")
        self.assertIn("aproximado", banda["series"][0]["quality"])
        self.assertAlmostEqual(banda["series"][0]["percentil"], 50.0)
        self.assertAlmostEqual(banda["series"][1]["percentil"], 25.0)
        self.assertEqual(banda["series"][0]["stats_total"]["count"], 1)
        self.assertEqual(banda["series"][-1]["stats_total"]["count"], 3)

    def test_banda_brecha_expansiva_no_usa_datos_futuros(self):
        meses = pd.period_range("1988-01", periods=123, freq="M")
        series = [
            {
                "date": periodo.to_timestamp(how="end").strftime("%Y-%m-%d"),
                "source": "FED / LSEG",
                "brecha_pp": float(indice),
                "ust10y_pct": 4.0,
            }
            for indice, periodo in enumerate(meses)
        ]

        banda = app.construir_banda_brecha_sp500(series)
        observaciones = banda["series"]
        self.assertAlmostEqual(observaciones[0]["percentil"], 50.0)
        self.assertEqual(observaciones[0]["stats_total"]["count"], 1)
        self.assertAlmostEqual(observaciones[120]["percentil"], 99.6, places=1)
        acumuladas = np.arange(121, dtype=float)
        self.assertAlmostEqual(observaciones[120]["p10"], np.quantile(acumuladas, 0.10), places=5)
        self.assertAlmostEqual(observaciones[120]["p50"], np.quantile(acumuladas, 0.50), places=5)
        self.assertAlmostEqual(observaciones[120]["p90"], np.quantile(acumuladas, 0.90), places=5)
        self.assertEqual(observaciones[51]["stats_5y"]["count"], 52)
        self.assertIsNotNone(observaciones[51]["mean_5y"])
        self.assertIsNotNone(observaciones[99]["mean_10y"])
        self.assertEqual(observaciones[99]["stats_10y"]["count"], 100)

        ampliada = app.construir_banda_brecha_sp500(series + [{
            "date": "1998-04-30", "source": "FED / LSEG", "brecha_pp": -1000.0, "ust10y_pct": 4.0,
        }])
        self.assertEqual(ampliada["series"][120]["percentil"], observaciones[120]["percentil"])
        self.assertEqual(ampliada["series"][120]["p10"], observaciones[120]["p10"])

    def test_exportacion_auditoria_ganancias_conserva_todas_las_filas_y_metadatos(self):
        base = pd.DataFrame([
            {
                "fecha": "1979-01-01", "fecha_informe": "1979-01-01", "precio_indice": 99.93,
                "ganancia_esperada_12m": 13.0, "pg_futura": 7.6869,
                "fuente": "Yardeni", "definicion": "Operating EPS forward a 12 meses",
                "frecuencia": "trimestral",
                "calidad": "aproximado digitalizado",
                "tipo_dato": "aproximado_digitalizado", "rol": "principal",
                "url": "https://archive.yardeni.com/pub/ts85cc.pdf",
            },
            {
                "fecha": "1988-01-01", "fecha_informe": "1988-01-01", "precio_indice": 252.0,
                "ganancia_esperada_12m": 20.0, "pg_futura": 12.6,
                "fuente": "Yardeni", "definicion": "Operating EPS forward a 12 meses",
                "frecuencia": "trimestral",
                "calidad": "aproximado digitalizado",
                "tipo_dato": "aproximado_digitalizado", "rol": "control_solapamiento",
                "url": "https://archive.yardeni.com/pub/ts85cc.pdf",
            },
        ])
        with tempfile.TemporaryDirectory() as directorio:
            destino = os.path.join(directorio, "auditoria.csv")
            filas = app.exportar_auditoria_ganancias_sp500(base, destino)
            exportado = pd.read_csv(destino, sep=";", encoding="utf-8-sig", keep_default_na=False)
        self.assertEqual(filas, 2)
        self.assertEqual(len(exportado), 2)
        self.assertEqual(exportado["rol"].tolist(), ["principal", "control_solapamiento"])
        self.assertEqual(exportado["unidad_precio_indice"].unique().tolist(), ["puntos de índice"])
        self.assertEqual(exportado["unidad_ganancia_esperada_12m"].unique().tolist(), ["USD por unidad del índice"])
        self.assertEqual(exportado["unidad_pg_futura"].unique().tolist(), ["razón adimensional"])
        self.assertEqual(exportado["unidad_brecha_pp"].unique().tolist(), ["puntos porcentuales"])
        self.assertTrue({"fecha_tasa_ust10y", "rendimiento_ganancias_pct", "ust10y_pct", "brecha_pp",
                         "fuente", "definicion", "frecuencia", "calidad", "tipo_dato", "url"}.issubset(exportado.columns))
        self.assertEqual(exportado.iloc[1]["url"], "https://archive.yardeni.com/pub/ts85cc.pdf")


    def test_variaciones_semanales_usan_t_menos_1_y_omiten_semanas_sin_informe(self):
        weekly = pd.DataFrame({
            "fecha": pd.to_datetime(["2026-01-02", "2026-01-09", "2026-01-23"]),
            "wk_end": pd.to_datetime(["2026-01-02", "2026-01-09", "2026-01-23"]),
            "price_clean": [100.0, 102.0, 104.0],
            "eps": [10.0, 10.5, 12.0],
        })

        changes = app.variaciones_semanales_sp500(weekly)

        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["date"], "2026-01-09")
        self.assertAlmostEqual(changes[0]["price_pct"], 2.0)
        self.assertAlmostEqual(changes[0]["eps_pct"], 5.0)


    def test_banda_pg_forward_usa_meses_comparables_y_prioriza_factset(self):
        series = [
            {"date": "1979-01-01", "source": "Yardeni", "price": 100, "eps": 10, "pe": 8},
            {"date": "1988-01-01", "source": "FED / LSEG", "price": 100, "eps": 10, "pe": 10},
            {"date": "1988-02-01", "source": "FED / LSEG", "price": 110, "eps": 10, "pe": 11},
            {"date": "1988-03-01", "source": "FED / LSEG", "price": 120, "eps": 10, "pe": 12},
            {"date": "1988-04-01", "source": "FED / LSEG", "price": 130, "eps": 10, "pe": 13},
            {"date": "1988-05-01", "source": "FED / LSEG", "price": 140, "eps": 10, "pe": 14},
            {"date": "1988-06-01", "source": "FED / LSEG", "price": 150, "eps": 10, "pe": 15},
            {"date": "1988-06-30", "source": "FactSet", "price": 300, "eps": 10, "pe": 30},
            {"date": "1988-07-14", "source": "FactSet", "price": 400, "eps": 10, "pe": 40},
            {"date": "1988-07-28", "source": "FactSet", "price": 500, "eps": 10, "pe": 50},
            {"date": "1988-08-01", "source": "FED / LSEG", "price": 180, "eps": 10, "pe": 18},
            {"date": "1988-09-01", "source": "FED / LSEG", "price": 190, "eps": 10, "pe": 19},
            {"date": "1988-10-01", "source": "FED / LSEG", "price": 200, "eps": 10, "pe": 20},
            {"date": "1988-11-01", "source": "FED / LSEG", "price": 210, "eps": 10, "pe": 21},
            {"date": "1988-12-01", "source": "FED / LSEG", "price": 220, "eps": 10, "pe": 22},
        ]

        banda = app.construir_banda_pg_forward_sp500(series, 100)
        esperados = np.quantile([10, 11, 12, 13, 14, 30, 50, 18, 19, 20, 21, 22], [0.10, 0.50, 0.90])

        self.assertEqual(banda["count"], 12)
        self.assertEqual(
            [fila["date"] for fila in banda["series"]],
            [
                "1988-01-01", "1988-02-01", "1988-03-01", "1988-04-01",
                "1988-05-01", "1988-06-30", "1988-07-28", "1988-08-01",
                "1988-09-01", "1988-10-01", "1988-11-01", "1988-12-01",
            ],
        )
        self.assertEqual([fila["pe"] for fila in banda["series"]], [10, 11, 12, 13, 14, 30, 50, 18, 19, 20, 21, 22])
        self.assertEqual((banda["p10"], banda["p50"], banda["p90"]), tuple(round(x, 2) for x in esperados))
        self.assertEqual(
            (banda["price_p10"], banda["price_p50"], banda["price_p90"]),
            tuple(round(x * 100, 2) for x in esperados),
        )

    def test_descomposicion_geométrica_usa_fechas_observadas_y_cagr_multiplicativas(self):
        series = [
            {"date": "1979-01-01", "source": "Yardeni", "definition": "Operativo", "price": 100, "eps": 5, "pe": 20},
            {"date": "2000-01-01", "source": "FED / LSEG", "definition": "Consenso", "price": 200, "eps": 10, "pe": 20},
            {"date": "2025-11-21", "source": "FactSet", "definition": "Consenso FactSet", "price": 900, "eps": 40, "pe": 22.5},
            {"date": "2026-12-04", "source": "FactSet", "definition": "Consenso FactSet", "price": 1000, "eps": 50, "pe": 20},
        ]

        filas = app.descomponer_precio_eps_pg_sp500(series)
        uno = next(fila for fila in filas if fila["period"] == "1 año")
        largo = next(fila for fila in filas if fila["period"] == "Desde 1979")

        self.assertEqual(uno["from"], "2025-11-21")
        self.assertEqual(uno["elapsed_days"], 378)
        self.assertFalse(uno["crosses_definitions"])
        self.assertEqual(largo["from"], "1979-01-01")
        self.assertTrue(largo["crosses_definitions"])
        for fila in filas:
            dias = fila["elapsed_days"]
            precio = (1 + fila["price_cagr_pct"] / 100) ** (dias / 365.2425)
            eps = (1 + fila["eps_cagr_pct"] / 100) ** (dias / 365.2425)
            pe = (1 + fila["pe_cagr_pct"] / 100) ** (dias / 365.2425)
            self.assertAlmostEqual(precio, eps * pe, places=3)

    def test_reprocesa_el_historico_y_resuelve_semanas_duplicadas(self):
        resultado = app.procesar_datos_sp500()

        self.assertFalse(resultado["error"])
        self.assertGreater(resultado["count"], 400)
        self.assertEqual(
            resultado["latest"],
            pd.to_datetime(resultado["series"][-1]["date"]).strftime("%d/%m/%Y"),
        )
        # La captura FactSet avanza con nuevas publicaciones; validar coherencia temporal,
        # no fijar el test a la última semana disponible al momento de escribirlo.
        self.assertGreaterEqual(pd.to_datetime(resultado["latest"], dayfirst=True), pd.Timestamp("2026-12-10"))
        self.assertGreaterEqual(pd.to_datetime(resultado["report_date"], dayfirst=True), pd.Timestamp("2026-12-10"))
        self.assertIsInstance(resultado["market_date_verified"], bool)
        self.assertEqual(len({fila["date"] for fila in resultado["series"]}), len(resultado["series"]))
        self.assertEqual(resultado["metrics"]["price"], resultado["series"][-1]["price"])
        self.assertGreater(resultado["metrics"]["pairs"], 300)
        self.assertGreaterEqual(len(resultado["annual_pairs"]), 8)
        self.assertEqual(resultado["annual_stats"]["n"], len(resultado["annual_pairs"]))
        for anterior, siguiente in zip(resultado["annual_pairs"], resultado["annual_pairs"][1:]):
            self.assertEqual(anterior["to"], siguiente["from"])
        self.assertTrue(all(350 <= fila["days"] <= 380 for fila in resultado["annual_pairs"]))
        self.assertGreater(len(resultado["pe_window"]), 400)
        banda = resultado["valuation_band"]
        self.assertGreater(banda["count"], 400)
        self.assertEqual(banda["from"], "1988-01-29")
        self.assertEqual(banda["to"], max(fila["date"] for fila in resultado["series"] if fila["source"] == "FactSet"))
        self.assertLess(banda["p10"], banda["p50"])
        self.assertLess(banda["p50"], banda["p90"])
        self.assertGreater(banda["mean_5y"], 0)
        self.assertGreater(banda["mean_10y"], 0)
        self.assertGreaterEqual(banda["mean_5y_count"], 52)
        self.assertGreaterEqual(banda["mean_10y_count"], 100)
        banda_brecha = resultado["brecha_band"]
        self.assertGreater(banda_brecha["count"], 480)
        self.assertEqual(banda_brecha["from"], "1979-01-31")
        self.assertEqual(banda_brecha["to"], max(fila["date"] for fila in banda_brecha["series"]))
        historia_brecha = banda_brecha["series"]
        self.assertEqual(len(historia_brecha), banda_brecha["count"])
        self.assertIsNotNone(historia_brecha[0]["percentil"])
        self.assertAlmostEqual(historia_brecha[0]["percentil"], 50.0)
        self.assertEqual(historia_brecha[0]["stats_total"]["count"], 1)
        self.assertIsNotNone(historia_brecha[0]["stats_5y"]["p50"])
        self.assertIsNotNone(historia_brecha[0]["stats_10y"]["mean"])
        self.assertIsNotNone(historia_brecha[119]["percentil"])
        self.assertTrue(0 <= historia_brecha[-1]["percentil"] <= 100)
        self.assertIsNotNone(historia_brecha[-1]["p10"])
        self.assertIsNotNone(historia_brecha[-1]["p50"])
        self.assertIsNotNone(historia_brecha[-1]["p90"])
        self.assertEqual(banda_brecha["percentil"], historia_brecha[-1]["percentil"])
        eps_constante = banda["eps_constant"]
        for quantil in ("p10", "p50", "p90"):
            self.assertAlmostEqual(
                banda[f"price_{quantil}"] / eps_constante,
                banda[quantil],
                places=2,
            )
        descomposicion = {fila["period"]: fila for fila in resultado["decomposition"]}
        self.assertGreaterEqual(descomposicion["1 año"]["elapsed_days"], 350)
        self.assertLessEqual(descomposicion["1 año"]["elapsed_days"], 380)
        self.assertEqual(descomposicion["Desde 2000"]["from"], "2000-01-31")
        self.assertEqual(descomposicion["Desde 1979"]["from"], "1979-01-31")
        for fila in resultado["decomposition"]:
            dias = fila["elapsed_days"]
            precio = (1 + fila["price_cagr_pct"] / 100) ** (dias / 365.2425)
            eps = (1 + fila["eps_cagr_pct"] / 100) ** (dias / 365.2425)
            pe = (1 + fila["pe_cagr_pct"] / 100) ** (dias / 365.2425)
            self.assertAlmostEqual(precio, eps * pe, places=3)
        self.assertEqual(resultado["revisions"][0]["days"], 7)
        self.assertGreaterEqual(resultado["revisions"][0]["elapsed_days"], 7)
        self.assertEqual(resultado["revisions"][-1]["days"], 365)
        self.assertTrue(any(fila["p50"] is not None for fila in resultado["series"]))
        self.assertTrue(all({"date", "price", "eps", "pe"}.issubset(fila) for fila in resultado["series"]))
        self.assertTrue(all(not ({"realized_eps", "realized_pe", "realized_date"} & set(fila)) for fila in resultado["series"]))
        self.assertNotIn("realized_count", resultado)
        self.assertNotIn("P/E ex post", resultado["notes"])
        self.assertNotIn("EPS TTM", resultado["notes"])

    def test_parser_factset_reconoce_precio_objetivo_crecimiento_y_retorno(self):
        text = (
            "November 20, 2026. The forward 12-month P/E ratio for the S&P 500 is 17.1. "
            "The bottom-up target price for the S&P 500 is 9,099.54, which is 26.8% above "
            "the closing price of 7,175.83. For CY 2026, analysts are projecting earnings growth "
            "of 10.0%. For CY 2027, analysts are projecting earnings growth of 16.4%. "
            "The trailing 12-month P/E ratio is 23.7, which is below its 5-year average."
        )

        class FakePDF:
            pages = [types.SimpleNamespace(extract_text=lambda: text)]

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

        pdfplumber = types.ModuleType("pdfplumber")
        pdfplumber.open = lambda _content: FakePDF()
        with patch.dict(sys.modules, {"pdfplumber": pdfplumber}):
            row = app._parsear_informe_sp500(b"%PDF-test", app.date(2026, 11, 20))

        self.assertEqual(row["fecha"], "2026-11-20")
        self.assertEqual(row["forward_pe"], 17.1)
        self.assertEqual(row["sp500_price"], 7175.83)
        self.assertEqual(row["sp500_fwd_eps"], 419.64)
        self.assertNotIn("trailing_pe", row)
        self.assertNotIn("sp500_actual_eps", row)
        self.assertEqual(row["target_price_12m"], 9099.54)
        self.assertEqual(row["ret_12m_price_pct"], 26.8)
        self.assertEqual(row["g_cy0"], 10.0)
        self.assertEqual(row["g_cy1"], 16.4)
        self.assertLessEqual(abs(row["target_return_gap_pp"]), 0.35)

    def test_parser_factset_reconoce_el_informe_semanal_del_11_12_2026(self):
        text = (
            "December 11, 2026. The forward 12\u2011month P/E ratio for the S&P 500 is 16.6. "
            "On December 10, the bottom-up target price for the S&P 500 was 9,045.40, "
            "which was 28.4% above the closing price of 7,046.57."
        )

        class FakePDF:
            pages = [types.SimpleNamespace(extract_text=lambda: text)]

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

        pdfplumber = types.ModuleType("pdfplumber")
        pdfplumber.open = lambda _content: FakePDF()
        with patch.dict(sys.modules, {"pdfplumber": pdfplumber}):
            row = app._parsear_informe_sp500(b"%PDF-test", app.date(2026, 12, 11))

        self.assertEqual(row["fecha"], "2026-12-11")
        self.assertEqual(row["fecha_precio"], "2026-12-10")
        self.assertEqual(row["forward_pe"], 16.6)
        self.assertEqual(row["sp500_price"], 7046.57)
        self.assertEqual(row["sp500_fwd_eps"], 424.49)
        self.assertEqual(row["target_price_12m"], 9045.40)
        self.assertAlmostEqual(row["ret_12m_price_pct"], 28.4, places=1)

    def test_fecha_precio_factset_reconoce_fecha_de_referencia_y_no_la_infiere(self):
        fecha = app._fecha_precio_informe_sp500(
            "EPS estimates reflect values as of Dec. 3",
            app.date(2026, 12, 4),
        )
        sin_referencia = app._fecha_precio_informe_sp500(
            "December 4, 2026. Forward P/E is 17.5. Closing price of 7,405.98.",
            app.date(2026, 12, 4),
        )
        self.assertEqual(fecha, "2026-12-03")
        self.assertIsNone(sin_referencia)

    def test_parser_factset_reconoce_plantilla_antigua_2017_y_cierre_de_periodo(self):
        text = (
            "June 2, 2017. Valuation: The forward 12-month P/E ratio for the S&P 500 is 17.7. "
            "From March 31 through May 31, the value of the S&P 500 increased by 2.1% "
            "(to 2411.80 from 2362.72)."
        )

        class FakePDF:
            pages = [types.SimpleNamespace(extract_text=lambda: text)]

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

        pdfplumber = types.ModuleType("pdfplumber")
        pdfplumber.open = lambda _content: FakePDF()
        with patch.dict(sys.modules, {"pdfplumber": pdfplumber}):
            row = app._parsear_informe_sp500(b"%PDF-test", app.date(2017, 6, 2))

        self.assertEqual(row["fecha"], "2017-06-02")
        self.assertEqual(row["forward_pe"], 17.7)
        self.assertEqual(row["sp500_price"], 2411.80)
        self.assertEqual(row["price_source"], "period_end_close")
        self.assertEqual(row["sp500_fwd_eps"], 136.26)
        self.assertIsNone(row["target_price_12m"])

    def test_refresco_diario_registra_un_404_sin_alterar_el_historico(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_dias_chequeados.csv")
            pd.DataFrame({"fecha": ["2026-12-02"]}).to_csv(csv_path, index=False)
            respuesta = type("Respuesta", (), {"status_code": 404, "content": b""})()
            sesion = type("Sesion", (), {
                "headers": {},
                "update": lambda self, values: None,
                "get": lambda self, url, timeout: respuesta,
            })()
            with patch.object(app, "SP500_DAILY_SCAN_DAYS", 0), patch.object(app, "SP500_CSV", csv_path), patch.object(app, "SP500_CHECKS", checks_path), \
                    patch.object(app, "AHORA", app.datetime(2026, 12, 3, 18, 30, tzinfo=zona)), \
                    patch.object(app.requests, "Session", return_value=sesion):
                self.assertIsNone(app.actualizar_informes_sp500())
            checks = pd.read_csv(checks_path, keep_default_na=False)
            self.assertEqual(set(checks["sufijo"]), {"", "A", "B"})
            self.assertTrue((checks["dia"] == "2026-12-03").all())
            self.assertTrue((checks["status"].astype(str) == "404").all())
            self.assertTrue(checks["checked_at"].notna().all())
            self.assertEqual(pd.read_csv(csv_path).iloc[0]["fecha"], "2026-12-02")

    def test_refresco_factset_continua_despues_de_un_error_transitorio(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_dias_chequeados.csv")
            pd.DataFrame({"fecha": ["2026-12-01"]}).to_csv(csv_path, index=False)
            calls = []

            def get(self, url, timeout):
                calls.append(url)
                if len(calls) == 1:
                    raise app.requests.ConnectionError("timeout de prueba")
                return type("Respuesta", (), {"status_code": 404, "content": b""})()

            sesion = type("Sesion", (), {
                "headers": {},
                "update": lambda self, values: None,
                "get": get,
            })()
            with patch.object(app, "SP500_DAILY_SCAN_DAYS", 1), patch.object(app, "SP500_CSV", csv_path), patch.object(app, "SP500_CHECKS", checks_path), patch.object(app, "AHORA", app.datetime(2026, 12, 3, 18, 30, tzinfo=zona)), patch.object(app.requests, "Session", return_value=sesion):
                error = app.actualizar_informes_sp500()

            checks = pd.read_csv(checks_path, keep_default_na=False).set_index(["dia", "sufijo"])
            self.assertEqual(len(calls), 4)
            self.assertEqual(checks.loc[("2026-12-02", ""), "status"], "error")
            self.assertEqual(checks.loc[("2026-12-03", ""), "status"], "404")
            self.assertEqual(checks.loc[("2026-12-03", "A"), "status"], "404")
            self.assertEqual(checks.loc[("2026-12-03", "B"), "status"], "404")
            self.assertIn("timeout de prueba", error)
            self.assertEqual(pd.read_csv(csv_path).iloc[0]["fecha"], "2026-12-01")

    def test_refresco_factset_reintenta_un_404_reciente_y_captura_informe_nuevo(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_dias_chequeados.csv")
            pd.DataFrame({"fecha": ["2026-12-04"]}).to_csv(csv_path, index=False)
            pd.DataFrame([
                {
                    "dia": "2026-12-11", "sufijo": "", "status": "404", "parser_v": "v6",
                    "checked_at": "2026-12-11T20:30:00-03:00",
                }
            ]).to_csv(checks_path, index=False)
            calls = []

            def get(self, url, timeout):
                calls.append(url)
                if "EarningsInsight_121126.pdf?_ir_refresh=" in url:
                    return type("Respuesta", (), {"status_code": 200, "content": b"%PDF-test"})()
                return type("Respuesta", (), {"status_code": 404, "content": b""})()

            sesion = type("Sesion", (), {
                "headers": {},
                "update": lambda self, values: None,
                "get": get,
            })()
            fila = {
                "fecha": "2026-12-11", "sp500_price": 7046.57, "forward_pe": 16.6,
                "sp500_fwd_eps": 424.49, "target_price_12m": 9045.40,
                "ret_12m_price_pct": 28.4, "deep_parse": True,
            }
            with patch.object(app, "SP500_DAILY_SCAN_DAYS", 1), patch.object(app, "SP500_CSV", csv_path), \
                 patch.object(app, "SP500_CHECKS", checks_path), \
                 patch.object(app, "AHORA", app.datetime(2026, 12, 12, 15, 30, tzinfo=zona)), \
                 patch.object(app.requests, "Session", return_value=sesion), \
                 patch.object(app, "_parsear_informe_sp500", return_value=fila):
                self.assertIsNone(app.actualizar_informes_sp500())

            datos = pd.read_csv(csv_path)
            self.assertEqual(datos.iloc[-1]["fecha"], "2026-12-11")
            self.assertAlmostEqual(float(datos.iloc[-1]["forward_pe"]), 16.6)
            checks = pd.read_csv(checks_path, keep_default_na=False).set_index(["dia", "sufijo"])
            self.assertEqual(checks.loc[("2026-12-11", ""), "status"], "ok")
            self.assertEqual(sum("EarningsInsight_121126.pdf?_ir_refresh=" in url for url in calls), 1)
            self.assertTrue(any(url.endswith("EarningsInsight_121126A.pdf") for url in calls) is False)

    def test_barrido_factset_revisa_seis_semanas_aunque_haya_un_informe_reciente(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_dias_chequeados.csv")
            pd.DataFrame({"fecha": ["2026-12-04"], "url": [app.SP500_BASE_URL.format("120426")]}).to_csv(csv_path, index=False)
            llamadas = []

            def get(self, url, timeout):
                llamadas.append(url)
                return type("Respuesta", (), {"status_code": 404, "content": b""})()

            sesion = type("Sesion", (), {
                "headers": {},
                "update": lambda self, values: None,
                "get": get,
            })()
            with patch.object(app, "SP500_CSV", csv_path), \
                 patch.object(app, "SP500_CHECKS", checks_path), \
                 patch.object(app, "AHORA", app.datetime(2026, 12, 12, 15, 30, tzinfo=zona)), \
                 patch.object(app.requests, "Session", return_value=sesion):
                self.assertIsNone(app.actualizar_informes_sp500())

            self.assertTrue(
                any("EarningsInsight_110626.pdf?_ir_refresh=" in url for url in llamadas),
                "Debe revisar el viernes 06/11 aunque ya exista un informe al 04/12.",
            )
            self.assertTrue(
                any("EarningsInsight_120426.pdf?_ir_refresh=" in url for url in llamadas) is False,
                "El 04/12 ya está incorporado y no debe volver a descargarse.",
            )
            checks = pd.read_csv(checks_path)
            self.assertTrue(checks["dia"].min().startswith("2026-10-31"))
            self.assertEqual(checks["dia"].max(), "2026-12-12")

    def test_factset_reintenta_semanalmente_un_pdf_sin_match_de_la_misma_version(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_dias_chequeados.csv")
            pd.DataFrame({"fecha": ["2026-12-04"]}).to_csv(csv_path, index=False)
            pd.DataFrame([{
                "dia": "2026-12-12", "sufijo": "", "status": "sin_match",
                "parser_v": app.SP500_DAILY_PARSER_VERSION,
                "checked_at": "2026-12-01T15:30:00-03:00",
            }]).to_csv(checks_path, index=False)
            llamadas = []

            def get(self, url, timeout):
                llamadas.append(url)
                return type("Respuesta", (), {"status_code": 404, "content": b""})()

            sesion = type("Sesion", (), {
                "headers": {},
                "update": lambda self, values: None,
                "get": get,
            })()
            with patch.object(app, "SP500_DAILY_SCAN_DAYS", 0), \
                 patch.object(app, "SP500_CSV", csv_path), \
                 patch.object(app, "SP500_CHECKS", checks_path), \
                 patch.object(app, "AHORA", app.datetime(2026, 12, 12, 15, 30, tzinfo=zona)), \
                 patch.object(app.requests, "Session", return_value=sesion):
                self.assertIsNone(app.actualizar_informes_sp500())

            self.assertEqual(len(llamadas), 1)
            checks = pd.read_csv(checks_path, keep_default_na=False)
            self.assertEqual(int(checks.iloc[0]["status"]), 404)
            self.assertEqual(checks.iloc[0]["parser_v"], app.SP500_DAILY_PARSER_VERSION)

    def test_ultimo_chequeo_factset_parsea_fechas_con_y_sin_hora(self):
        with tempfile.TemporaryDirectory() as directorio:
            checks_path = os.path.join(directorio, "sp500_dias_chequeados.csv")
            pd.DataFrame({"dia": ["2026-11-28 00:00:00", "2026-12-04"]}).to_csv(checks_path, index=False)
            with patch.object(app, "SP500_CHECKS", checks_path):
                self.assertEqual(app.ultimo_dia_chequeado_sp500(), "04/12/2026")


    def test_pares_valuacion_usan_cinco_anos_fijos_no_superpuestos_y_anclan_al_ultimo_mes(self):
        meses = pd.period_range("1990-01", "2026-01", freq="M")
        fechas = meses.to_timestamp()
        t = np.arange(len(meses), dtype=float)
        pe = 17.0 + 3.5 * np.sin(t / 27.0) + 0.4 * np.cos(t / 7.0)
        precios = [100.0]
        for i in range(1, len(meses)):
            tasa = 0.004 + 0.00012 * (pe[i - 1] - 17.0) + 0.0015 * np.sin(i / 19.0)
            precios.append(precios[-1] * (1 + tasa))
        pe_frame = pd.DataFrame({"fecha": fechas, "forward_pe": pe})
        precio_frame = pd.DataFrame({"fecha": fechas, "precio": precios})
        resultado = app.analizar_pares_pe_retorno_precio_sp500(pe_frame, precio_frame)
        modelo = resultado["five_year"]

        self.assertEqual(modelo["n"], 7)
        self.assertEqual(modelo["years"], 5)
        self.assertEqual(modelo["points"][0]["start"], "1991-01")
        self.assertEqual(modelo["points"][-1]["end"], "2026-01")
        self.assertEqual(resultado["window_to"], "2026-01")
        for anterior, siguiente in zip(modelo["points"], modelo["points"][1:]):
            self.assertEqual(anterior["end"], siguiente["start"])
            self.assertEqual(
                (pd.Period(siguiente["end"], freq="M") - pd.Period(siguiente["start"], freq="M")).n,
                60,
            )

    def test_pares_valuacion_anualizan_el_retorno_de_precio_en_cinco_anos(self):
        meses = pd.period_range("2000-01", "2015-01", freq="M")
        fechas = meses.to_timestamp()
        pe = pd.DataFrame({"fecha": fechas, "forward_pe": np.linspace(10, 20, len(fechas))})
        precio = pd.DataFrame({
            "fecha": fechas,
            "precio": [100 * (1.10 ** (i / 12)) for i in range(len(fechas))],
        })
        resultado = app.analizar_pares_pe_retorno_precio_sp500(pe, precio)
        modelo = resultado["five_year"]
        self.assertEqual(modelo["n"], 3)
        self.assertAlmostEqual(modelo["points"][0]["annualized_pct"], 10.0, places=2)


    def test_base_historica_integra_yardeni_fed_lseg_y_factset(self):
        resultado = app.procesar_datos_sp500()
        fuentes = {fila["source"] for fila in resultado["series"]}
        self.assertIn("Yardeni", fuentes)
        self.assertIn("FED / LSEG", fuentes)
        self.assertIn("FactSet", fuentes)
        self.assertEqual(sum(fila["source"] == "Yardeni" for fila in resultado["series"]), 36)
        self.assertEqual(resultado["series"][0]["date"], "1979-01-31")
        self.assertEqual(resultado["price_series"][0]["date"], "1979-01-31")
        base = pd.read_csv(app.SP500_HISTORICO_CSV)
        self.assertEqual(len(base[(base["fuente"] == "Yardeni") & (base["rol"] == "control_solapamiento")]), 8)
        self.assertEqual(len(base[(base["fuente"] == "FED / LSEG · control de empalme") & (base["rol"] == "control_solapamiento")]), 113)
        self.assertNotIn("SEC", set(base["fuente"]))
        factset = [fila for fila in resultado["series"] if fila["source"] == "FactSet"]
        por_fecha = {fila["date"]: fila for fila in factset}
        self.assertEqual(len(por_fecha), len(factset))
        self.assertAlmostEqual(por_fecha["2021-04-23"]["pe"], 22.3, places=2)
        self.assertAlmostEqual(por_fecha["2021-04-23"]["eps"], 185.43, places=2)
        self.assertAlmostEqual(por_fecha["2021-12-10"]["price"], 4667.45, places=2)
        self.assertAlmostEqual(por_fecha["2021-12-10"]["eps"], 221.21, places=2)


    def test_backfill_se_detiene_y_guarda_cursor_ante_http_429(self):
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_factset_backfill_checks.csv")
            state_path = os.path.join(directorio, "sp500_factset_backfill_state.json")
            pd.DataFrame({"fecha": ["2017-06-09"]}).to_csv(csv_path, index=False)
            llamadas = []

            def get(url, headers, timeout):
                llamadas.append(url)
                return types.SimpleNamespace(status_code=429, content=b"")

            with patch.object(app, "SP500_CSV", csv_path), \
                 patch.object(app, "SP500_BACKFILL_CHECKS", checks_path), \
                 patch.object(app, "SP500_BACKFILL_STATE", state_path), \
                 patch.object(app.requests, "get", side_effect=get), \
                 patch.object(app.time, "sleep"):
                resultado = app.actualizar_backfill_factset_historico(max_dias=2, workers=1)

            self.assertTrue(resultado["rate_limited"])
            self.assertEqual(len(llamadas), 1)
            checks = pd.read_csv(checks_path)
            self.assertEqual(int(checks.iloc[0]["http_status"]), 429)
            self.assertEqual(checks.iloc[0]["status"], "error")
            with open(state_path, encoding="utf-8") as archivo:
                state = json.load(archivo)
            self.assertEqual(state["cursor_date"], "2017-06-08")
            self.assertFalse(state["complete"])
            self.assertTrue(state["rate_limited_until"])

    def test_refresco_diario_no_reintenta_backfill_historico_por_defecto(self):
        with patch.object(app, "actualizar_informes_sp500", return_value=None), \
             patch.object(app, "actualizar_series_valoracion_sp500", return_value=None), \
             patch.object(app, "procesar_datos_sp500", return_value={"ok": True}), \
             patch.object(app, "actualizar_tasa_ust10y_sp500", return_value=None), \
             patch.object(app, "actualizar_backfill_factset_historico") as backfill:
            resultado = app.preparar_datos_sp500(refrescar=True)

        self.assertEqual(resultado, {"ok": True})
        backfill.assert_not_called()

    def test_backfill_no_declara_completo_con_errores_429_en_cooldown(self):
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_factset_backfill_checks.csv")
            state_path = os.path.join(directorio, "sp500_factset_backfill_state.json")
            pd.DataFrame({"fecha": ["2017-06-09"]}).to_csv(csv_path, index=False)
            ahora = pd.Timestamp(app.AHORA)
            if ahora.tzinfo is None:
                ahora = ahora.tz_localize("America/Argentina/Buenos_Aires")
            checks = pd.DataFrame([
                {
                    "dia": "2017-06-08", "sufijo": "", "url": "https://example.test/429.pdf",
                    "http_status": 429, "status": "error", "parser_v": app.SP500_BACKFILL_PARSER_VERSION,
                    "fecha_informe": "", "precio": "", "forward_pe": "", "forward_eps": "",
                    "error": "HTTP 429", "checked_at": ahora.isoformat(),
                },
                {
                    "dia": "2017-06-07", "sufijo": "", "url": "https://example.test/sin-match.pdf",
                    "http_status": 200, "status": "sin_match", "parser_v": app.SP500_BACKFILL_PARSER_VERSION,
                    "fecha_informe": "", "precio": "", "forward_pe": "", "forward_eps": "",
                    "error": "PDF disponible, sin campos forward reconocibles.", "checked_at": ahora.isoformat(),
                },
            ])
            checks.to_csv(checks_path, index=False)
            with open(state_path, "w", encoding="utf-8") as archivo:
                json.dump({
                    "cursor_date": "2007-01-01", "min_date": "2007-01-01",
                    "parser_v": app.SP500_BACKFILL_PARSER_VERSION, "complete": True,
                    "dias_explorados_total": 3812, "rate_limited_until": "",
                }, archivo)

            with patch.object(app, "SP500_CSV", csv_path), \
                 patch.object(app, "SP500_BACKFILL_CHECKS", checks_path), \
                 patch.object(app, "SP500_BACKFILL_STATE", state_path), \
                 patch.object(app.requests, "get", side_effect=AssertionError("No debe repetir consultas en cooldown/sin_match")):
                resultado = app.actualizar_backfill_factset_historico(max_dias=0, workers=1)

            self.assertTrue(resultado["calendar_sweep_complete"])
            self.assertFalse(resultado["complete"])
            self.assertEqual(resultado["pending_errors"], 1)
            self.assertEqual(resultado["sin_match"], 1)
            self.assertEqual(resultado["reintentos"], 0)
            with open(state_path, encoding="utf-8") as archivo:
                state = json.load(archivo)
            self.assertTrue(state["calendar_sweep_complete"])
            self.assertFalse(state["complete"])
            self.assertEqual(state["pending_errors"], 1)

    def test_backfill_consulta_fecha_diaria_y_reanuda_sin_repetir(self):
        with tempfile.TemporaryDirectory() as directorio:
            csv_path = os.path.join(directorio, "sp500_forward_eps_full.csv")
            checks_path = os.path.join(directorio, "sp500_factset_backfill_checks.csv")
            state_path = os.path.join(directorio, "sp500_factset_backfill_state.json")
            pd.DataFrame({"fecha": ["2017-06-09"]}).to_csv(csv_path, index=False)
            urls = []
            def get(url, headers, timeout):
                urls.append(url)
                return types.SimpleNamespace(status_code=404, content=b"")
            with patch.object(app, "SP500_CSV", csv_path), \
                 patch.object(app, "SP500_BACKFILL_CHECKS", checks_path), \
                 patch.object(app, "SP500_BACKFILL_STATE", state_path), \
                 patch.object(app.requests, "get", side_effect=get):
                primero = app.actualizar_backfill_factset_historico(max_dias=2, workers=3)
                self.assertEqual(primero["dias_explorados"], 2)
                self.assertEqual(len(urls), 6)
                segundo = app.actualizar_backfill_factset_historico(max_dias=2, workers=3)
                self.assertEqual(segundo["dias_explorados"], 2)
                self.assertEqual(len(urls), 12)
            checks = pd.read_csv(checks_path)
            self.assertEqual(len(checks), 12)
            self.assertEqual(checks["dia"].nunique(), 4)
            self.assertTrue((checks["status"].astype(str) == "404").all())
            with open(state_path, encoding="utf-8") as archivo:
                state = json.load(archivo)
            self.assertEqual(state["cursor_date"], "2017-06-04")



    def test_pagina_spy_compara_fecha_y_pesos_del_fondo_con_el_xlsx(self):
        filas = [
            ("APPLE INC", "181 204 700", "7.80%"),
            ("NVIDIA CORP", "300 506 809", "5.41%"),
            ("MICROSOFT CORP", "92 598 302", "5.34%"),
            ("AMAZON.COM INC", "122 696 027", "4.14%"),
            ("BROADCOM INC", "59 522 850", "2.96%"),
            ("ALPHABET INC CL A", "73 418 146", "2.64%"),
            ("META PLATFORMS INC CLASS A", "27 612 910", "2.51%"),
            ("ALPHABET INC CL C", "59 826 720", "2.13%"),
            ("TESLA INC", "35 176 034", "1.76%"),
            ("BERKSHIRE HATHAWAY INC CL B", "23 047 127", "1.69%"),
        ]
        cuerpo = (
            "<table><thead><tr><th>Name</th><th>Shares Held</th><th>Weight</th></tr></thead><tbody>"
            + "".join(f"<tr><td>{n}</td><td>{q}</td><td>{w}</td></tr>" for n, q, w in filas)
            + "</tbody></table>"
        )
        texto_pagina = (
            "NAV NAV del fondo $731.66 as of 21 Dec 2026 "
            "Fund Top Holdings as of 18 Dec 2026"
        )
        pagina = app.extraer_top_holdings_spy(texto_pagina, [cuerpo])
        self.assertEqual(pagina["nav_fecha"], "2026-12-21")
        datos = {
            "fecha": "2026-12-18",
            "top_pesos": [7.80, 5.41, 5.34, 4.14, 2.96, 2.64, 2.51, 2.13, 1.76, 1.69],
        }
        self.assertEqual(pagina["fecha"], "2026-12-18")
        self.assertEqual(app.validar_top_holdings_spy(datos, pagina), 0.0)
        with self.assertRaisesRegex(RuntimeError, "no se publica una cartera desfasada"):
            app.validar_top_holdings_spy({**datos, "fecha": "2026-12-17"}, pagina)
        with self.assertRaisesRegex(RuntimeError, "no concilian"):
            app.validar_top_holdings_spy({**datos, "top_pesos": [x + 0.1 for x in datos["top_pesos"]]}, pagina)

class VigenciaHoldingsTests(unittest.TestCase):
    def test_acepta_fechas_independientes_qqq_sabado_y_spy_viernes(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        ahora = app.datetime(2026, 12, 21, 8, 0, tzinfo=zona)
        with patch.object(app, "AHORA", ahora):
            self.assertEqual(app.ult_cierre(), "2026-12-18")
            self.assertEqual(app.validar_vigencia_holdings("2026-12-18", "SPY"), 0)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-19", "QQQ"), 0)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-20", "QQQ"), 0)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-17", "SPY"), 1)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-17", "QQQ"), 1)

    def test_spy_acepta_composicion_antigua_sin_limite(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        ahora = app.datetime(2026, 12, 21, 20, 30, tzinfo=zona)
        with patch.object(app, "AHORA", ahora), patch.object(
            app, "ult_cierre", return_value="2026-12-21"
        ):
            self.assertEqual(app.validar_vigencia_holdings("2026-12-18", "SPY · State Street"), 1)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-17", "SPY · State Street"), 2)
            self.assertGreater(app.validar_vigencia_holdings("2026-12-10", "SPY · State Street"), 2)

    def test_actualizacion_usa_cache_qqq_validado_si_falla_fuente(self):
        with open(app.__file__, encoding="utf-8") as archivo:
            source = archivo.read()
        self.assertNotIn("max_sesiones", source)
        self.assertIn('validar_vigencia_holdings(fecha, f"SPY · {nombre}")', source)
        self.assertIn('validar_vigencia_holdings(fecha, f"QQQ · {nombre}")', source)
        self.assertIn('Q = resolver_qqq_actualizacion(raw, cache_previo)', source)
        self.assertIn('qqq_respaldo_error=Q.get("respaldo_error") or None', source)
        self.assertIn('def resolver_qqq_actualizacion(raw, cache_previo):', source)
        self.assertIn('return qqq_desde_cache(', source)
        self.assertIn("la consulta actual falló y se reintentará", source)
        self.assertNotIn("No se publica el caché anterior", source)
        self.assertIn("SPY: rutas oficiales no disponibles o rechazadas:", source)
        self.assertIn("QQQ: fuentes oficiales no disponibles o rechazadas:", source)
        ruta_workflow = os.path.join(os.path.dirname(app.__file__), ".github", "workflows", "actualizar.yml")
        with open(ruta_workflow, encoding="utf-8") as archivo:
            workflow = archivo.read()
        self.assertNotIn("max_sesiones", workflow)
        self.assertNotIn("ruedas = 1 if campo", workflow)

    def test_acepta_cualquier_antiguedad_y_rechaza_solo_fecha_futura(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        ahora = app.datetime(2026, 12, 12, 15, 30, tzinfo=zona)
        with patch.object(app, "AHORA", ahora):
            self.assertEqual(app.validar_vigencia_holdings("2026-12-11", "SPY"), 0)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-10", "SPY"), 1)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-09", "QQQ"), 2)
            self.assertEqual(app.validar_vigencia_holdings("2026-12-08", "QQQ"), 3)
            self.assertGreater(app.validar_vigencia_holdings("2026-12-01", "SPY"), 3)
            with self.assertRaisesRegex(RuntimeError, "posterior a hoy"):
                app.validar_vigencia_holdings("2026-12-13", "QQQ")

    def test_respaldo_qqq_reconstruye_cache_oficial_sin_limite_de_antiguedad(self):
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        ahora = app.datetime(2026, 12, 12, 15, 30, tzinfo=zona)
        payload = {
            "D": {
                "t": ["AAPL", "MSFT", "__QQQ_SIN_CLASIFICAR_OTRO"],
                "n": ["Apple Inc", "Microsoft Corp", "QQQ · sin clasificar (otro)"],
                "q": [60.0, 39.3, 0.5],
                "cq": 0.2,
            },
            "fechas": "<tr><td>QQQ · Invesco</td><td>08/12/26</td></tr>",
            "salvedades": "",
        }
        detalle = ("API al 28/12 sin conciliar Alphabet A/C | CSV redirigido | " + ("diagnóstico " * 20)).strip()
        with patch.object(app, "AHORA", ahora):
            q = app.qqq_desde_cache(payload, detalle)
            self.assertEqual(q["fecha"], "2026-12-08")
            self.assertAlmostEqual(float(q["w"].sum()), 99.8)
            self.assertAlmostEqual(q["ef"], 0.2)
            self.assertAlmostEqual(q["desconocido"], 0.5)
            self.assertEqual(q["respaldo_error"], detalle)
            self.assertEqual(q["errores_endpoint"], (detalle,))

    
    def test_resolver_qqq_actualizacion_conserva_composicion_validada_si_falla_fuente(self):
        cache = {"D": {"t": ["AAPL"]}}
        esperado = {"fecha": "2026-12-08", "respaldo_error": "timeout"}
        with patch.object(app, "qqq_desde_cache", return_value=esperado) as respaldo, \
             patch.object(app, "proc_qqq") as procesar:
            resultado = app.resolver_qqq_actualizacion(
                {"qqq": None, "qqq_err": "timeout de Invesco"}, cache
            )
        self.assertIs(resultado, esperado)
        respaldo.assert_called_once_with(cache, "timeout de Invesco")
        procesar.assert_not_called()

    def test_resolver_qqq_actualizacion_prioriza_composicion_actual(self):
        captura = (["AAPL"], ["Apple Inc."], [100.0], 0.0)
        esperado = {"fecha": "2026-12-25"}
        with patch.object(app, "proc_qqq", return_value=esperado) as procesar, \
             patch.object(app, "qqq_desde_cache") as respaldo:
            resultado = app.resolver_qqq_actualizacion({"qqq": captura}, {})
        self.assertIs(resultado, esperado)
        procesar.assert_called_once_with(*captura)
        respaldo.assert_not_called()




    @unittest.skipUnless(shutil.which("node"), "Node.js is required to validate VIX close boundaries")
    def test_volatilidad_limita_precios_al_ultimo_cierre_vix(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function volConstruirRetornoTotal(){")
        fin = source.index("\nfunction volMediana", inicio)
        funcion = source[inicio:fin]
        script = (
            "const VOL={series:{vix:[{date:'2026-12-18',value:20}]}};"
            "const SPX={daily_price_series:[{date:'2026-12-18',price:100},{date:'2026-12-21',price:110}],price_series:[]};"
            "const PX={a:{},f:[]};\n"
            + funcion
            + "\nconsole.log(JSON.stringify(volConstruirRetornoTotal().map(x=>x.date)));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), ["2026-12-18"])


    @unittest.skipUnless(shutil.which("node"), "Node.js is required to validate inclusive VIX threshold semantics")
    def test_volatilidad_umbral_inclusivo_incluye_el_valor_igual(self):
        source = leer_fuente_actualizar()
        inicio = source.index("const volVIXElevado=(")
        fin = source.index("\nfunction volActualizarFrecuencia()", inicio)
        funcion = source[inicio:fin]
        inicio_frecuencia = source.index("function volActualizarFrecuencia(){")
        fin_frecuencia = source.index("\nfunction volActualizarTablaPrincipal(){", inicio_frecuencia)
        frecuencia = source[inicio_frecuencia:fin_frecuencia]
        script = (
            "const nodos={volThreshold:{value:'50'},volThresholdShare:{textContent:''}};"
            "const $=id=>nodos[id];"
            "const volMuestras=[{value:49.9},{value:50},{value:50.1}];"
            "const volFmt=(v,d=1)=>Number.isFinite(v)?v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})+'%':'—';\n"
            + funcion + "\n" + frecuencia
            + "\nvolActualizarFrecuencia();"
            + "\nconsole.log(JSON.stringify({incluyeIgual:volVIXElevado(50,50),excluyeMenor:!volVIXElevado(49.9,50),texto:nodos.volThresholdShare.textContent}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertTrue(datos["incluyeIgual"], datos)
        self.assertTrue(datos["excluyeMenor"], datos)
        self.assertEqual(datos["texto"], "Mayor o igual a 50 · 67% (2/3)")
        inicio_tabla = source.index("function volActualizarTablaPrincipal(){")
        fin_tabla = source.index("\nfunction volDibujarDiferencial", inicio_tabla)
        tabla = source[inicio_tabla:fin_tabla]
        self.assertIn("Mayor ≥ '+u", tabla)
        self.assertIn("Menor < '+u", tabla)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to validate VIX grouping")
    def test_volatilidad_historicos_usa_bloques_vix_exhaustivos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function volBucketsConstruir(")
        fin = source.index("\nfunction volBucketsEstadistica", inicio)
        funcion = source[inicio:fin]
        script = (
            "const valores=[19.9,10,20,20,29.9,30,39.9,40,49.9,50,65];\n"
            + "const muestras=valores.map((value,index)=>({value,index}));\n"
            + funcion
            + "\nconst grupos=volBucketsConstruir(muestras);"
            + "\nconsole.log(JSON.stringify({"
            + "parametros:volBucketsConstruir.length,"
            + "grupos:grupos.map(g=>({label:g.label,short:g.short,range:g.range,n:g.rows.length,values:g.rows.map(x=>x.value)})),"
            + "total:grupos.reduce((n,g)=>n+g.rows.length,0),"
            + "valores:grupos.flatMap(g=>g.rows.map(x=>x.value)).sort((a,b)=>a-b)"
            + "}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        datos = json.loads(resultado.stdout)
        self.assertEqual(datos["parametros"], 1, datos)
        self.assertEqual(
            [g["label"] for g in datos["grupos"]],
            ["VIX hasta 20", "VIX superior a 20 y hasta 30", "VIX superior a 30 y hasta 40", "VIX superior a 40 y hasta 50", "VIX superior a 50"],
            datos,
        )
        self.assertEqual(
            [g["range"] for g in datos["grupos"]],
            ["VIX ≤ 20", "20 < VIX ≤ 30", "30 < VIX ≤ 40", "40 < VIX ≤ 50", "VIX > 50"],
            datos,
        )
        self.assertEqual([g["n"] for g in datos["grupos"]], [4, 2, 2, 2, 1], datos)
        self.assertEqual(datos["total"], len([19.9, 10, 20, 20, 29.9, 30, 39.9, 40, 49.9, 50, 65]), datos)
        self.assertEqual(datos["valores"], sorted([19.9, 10, 20, 20, 29.9, 30, 39.9, 40, 49.9, 50, 65]), datos)
        self.assertEqual(datos["grupos"][0]["values"], [19.9, 10, 20, 20], datos)
        self.assertEqual(datos["grupos"][1]["values"], [29.9, 30], datos)
        self.assertEqual(datos["grupos"][2]["values"], [39.9, 40], datos)
        self.assertEqual(datos["grupos"][3]["values"], [49.9, 50], datos)
        self.assertEqual(datos["grupos"][4]["values"], [65], datos)

    def test_validar_historico_volatilidad_exige_integridad_sin_limite_antiguedad(self):
        with self.assertRaisesRegex(RuntimeError, "Histórico VIX incompleto"):
            app.validar_historico_volatilidad({})

        vix_fechas = pd.bdate_range("1990-01-02", "2026-12-18")
        vix = [{"date": f.date().isoformat(), "value": 20.0} for f in vix_fechas]
        # Un payload legado puede incluir VXO; se ignora y no participa en la validación.
        legado = {"series": {"vix": vix, "vxo": [{"date": "1986-01-02", "value": 20.0}]}}
        # La última observación tiene más de dos ruedas de antigüedad y sigue siendo válida.
        ahora = DateTime(2026, 12, 28, 15, 30, tzinfo=app.ZoneInfo("America/Argentina/Buenos_Aires"))
        with patch.object(app, "AHORA", ahora):
            resumen = app.validar_historico_volatilidad(legado)
        self.assertEqual(set(resumen), {"vix"})
        self.assertLessEqual(resumen["vix"]["desde"], "1990-01-09")
        self.assertEqual(resumen["vix"]["hasta"], "2026-12-18")

        anterior = {
            "series": {"vix": vix, "vxo": [{"date": "1986-01-02", "value": 20.0}]},
            "sources": {"vix": {"from": "1990-01-02", "latest": "2026-12-18"},
                        "vxo": {"from": "1986-01-02", "latest": "2021-01-07"}},
            "updated_at": "2026-12-28T14:19:43-03:00",
        }
        actualizado = app.actualizar_historico_volatilidad(anterior, refrescar=False)
        self.assertEqual(set(actualizado["series"]), {"vix"})
        self.assertEqual(set(actualizado["sources"]), {"vix"})
        self.assertEqual(len(actualizado["series"]["vix"]), len(vix))


    def test_parsea_historico_vix_cboe_con_bom_y_encabezado_descriptivo(self):
        fechas_csv = pd.bdate_range("1990-01-02", periods=101)
        csv = "\ufeffCboe VIX historical data\n\ufeffDATE,OPEN,HIGH,LOW,CLOSE\n" + "\n".join(
            f"{f.month}/{f.day}/{f.year},20,21,19,{20 + i / 100}" for i, f in enumerate(fechas_csv)
        )
        filas = app._parsear_historico_volatilidad(csv)
        self.assertEqual(filas[0]["date"], "1990-01-02")
        self.assertEqual(len(filas), 101)
        self.assertNotIn("VXO", leer_fuente_actualizar())


    def test_volatilidad_homologa_tipografia_legible_en_graficos_y_tabla(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function volDibujarDiferencial(")
        fin = source.index("\nfunction volBucketsConstruir(", inicio)
        diferencial = source[inicio:fin]
        inicio = source.index("function volActualizarTablaPrincipal(){")
        fin = source.index("\nfunction volDibujarDiferencial(", inicio)
        grupos = source[inicio:fin]
        inicio = source.index("function volDibujarSerie(){")
        fin = source.index("\nfunction renderVolatilidad()", inicio)
        vix = source[inicio:fin]
        for bloque in (diferencial, vix):
            self.assertIn("tickfont:{size:12,color:'#D8CEE1'}", bloque)
            self.assertNotIn("tickfont:{size:8}", bloque)
        self.assertIn("font:{size:12}", diferencial)
        self.assertIn("font:{size:12}", vix)
        self.assertIn("volBucketsConstruir(volMuestras)", grupos)
        self.assertIn("Mayor ≥ '+u", grupos)
        self.assertIn("Menor < '+u", grupos)
        self.assertIn("vol-horizon-active", source)
        self.assertNotIn('id="volTableMode"', source)
        self.assertIn("#w #p8 #volMainTable th,#w #p8 #volMainTable td", source)
        self.assertIn("#w #p8 #volMainTable small{font-size:10px}", source)
        self.assertIn("font-size:11px", source[source.index("#w #p8 .vol-toolbar{"):source.index("</style>")])
        self.assertIn("#w #p8 .vol-footnote", source)

    def test_volatilidad_compara_promedios_por_umbral_dinamico_sin_heatmap(self):
        source = leer_fuente_actualizar()
        self.assertIn("Math.round(ultimaVIX.value)", source)
        inicio = source.index("function volActualizarTablaPrincipal(){")
        fin = source.index("\nfunction volDibujarDiferencial", inicio)
        tabla = source[inicio:fin]
        self.assertIn("const x=volBucketsEstadistica(observaciones,n),referencia=base[j];", tabla)
        self.assertEqual(tabla.count("volFmt(delta,1)"), 2)
        self.assertIn("volFmt(x.avg,1)", tabla)
        self.assertNotIn("volFmt(delta,0)", tabla)
        inicio_diferencial = source.index("function volDibujarDiferencial(")
        fin_diferencial = source.index("\nfunction volBucketsConstruir(", inicio_diferencial)
        diferencial = source[inicio_diferencial:fin_diferencial]
        self.assertIn("Diferencial frente al histórico: %{y:.1f}%", diferencial)
        self.assertIn("const conteo=volMuestras.filter(r=>volVIXElevado(r.value,u)).length", source)
        self.assertIn("total=volMuestras.length", source)
        self.assertIn("const VOL_HORIZONTES=[{n:1,label:'1 día'},{n:5,label:'1 semana'},{n:21,label:'1 mes'},{n:63,label:'3 meses'},{n:126,label:'6 meses'},{n:252,label:'1 año'},{n:504,label:'2 años'},{n:756,label:'3 años'},{n:1008,label:'4 años'},{n:1260,label:'5 años'},{n:2520,label:'10 años'}]", source)
        self.assertIn("function volActualizarBotonActual()", source)
        self.assertIn("boton.setAttribute('aria-pressed',actual?'true':'false')", source)
        self.assertIn('id="volThreshold"', source)
        self.assertNotIn("#volHeatmap", source)
        self.assertNotIn("VOL_TRAMOS", source)
        self.assertNotIn("VOL_UMBRALES", source)



class SonidoBienvenidaTests(unittest.TestCase):
    def test_sonido_se_solicita_al_iniciar_guino_y_no_queda_pendiente(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function animarRetratoIngreso()")
        fin = source.index("function cerrarBienvenida()", inicio)
        guino = source[inicio:fin]
        self.assertIn("retrato.classList.add('is-winking')", guino)
        self.assertLess(guino.index("reproducirSonidoGuino()"), guino.index("if(!guino||!retrato||movimientoReducido)"))
        self.assertIn("return sonido;", guino)
        self.assertIn("return Promise.all([sonido,animacion]);", guino)
        self.assertIn("movimientoReducido=!!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches", guino)

        inicio = source.index("function cerrarBienvenida()")
        fin = source.index("function avanzarCuentaInicio(", inicio)
        cierre = source[inicio:fin]
        self.assertIn("const animacionRetrato=animarRetratoIngreso();", cierre)
        self.assertNotIn("reproducirSonidoGuino(", cierre)
        self.assertNotRegex(cierre, r"if\s*\(\s*musicaPreferida")

        inicio = source.index("function reproducirSonidoGuino()")
        fin = source.index("const PISTAS_MUSICA=", inicio)
        sonido = source[inicio:fin]
        self.assertIn("sonidoGuino.volume=VOLUMEN_FINAL_SONIDO", sonido)
        self.assertIn("sonidoGuino.muted=false", sonido)
        self.assertIn("sonidoGuino.loop=false", sonido)
        self.assertIn("Promise.resolve(sonidoGuino.play())", sonido)
        self.assertIn("sonidoGuinoEmitido=true;", sonido)
        self.assertNotIn("sonidoGuinoEmitido=false;", sonido)
        self.assertIn("sonidoGuino.loop=true", source)
        self.assertIn("const preparacionSonidoGuino=(", source)
        self.assertIn("sonidoGuinoPreparado=true;", source)
        self.assertIn("preparacionSonidoGuino.then(iniciar,iniciar)", sonido)
        self.assertNotIn("prepararAudioLectura", source)
        self.assertNotIn("retirarPreparadoresAudioInicio", source)

class RespaldoSpyTests(unittest.TestCase):
    def payload(self):
        return {
            "schema": 1,
            "D": {
                "t": ["AAPL", "MSFT"],
                "n": ["Apple", "Microsoft"],
                "s": [50.0, 48.0],
                "sector": ["Tecnología de la información", "Tecnología de la información"],
                "bs": 1.5,
                "cs": 0.5,
            },
            "meta": {"fuentes": {
                "spy_efectiva": "2026-12-28",
                "spy_web_efectiva": "2026-12-28",
                "spy_nav_efectiva": "2026-12-28",
            }},
        }

    def test_respalda_spy_si_falla_la_captura_y_conserva_fechas_y_pesos(self):
        salida = app.resolver_spy_actualizacion(
            {"spy": None, "spy_web": None, "spy_err": "timeout de State Street"},
            self.payload(),
        )
        self.assertEqual(salida["fecha"], "2026-12-28")
        self.assertEqual(salida["pagina_efectiva"], "2026-12-28")
        self.assertEqual(salida["nav_fecha"], "2026-12-28")
        self.assertAlmostEqual(salida["w"]["AAPL"], 50.0)
        self.assertAlmostEqual(salida["w"]["MSFT"], 48.0)
        self.assertAlmostEqual(salida["w"]["BRK"], 1.5)
        self.assertAlmostEqual(salida["ef"], 0.5)
        self.assertAlmostEqual(salida["w"].sum() + salida["ef"], 100.0)
        self.assertIn("timeout de State Street", salida["respaldo_error"])

    def test_rechaza_respaldo_spy_que_no_cierra_al_cien(self):
        payload = self.payload()
        payload["D"]["s"] = [45.0, 48.0]
        with self.assertRaisesRegex(RuntimeError, "no concilia al 100%"):
            app.spy_desde_cache(payload, "fuente no disponible")

    def test_rechaza_respaldo_spy_sin_fecha_original_verificable(self):
        payload = self.payload()
        payload["meta"]["fuentes"]["spy_web_efectiva"] = "2026-12-27"
        with self.assertRaisesRegex(RuntimeError, "fechas efectivas verificables"):
            app.spy_desde_cache(payload, "fuente no disponible")


class RespaldoBrkTests(unittest.TestCase):
    def balance(self):
        texto = "\n".join([
            "CONSOLIDATED BALANCE SHEETS",
            "Assets",
            "Insurance and Other:",
            "Cash and cash equivalents * $ 36,034 $ 47,719",
            "Short-term investments in U.S. Treasury Bills ** $ 336,735 $ 321,434",
            "Railroad, Utilities and Energy:",
            "Cash and cash equivalents * $ 4,666 $ 4,158",
            "Liabilities",
            "Insurance and Other:",
            "Payable for purchases of U.S. Treasury Bills $ 20,489 $ 167",
            "CONSOLIDATED STATEMENTS OF EARNINGS",
            "Number of shares of common stock outstanding as of October 28, 2026:",
            "Class A 480,476 shares",
            "Class B 1,403,805,594 shares",
        ])
        return app.procesar_balance_brk(
            texto, 3, 2026,
            "https://www.berkshirehathaway.com/qtrly/3rdqtr26.pdf",
        )

    def paquete(self):
        balance = self.balance()
        cap = 2_000_000_000_000.0
        publicas = 1_000_000_000_000.0
        tickers = list(app.BRK_JAPON_TICKERS) + [f"T{i:02d}" for i in range(19)]
        pesos = pd.Series({ticker: 2.0 for ticker in tickers}, dtype=float)
        nombres = pd.Series({ticker: f"Empresa {ticker}" for ticker in tickers}, dtype=object)
        precio_a = 10_000.0
        precio_b = (
            cap - balance["acciones_clase_a"] * precio_a
        ) / balance["acciones_clase_b"]
        with patch.object(app, "ult_cierre", return_value="2026-12-29"):
            control = app.controlar_capitalizacion_brk(
                balance, precio_a, precio_b,
                "2026-12-29", "2026-12-29", "2026-12-29", cap,
            )
        japon = [
            {
                "ticker": ticker,
                "fecha_oficial": "2026-11-01",
                "fecha_cnbc": "2026-11-01",
                "fecha_precio": "2026-12-28",
                "fecha_fx": "2026-12-28",
            }
            for ticker in app.BRK_JAPON_TICKERS
        ]
        cash_net = float(balance["cash_neto"])
        return {
            "w": pesos,
            "n": nombres,
            "ef": cash_net / cap * 100,
            "pv": (cap - publicas - cash_net) / cap * 100,
            "fecha_efectivo": balance["fecha"],
            "f13": "2026-11-01",
            "f13p": "2026-11-14",
            "exc": [],
            "cap": cap,
            "pub": publicas,
            "cash": float(balance["cash_bruto"]),
            "cash_neto": cash_net,
            "balance": balance,
            "total_cnbc": None,
            "dif_total": None,
            "tipo_control": "holdings_x_price",
            "max_error_valor": 0.0,
            "lineas": len(tickers),
            "tickers_cnbc": tickers,
            "pub_cnbc": publicas,
            "pv_cnbc": (cap - publicas - cash_net) / cap * 100,
            "japon": japon,
            "japon_alertas": [],
            "japon_fecha": "2026-12-28",
            "japon_fecha_fx": "2026-12-28",
            "japon_reemplazos": 0,
            "control_capitalizacion": control,
        }

    def cache(self):
        return {
            "schema": 1,
            "BRK_POSICIONES": app.brk_para_cache(
                self.paquete(), "2026-12-29T18:30:00-03:00"
            ),
        }

    def test_respalda_captura_parcial_y_conserva_cortes_independientes(self):
        cache = self.cache()
        json.dumps(cache, ensure_ascii=False, allow_nan=False)
        with patch.object(app, "ult_cierre", return_value="2026-12-29"):
            salida = app.resolver_brk_actualizacion(
                {"brk": None, "brk_err": "timeout CNBC"},
                cache,
                self.balance(),
            )
        self.assertEqual(salida["f13"], "2026-11-01")
        self.assertEqual(salida["fecha_efectivo"], "2026-09-30")
        self.assertEqual(salida["japon_fecha"], "2026-12-28")
        self.assertEqual(salida["control_capitalizacion"]["fecha_cierre"], "2026-12-29")
        self.assertAlmostEqual(float(salida["w"].sum()), 50.0)
        self.assertIn("timeout CNBC", salida["respaldo_error"])

    def test_respalda_tabla_cnbc_parcial_sin_mezclar_contenido_actual(self):
        cache = self.cache()
        with patch.object(app, "ult_cierre", return_value="2026-12-29"), patch.object(
            app, "proc_brk", side_effect=RuntimeError("tabla CNBC incompleta")
        ):
            salida = app.resolver_brk_actualizacion(
                {"brk": (["<table>parcial</table>"], "captura nueva")},
                cache,
                self.balance(),
            )
        self.assertEqual(salida["f13"], "2026-11-01")
        self.assertEqual(salida["japon_fecha"], "2026-12-28")
        self.assertIn("tabla CNBC incompleta", salida["respaldo_error"])

    def test_rechaza_respaldo_brk_cuya_suma_no_cierra(self):
        cache = self.cache()
        cache["BRK_POSICIONES"]["pv"] += 1.0
        with patch.object(app, "ult_cierre", return_value="2026-12-29"):
            with self.assertRaisesRegex(RuntimeError, "no concilia"):
                app.brk_desde_cache(cache, "fallo CNBC")

    def test_rechaza_control_a_b_modificado_en_el_respaldo(self):
        cache = self.cache()
        cache["BRK_POSICIONES"]["control_capitalizacion"]["precio_clase_b"] += 1.0
        with patch.object(app, "ult_cierre", return_value="2026-12-29"):
            with self.assertRaisesRegex(RuntimeError, "control A\\+B"):
                app.brk_desde_cache(cache, "fallo CNBC")

    def test_sin_respaldo_valido_no_se_publica_una_captura_parcial(self):
        with self.assertRaisesRegex(RuntimeError, "no existe un paquete validado utilizable"):
            app.resolver_brk_actualizacion(
                {"brk": None, "brk_err": "timeout CNBC"},
                {"schema": 1},
                self.balance(),
            )


if __name__ == "__main__":
    unittest.main()
