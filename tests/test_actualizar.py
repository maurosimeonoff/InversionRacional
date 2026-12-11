import json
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
from unittest.mock import patch

import numpy as np
import pandas as pd

import actualizar as app


def leer_fuente_actualizar():
    with open(app.__file__, encoding="utf-8") as archivo:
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

    def test_enlace_compartido_no_sobrescribe_la_cartera_guardada(self):
        source = self.source
        self.assertIn("const CARTERA_SHARE_PARAM='cartera';", source)
        self.assertIn("parametros.getAll(CARTERA_SHARE_PARAM)", source)
        self.assertIn("if(valores.length!==1)return {estado:'invalido'};", source)
        self.assertIn("if(carteraCompartidaUrl.estado==='valido')return {...carteraCompartidaUrl.pesos};", source)
        self.assertIn("if(w.S!==base.S||w.Q!==base.Q||w.B!==base.B)marcarCarteraDirty();", source)
        self.assertNotIn("mostrarEstadoCarteraCompartida", source)

    def test_interfaz_no_ofrece_compartir_cartera_ni_mensaje_de_copia(self):
        source = self.source
        for elemento in ('id="sharePortfolio"', 'id="carteraShareStatus"', 'id="carteraShareFallback"'):
            self.assertNotIn(elemento, source)
        for funcion in ("compartirCartera", "copiarTextoCompartido", "mostrarEstadoCarteraCompartida"):
            self.assertNotIn(funcion, source)
        self.assertNotIn("Enlace copiado.", source)
        self.assertNotIn("#w #carteraShareStatus", source)

    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as archivo:
            cls.source = archivo.read()

    def test_render_cartera_no_depende_de_tabla_auxiliar_eliminada(self):
        self.assertNotIn('id="kp"', self.source)
        self.assertIn("const tablaKP=$('kp');if(tablaKP)tablaKP.innerHTML=", self.source)

    def test_presets_de_cartera_siguen_el_orden_de_comparativa(self):
        inicio = self.source.index('<section id="p1"')
        fin = self.source.index('<section id="p2"', inicio)
        cartera = self.source[inicio:fin]
        ids = ["applyOpt", "restore", "equalWeights", "spy100", "qqq100", "brk100"]
        posiciones = [cartera.index(f'id="{identificador}"') for identificador in ids]
        self.assertEqual(posiciones, sorted(posiciones))
        for etiqueta in ("Óptimo", "Cartera", "Igual", ">SPY</button>", ">QQQ</button>", ">BRK</button>"):
            self.assertIn(etiqueta, cartera)

    def test_exportacion_csv_de_cartera_eliminada_y_auditoria_de_ganancias_conservada(self):
        self.assertNotIn('id="tfExportCSV"', self.source)
        self.assertNotIn("function exportarCSVTablaCartera(", self.source)
        self.assertNotIn("tf-export", self.source)
        self.assertIn('id="tfExtraColumnsToggle"', self.source)
        self.assertIn('id="spxExportCSV"', self.source)
        self.assertIn("@media(min-width:761px){#w #p1 .tf-actions{display:none!important}}", self.source)

    def test_detalle_se_puebla_antes_de_renderizar_los_graficos(self):
        inicio = self.source.index("function render(){")
        fin = self.source.index("let q=0", inicio)
        render = self.source[inicio:fin]
        self.assertIn("const c=calc(),detalle=renderDetalle(c);", render)
        self.assertLess(render.index("renderDetalle(c);"), render.index("Plotly.react('g2'"))
        self.assertIn("tabla.innerHTML=", self.source)
        detalle = self.source[self.source.index("function renderDetalle(c)"):self.source.index("function render(){")]
        self.assertIn("Sin posiciones para la asignación actual.", detalle)


    def test_boton_limpiar_y_enlaces_ir_en_simbolos(self):
        source = self.source
        self.assertIn('>Limpiar</button>', source)
        self.assertIn('<div class="table-index-head">', source)
        self.assertIn("const hayAlgoParaLimpiar=Boolean(", source)
        self.assertIn("(hayAlgoParaLimpiar?'':' disabled')", source)
        self.assertIn(".table-index-head button:disabled{opacity:.38;cursor:not-allowed}", source)
        self.assertNotIn('>Restablecer</button>', source)
        self.assertIn('info.get("irWebsite")', source)
        self.assertIn('class="ticker-ir"', source)
        self.assertIn('D.ir?.[D.t[i]]', source)
        self.assertIn('resultado[ticker] is None', source)
        self.assertIn('__SIN_IR__', source)
        self.assertIn("#w .tf th:nth-child(4),#w .tf td:nth-child(4){width:7%}", source)
        self.assertIn("#w .tf th:nth-child(5),#w .tf td:nth-child(5){width:22%}", source)
        self.assertIn("#w .tf tbody tr{height:31px}", source)
        self.assertIn("white-space:nowrap;overflow:hidden;text-overflow:ellipsis", source)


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


    def test_consolidado_adapta_anillo_y_etiquetas_al_panel_angosto(self):
        source = self.source
        self.assertIn("function donutLabelSize(id,cantidad=1,labels=[])", source)
        self.assertIn("const diametro=Math.min(w*.58,h*.68);", source)
        self.assertIn("return Math.max(9.5,Math.min(11.5,ancho/48));", source)
        self.assertIn("automargin:true", source)
        self.assertIn("infoIndustria,donutLabelSize('g3',lb.length,lb))", source)
        self.assertIn("infoSector,donutLabelSize('g3',lb.length,lb))", source)

    def test_no_aplica_no_se_muestra_en_consolidado(self):
        inicio = self.source.index("function render(){")
        fin = self.source.index("let q=0", inicio)
        render = self.source[inicio:fin]
        self.assertIn("if(r.sector==='No aplica')return;", render)
        self.assertNotIn("r.sector==='No aplica'?'Otros'", render)
        self.assertNotIn("clasesSector.push('Otros')", render)


    def test_cartera_permite_entrar_a_fuente_y_volver_al_estado_anterior(self):
        source = self.source
        self.assertIn('id="drillBack"', source)
        self.assertIn("aplicarPesosPreset({S:100,Q:0,B:0},'spy100')", source)
        self.assertIn("aplicarPesosPreset({S:0,Q:100,B:0},'qqq100')", source)
        self.assertIn("aplicarPesosPreset({S:0,Q:0,B:100},'brk100')", source)
        self.assertIn("function volverExploracion()", source)
        self.assertIn("function entrarSector(sector)", source)
        self.assertIn("conectarClick('g3'", source)
        self.assertIn("$('drillBack').onclick=volverExploracion", source)

    def test_sector_abre_industrias_del_universo_y_peso_actual(self):
        source = self.source
        self.assertIn("conectarClick('g3'", source)
        self.assertIn("function entrarSector(sector)", source)
        self.assertIn("const porIndustria=new Map()", source)
        self.assertIn("scopeRows=sectorDrill?c.all.filter(r=>r.sector===sectorDrill):c.all", source)
        self.assertIn("const valorTotal=r=>r.T,valorFuente=(r,k)=>r[k]", source)
        self.assertIn("const industria=r.industria&&r.industria!=='—'?r.industria:'Sin industria informada'", source)
        self.assertIn("const lb=filasPie.map(g=>g.l),vl=filasPie.map(g=>g.v)", source)
        self.assertIn("const cantidadConsolidado=Math.min(Math.max(1,Math.round(posiciones)||10),gruposIndustria.length)", source)
        self.assertIn("l:'Resto'", source)
        self.assertIn("if(sectorDrill){entrarIndustria(etiqueta);return;}", source)
        self.assertIn("const totalIndustria=acciones.reduce((a,r)=>a+r.T,0)", source)
        self.assertIn("100*r.T/totalIndustria", source)
        self.assertIn("const trazaAcciones=pie(etiquetasAcciones,pesosIndustria", source)
        self.assertIn("baseRows=industryDrill?sectorRows.filter", source)
        self.assertIn("function limpiarFiltrosExploracion()", source)

    def test_filtros_estan_integrados_en_los_encabezados_y_ordenan_por_final(self):
        source = self.source
        self.assertNotIn('id="tableTools"', source)
        self.assertNotIn('id="detailSearch"', source)
        self.assertIn("thTexto('Símbolo','q'", source)
        self.assertIn("thTexto('Empresa','empresa'", source)
        self.assertIn("thSelect('Sector',selectSector)", source)
        self.assertIn("thSelect('Industria',selectIndustria)", source)
        self.assertIn("thSelect('Fuentes',selectFuente)", source)
        for clave in ("S", "Q", "B", "T"):
            self.assertIn("thOrden('"+clave+"'", source)
            self.assertIn("min"+clave, source)
        self.assertIn("orden:'T',direccion:-1", source)

    def test_cobertura_queda_junto_a_posiciones_y_los_graficos_se_comprimen(self):
        source = self.source
        cartera = source[source.index('<section id="p1"'):source.index('<section id="p2"')]
        self.assertIn('class="weight-head-side"', cartera)
        self.assertIn('class="coverage-control"', cartera)
        self.assertIn('id="topCoverage" type="number" min="1" max="100" step="1"', cartera)
        self.assertIn('id="topCoverageRange" type="range" min="1" max="100" step="1"', cartera)
        self.assertIn("#w .weight-head-side .coverage-control{display:grid;grid-template-columns:72px 56px minmax(78px,1fr);", source)
        self.assertIn("#w .positions-control,#w .weight-head-side .coverage-control{grid-template-columns:72px 50px minmax(42px,1fr);gap:4px}", source)
        self.assertIn("justify-content:flex-end;height:25px;min-width:0;box-sizing:border-box;padding-right:2px;text-align:right", source)
        self.assertIn("#w .positions-control,#w .weight-head-side .coverage-control{height:25px;min-height:25px;box-sizing:border-box}", source)
        self.assertLess(cartera.index('id="topCoverage"'), cartera.index('<div id="g2">'))
        self.assertIn("$('topCoverageRange').oninput=e=>aplicarCobertura(e.target.value);", source)
        self.assertNotIn('id="tableTools"', cartera)
        self.assertIn("#w #p1>.gr{grid-template-columns:minmax(0,2fr) minmax(0,1fr)!important", source)
        self.assertIn("#w #p1>.gr>div:nth-child(2){overflow:hidden}", source)
        self.assertIn("#w #p1>.sc{flex:2 1 0!important", source)

    def test_concentracion_se_normaliza_al_nivel_explorado(self):
        source = self.source
        inicio = source.index("function render(){")
        fin = source.index("let q=0", inicio)
        render = source[inicio:fin]
        self.assertIn("const pesoSeleccionado=visibles.reduce((a,r)=>a+r.T,0);", render)
        self.assertIn("const concentracion=scopeTotal>0?fmtN(100*pesoSeleccionado/scopeTotal,0)+'%':'0%';", render)
        self.assertIn("industryDrill?'de la industria':sectorDrill?'del sector':'de la cartera'", render)
        self.assertIn("' '+referenciaConcentracion+'.';", render)

    def test_anillo_de_empresa_agrupa_excedente_para_evitar_desborde(self):
        source = self.source
        self.assertIn("Math.min(Math.max(1,Math.round(posiciones)||10),acciones.length,8)", source)
        self.assertIn("empresas destacadas", source)
        self.assertIn("agrupadas en Resto", source)

    def test_posiciones_permite_todo_el_universo_y_el_grafico_reduce_etiquetas(self):
        source = self.source
        self.assertNotIn("MAX_POSICIONES_GRAFICO", source)
        self.assertIn("const maxPosiciones=Math.max(1,visibleRows.length)", source)
        self.assertIn('id="topNRange" type="range" min="1" max="536"', source)
        self.assertIn("tickvals:etiquetasEje", source)
        self.assertIn("if(cantidad<=16)", source)
        self.assertIn("const acciones=visibleRows.slice().sort((a,b)=>b.T-a.T", source)
        self.assertIn("orientation:'h'", source)

    def test_filtro_sector_muestra_todos_guion_y_luego_alfabetico(self):
        source = self.source
        self.assertIn("a==='No aplica'?-1:b==='No aplica'?1:a.localeCompare(b,'es')", source)
        self.assertIn('<option value="">Todos</option>', source)
        self.assertIn("v==='No aplica'?'—':v", source)

    def test_numeracion_de_detalle_queda_centrada_verticalmente(self):
        self.assertIn("#w .tf td:first-child{vertical-align:middle!important;text-align:center!important}", self.source)

    def test_filtros_de_tabla_sincronizan_graficos_contadores_y_selector_sectorial(self):
        source = self.source
        self.assertIn("const visibleRows=(detalle?.filas||scopeRows).slice().sort(", source)
        self.assertIn("'+visibleRows.length+' activos", source)
        self.assertIn("""<div class="table-index-head"><span># '+filas.length+'</span>""", source)
        self.assertIn("entrarSector(valor);return;", source)
        self.assertIn('id="resetTableFilters"', source)
        self.assertIn("$('resetTableFilters').onclick=", source)
        self.assertIn("const filas=(renderDetalle(calc())?.filas||[])", source)
        self.assertIn("const porcentajeActivos=visibleRows.length?Math.round(100*cantidad/visibleRows.length):0", source)
        self.assertIn("'El '+porcentajeActivos+'% de los activos concentra el '", source)
        self.assertNotIn('class="table-tools-head"', source)
        self.assertIn("hayAlgoParaLimpiar=Boolean(", source)

    def test_posiciones_sin_tope_arbitrario_y_grafico_legible_hasta_el_universo(self):
        source = self.source
        cartera = source[source.index('<section id="p1"'):source.index('<section id="p2"')]
        self.assertIn('id="topN" type="number" min="1" max="536"', cartera)
        self.assertIn('id="topNRange" type="range" min="1" max="536"', cartera)
        self.assertIn("const maxEtiquetas=Math.min(cantidad,18)", source)
        self.assertIn("const fuenteEje=cantidad>80?9:10", source)
        self.assertNotIn("MAX_POSICIONES_GRAFICO", source)

    def test_ponderacion_refleja_el_peso_real_y_acumulado_dinamico(self):
        source = self.source
        self.assertIn("const valorTotal=r=>r.T,valorFuente=(r,k)=>r[k]", source)
        self.assertIn("range:[0,maxTotal/0.90]", source)
        self.assertIn("name:'Cobertura'", source)
        self.assertIn("acumulado.push(scopeTotal>0?100*acumuladoActual/scopeTotal:0)", source)
        self.assertIn("Cobertura: %{y:.1f}%", source)
        self.assertIn("title:{text:'Cobertura acumulada (%)',font:{size:13,color:'#D7B8FF'}}", source)
        self.assertIn("ticksuffix:'%'", source)
        self.assertIn("cliponaxis:true", source)
        self.assertIn("size:cantidad<=8?10:9", source)
        self.assertIn("tickfont:{size:13,color:'#D7B8FF'}", source)
        self.assertNotIn("name:'Acumulado'", source)
        self.assertNotIn("text:'Acumulado'", source)
        self.assertNotIn("orden descendente", source)

    def test_eje_cobertura_usa_marcas_enteras_en_pasos_de_25(self):
        source = self.source
        self.assertIn("const limiteEje=Math.max(25,Math.min(100,Math.ceil(maxAcumulado/25)*25))", source)
        self.assertIn("const marcasEje=[0,25,50,75,100].filter(v=>v<=limiteEje)", source)
        self.assertIn("tickvals:marcasEje,tickformat:'.0f',ticksuffix:'%'", source)
        self.assertNotIn("tickvals:[0,.25,.5,.75,1].map(v=>v*maxAcumulado)", source)
        self.assertNotIn("tickformat:'.1f'", source[source.index("yaxis2:{overlaying:'y'"):source.index("const detalleOrigen")])

    def test_filtro_numerico_se_aplica_al_confirmar_y_preserva_decimales(self):
        source = self.source
        inicio = source.index("$('tf').addEventListener('input'")
        fin = source.index("$('drillBack').onclick", inicio)
        eventos = source[inicio:fin]
        self.assertIn("if(!control||control.type!=='search')return;", eventos)
        self.assertIn("""e.target.matches('input[type="number"][data-filter]')""", eventos)
        self.assertIn("e.target.blur()", eventos)
        self.assertIn("input[data-filter],select[data-filter]", eventos)
        self.assertIn("const minimo=clave=>filtrosDetalle['min'+clave]===''?null:Number(filtrosDetalle['min'+clave])", source)
        self.assertNotIn("if(!control)return;const clave=control.dataset.filter,valor=control.value,pos=control.type==='search'?", eventos)

    def test_consolidado_inicia_en_macrocartera_y_funde_a_sectores(self):
        source = self.source
        render = source[source.index("function render(){"):source.index("let q=0")]
        self.assertIn("let vistaConsolidado='macro'", source)
        self.assertIn("const macroEtiquetas=['SPY','QQQ','BRK'],macroValores=[w.S,w.Q,w.B]", render)
        self.assertIn("vistaConsolidado==='macro'", render)
        self.assertIn("programarCambioAutomaticoConsolidado();", source)
        self.assertIn("},8000);", source)
        self.assertIn("consolidadoFadePendiente=true;", source)
        self.assertIn("consolidado-fade-out", source)
        self.assertIn("dibujarConsolidado([anilloMacro]", render)
        self.assertIn("botonConsolidado.hidden=false;", render)
        self.assertIn("No se pudo actualizar el gráfico Consolidado.", source)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the Consolidado view toggle")
    def test_flecha_consolidado_alterna_macro_y_sectores_repetidamente(self):
        source = self.source
        inicio = source.index("function alternarVistaConsolidado(){")
        fin = source.index("\nfunction volverExploracion", inicio)
        funcion = source[inicio:fin]
        script = (
            "let vistaConsolidado='macro',consolidadoAutoTimer=7,consolidadoAutoCompletado=false,consolidadoFadePendiente=false;"
            "const navStack=[];let dibujados=0;const window={clearTimeout(){}};const go=()=>dibujados++;"
            + funcion
            + ";alternarVistaConsolidado();const uno=vistaConsolidado;"
            + "alternarVistaConsolidado();const dos=vistaConsolidado;"
            + "alternarVistaConsolidado();console.log(JSON.stringify([uno,dos,vistaConsolidado,consolidadoAutoCompletado,consolidadoFadePendiente,dibujados]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), ["sectores", "macro", "sectores", True, True, 3])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the Consolidado automatic transition")
    def test_consolidado_cambia_automaticamente_solo_con_cartera_visible(self):
        source = self.source
        inicio = source.index("function programarCambioAutomaticoConsolidado(){")
        fin = source.index("\nfunction renderDetalle", inicio)
        funcion = source[inicio:fin]
        script = (
            "let vistaConsolidado='macro',consolidadoAutoCompletado=false,consolidadoAutoTimer=0,consolidadoFadePendiente=false;"
            "let tab=1,sectorDrill=null,industryDrill=null,callback=null,delay=0,dibujados=0;"
            "const $=id=>({classList:{contains:()=>false}});"
            "const window={setTimeout(fn,ms){callback=fn;delay=ms;return 23;}};const go=()=>dibujados++;"
            + funcion
            + ";programarCambioAutomaticoConsolidado();callback();"
            + "console.log(JSON.stringify([vistaConsolidado,consolidadoAutoCompletado,consolidadoFadePendiente,delay,dibujados]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), ["sectores", True, True, 8000, 1])

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test the welcome-to-macro transition")
    def test_consolidado_inicia_su_transicion_despues_de_la_bienvenida(self):
        source = self.source
        inicio = source.index("function programarCambioAutomaticoConsolidado(){")
        fin = source.index("\nfunction renderDetalle", inicio)
        funcion = source[inicio:fin]
        cierre_inicio = source.index("function cerrarBienvenida(){")
        cierre_fin = source.index("\nfunction avanzarCuentaInicio(ahora){", cierre_inicio)
        cierre = source[cierre_inicio:cierre_fin]
        self.assertIn("if(tab===1)programarCambioAutomaticoConsolidado();", cierre)
        self.assertLess(
            cierre.index("app.classList.remove('app-preparing')"),
            cierre.index("if(tab===1)programarCambioAutomaticoConsolidado();")
        )
        script = (
            "let vistaConsolidado='macro',consolidadoAutoCompletado=false,consolidadoAutoTimer=0,consolidadoFadePendiente=false;"
            "let tab=1,sectorDrill=null,industryDrill=null,preparando=true,callback=null,delay=0,dibujados=0;"
            "const $=id=>id==='w'?{classList:{contains:()=>preparando}}:null;"
            "const window={setTimeout(fn,ms){callback=fn;delay=ms;return 23;}};const go=()=>dibujados++;"
            + funcion
            + ";programarCambioAutomaticoConsolidado();const bloqueado=callback===null;"
            + "preparando=false;programarCambioAutomaticoConsolidado();const programado=typeof callback==='function';"
            + "callback();console.log(JSON.stringify([bloqueado,programado,delay,vistaConsolidado,consolidadoFadePendiente,dibujados]));"
        )
        resultado = subprocess.run([ "node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [True, True, 8000, "sectores", True, 1])

    def test_resumen_de_sector_y_categorias_usa_solo_activos_filtrados(self):
        source = self.source
        inicio = source.index("function render(){")
        fin = source.index("let q=0", inicio)
        render = source[inicio:fin]
        self.assertIn("new Set(visibleRows.filter(", render)
        self.assertIn("if(visibleRows.some(r=>r.l==='Efectivo'))", render)
        self.assertIn("if(visibleRows.some(r=>r.l==='Privados BRK'))", render)
        self.assertIn("clasesSector.push('Privados')", render)
        self.assertIn("Residual implícito de BRK; no es una valuación de negocios privados", source)
        self.assertIn("No hay activos para la selección actual.", render)

    def test_consolidado_muestra_cantidad_de_sectores_presentes_sin_fijar_11(self):
        inicio = self.source.index("function render(){")
        fin = self.source.index("let q=0", inicio)
        render = self.source[inicio:fin]
        self.assertIn("sectoresPresentes.size", render)
        self.assertIn("sectoresPresentes.size===1?'sector':'sectores'", render)
        self.assertNotIn("sectores GICS", render)


class SectoresGICSTests(unittest.TestCase):
    def test_color_inmobiliario_respeta_la_paleta_violeta_rosa_y_gris(self):
        source = leer_fuente_actualizar()
        self.assertIn("const COLORES_SECTOR=['#A100FF','#7500C0','#460073','#B455AA','#A055F5','#BE82FF','#DCAFFF','#E6DCFF','#FF50A0','#0041F0','#A2A2A0'];", source)
        self.assertNotIn("#00FFFF", source)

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
            pe_path = os.path.join(directorio, "sp500_forward_pe_lseg.csv")
            pd.DataFrame({
                "fecha": ["1990-01-01"],
                "forward_pe": [11.3],
                "fuente": ["fixture"],
            }).to_csv(pe_path, index=False)
            fechas = pd.date_range("1979-01-02", "2026-11-30", freq="B")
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

            with patch.object(app, "SP500_PRICE_CSV", price_path), patch.object(app, "SP500_FORWARD_PE_CSV", pe_path), patch.object(app, "_yf", return_value=FakeYahoo()), patch.object(app.requests, "Session", FakeSession):
                error = app.actualizar_series_valoracion_sp500()

            guardado = pd.read_csv(price_path)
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
            self.assertEqual(guardado.iloc[-1]["fecha"], (pd.Period(app.AHORA.date(), freq="M") - 1).to_timestamp().strftime("%Y-%m-%d"))
            self.assertEqual(len(guardado), len(esperado))
            self.assertAlmostEqual(guardado.iloc[0]["precio"], float(esperado.iloc[0]["Close"]))
            self.assertAlmostEqual(guardado.iloc[-1]["precio"], float(esperado.iloc[-1]["Close"]))
            self.assertTrue((guardado["precio"] > 0).all())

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
        for ticker, precio in (("SPY", 100), ("QQQ", 200), ("BRK-A", 300)):
            dividendos = np.zeros(60)
            ganancias = np.zeros(60)
            if ticker == "SPY":
                dividendos[40] = 1.25
            if ticker == "QQQ":
                ganancias[30] = 0.50
            activos[ticker] = pd.DataFrame(
                {
                    "Adj Close": np.full(60, precio),
                    "Close": np.full(60, precio),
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
            precios = app.bajar_precios(["SPY", "QQQ", "BRK-A"], app.NOMBRES_ETF, [])

        self.assertTrue(fake.kwargs["actions"])
        self.assertEqual(len(precios["a"]["SPY"]["c"]), 60)
        self.assertEqual(len(precios["a"]["SPY"]["d"]), 60)
        self.assertAlmostEqual(precios["a"]["SPY"]["c"][40], 100)
        self.assertAlmostEqual(precios["a"]["SPY"]["d"][40], 1.25)
        self.assertAlmostEqual(precios["a"]["SPY"]["v"][40] / precios["a"]["SPY"]["v"][39], 1.008125)
        self.assertAlmostEqual(precios["a"]["QQQ"]["v"][30] / precios["a"]["QQQ"]["v"][29], 1.001625)
        self.assertAlmostEqual(precios["a"]["BRK-A"]["v"][40] / precios["a"]["BRK-A"]["v"][39], 1.0)
        self.assertAlmostEqual(precios["retencion_dividendos"], 0.35)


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
        self.assertEqual(len([k for k in out["w"].index if k.startswith("__SPY_ESPECIAL_")]), 2)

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
                ["BABA.SW", "Alibaba", 20],
                ["7203.T", "Toyota", 20],
            ]
        )
        self.assertEqual(out["w"]["GOOG"], 60)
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
        self.assertAlmostEqual(out["w"]["__SPY_DIVIDENDOS_PENDIENTES"], 1)
        self.assertEqual(out["ef"], 0)
        self.assertAlmostEqual(out["bruto"], 100)
        self.assertAlmostEqual(out["peso_sin_tna_derivado"], 1)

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

        self.assertEqual(out["ef"], 1)
        self.assertEqual(out["w"]["__QQQ_FUTUROS"], 1)
        self.assertEqual(out["w"]["__QQQ_GARANTIAS"], 1)
        self.assertEqual(out["w"]["__QQQ_COLATERALES"], 1)
        self.assertEqual(out["w"]["__QQQ_EFECTIVO_SINTETICO"], 1)
        self.assertEqual(out["w"]["__QQQ_DIVISA"], 1.5)
        self.assertEqual(out["w"]["__QQQ_DIVIDENDOS_PENDIENTES"], 0.5)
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
        with self.assertRaisesRegex(RuntimeError, "negativos"):
            self.procesar([["AAPL", "Apple", "Equity", -1]])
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

    def test_derivados_solo_netea_contra_futuro_oficial_del_mismo_vencimiento(self):
        filas = [
            ["AAPL", "Apple Inc.", "Common Stock", 99.6],
            ["NQZ6", "CME E-Mini NASDAQ 100 Index Future", "Index Future", 0.2],
            ["", "CONTRA FUTURE FUTURE DEC 18 26", "Synthetic Cash", -0.2],
            ["USD", "CASH &amp; EQUIVALENTS", "Currency", 0.4],
        ]
        df = pd.DataFrame(filas, columns=["Ticker", "Empresa", "Tipo", "Weight"])
        df["Vencimiento"] = [None, "2026-12-18", "2026-12-18", None]
        out = app.proc_qqq(df, self.FECHA)

        self.assertAlmostEqual(out["w"]["__QQQ_FUTUROS"], 0)
        self.assertAlmostEqual(out["ef"], 0.4)
        self.assertAlmostEqual(out["bruto"], 100)

        df.loc[2, "Weight"] = -0.1
        with self.assertRaisesRegex(RuntimeError, "no coincide"):
            app.proc_qqq(df, self.FECHA)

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
        self.assertAlmostEqual(procesado["w"]["__QQQ_DIVIDENDOS_PENDIENTES"], residual)
        self.assertAlmostEqual(procesado["ef"], 0)
        self.assertEqual(procesado["desconocido"], 0)
        self.assertAlmostEqual(procesado["bruto"], 100)

        data["totalNumberOfHoldings"] += 1
        with self.assertRaisesRegex(RuntimeError, "recuento incompleto"):
            app._tabla_qqq_oficial(data)

    def test_api_usa_el_endpoint_oficial_de_holdings_y_no_otra_tabla(self):
        url = (
            "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
            "46090E103/holdings/fund?idType=cusip&productType=ETF"
        )
        self.assertTrue(app._es_api_qqq(url))
        self.assertFalse(app._es_api_qqq(url.replace("holdings/fund", "weightedHoldings/fund")))
        self.assertFalse(app._es_api_qqq(url.replace("46090E103", "QQQ")))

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
            "46090E103/holdings/fund?idType=cusip&productType=ETF"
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
        self.assertNotIn("loadType", get.call_args.args[0])
        headers = get.call_args.kwargs["headers"]
        self.assertEqual(headers["User-Agent"], app.UA_INVESCO)
        self.assertNotIn("Mozilla", headers["User-Agent"])
        self.assertIn("finanzas", headers["User-Agent"].lower())
        with self.assertRaisesRegex(RuntimeError, "recuento incompleto"):
            app._tabla_qqq_oficial(
                {"effectiveDate": self.FECHA, "totalNumberOfHoldings": 106, "holdings": holdings[:10]}
            )

    def test_qqq_prioriza_api_oficial_directa_sobre_navegador(self):
        async def run():
            return await app.qqq_total(object(), asyncio.get_running_loop())

        with patch.object(app, "qqq_api", return_value=("tabla", self.FECHA)) as api, patch.object(
            app, "qqq_web", side_effect=AssertionError("No debe abrir navegador si la API responde")
        ) as web:
            tabla, fecha = asyncio.run(run())

        self.assertEqual(tabla, "tabla")
        self.assertEqual(fecha, self.FECHA)
        api.assert_called_once()
        web.assert_not_called()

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
        self.assertIn('pg.get_by_text(re.compile(r"^See all holdings$", re.I)).last', source)
        self.assertIn("await boton.click(timeout=15000)", source)
        self.assertIn("boton.click()", source)
        self.assertIn("totalNumberOfHoldings", source)
        self.assertLess(source.index('await pg.goto(LANDINGS[0]'), source.index('pg.on("response", on_resp)'))
        self.assertLess(source.index('pg.on("response", on_resp)'), source.index('await boton.click(timeout=15000)'))
        self.assertIn('d.get_log("performance")  # descartar la respuesta inicial del top 10', source)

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

        out = app.proc_brk([tabla], self.cuerpo())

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
            app.proc_brk([parcial], self.cuerpo())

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
            app.proc_brk([inconsistente], self.cuerpo())

    def cuerpo(self):
        return (
            "Berkshire Cash as of November 1, 2026: $10 billion\n"
            "Excluding Rail Cash: $8 billion\n"
            "Berkshire Market Capitalization: $200 billion\n"
            "Holdings are as of November 1, 2026 and 13F filing on November 14, 2026\n"
            "except for: none. For more on Berkshire"
        )

    def tabla(self, total=100_000_000_000, posiciones=None):
        if posiciones is None:
            posiciones = [
                ["Apple Inc.", "AAPL", 60_000_000_000],
                ["Microsoft Corp.", "MSFT", 39_400_000_000],
                ["Preferred investment", "", 100_000_000],
            ]
        filas = [*posiciones, ["TOTAL", "", total]]
        return pd.DataFrame(filas, columns=["Company", "Symbol", "Value"]).to_html(index=False)

    def test_reconcilia_total_con_diferencia_aceptable_y_conserva_residual_bruto(self):
        out = app.proc_brk([self.tabla()], self.cuerpo())

        self.assertAlmostEqual(out["dif_total"], 0.5)
        self.assertAlmostEqual(out["pub"], 99_500_000_000)
        self.assertEqual(out["cash"], 10_000_000_000)
        self.assertAlmostEqual(out["pv"], (200_000_000_000 - 99_500_000_000 - 10_000_000_000) / 200_000_000_000 * 100)
        self.assertTrue(any(k.startswith("__BRK_SIN_TICKER_") for k in out["w"].index))

    def test_capitalizacion_sin_unidad_no_toma_la_b_de_berkshire_como_billones(self):
        cuerpo = self.cuerpo().replace(
            "Berkshire Market Capitalization: $200 billion",
            "Berkshire Market Capitalization: $200,000,000,000\n"
            "Berkshire Cash as of November 1, 2026: $10 billion",
        )
        out = app.proc_brk([self.tabla()], cuerpo)

        self.assertEqual(out["cap"], 200_000_000_000)
        self.assertAlmostEqual(out["ef"], 5)
        self.assertAlmostEqual(out["pv"], 45.25)

    def test_formatea_capitalizacion_en_mil_millones_legibles(self):
        self.assertEqual(
            app.fmt_mil_millones(1_245_800_902_047),
            "US$ 1,245.8 mil millones",
        )

    def test_extrae_variacion_trimestral_del_efectivo_bruto_y_neto(self):
        cuerpo = self.cuerpo().replace(
            "Berkshire Cash as of November 1, 2026: $10 billion",
            "Berkshire Cash as of Sep 30, 2026: $10 billion "
            "(Up 3.3% from Jun 30, 2026)",
        ).replace(
            "Excluding Rail Cash: $8 billion",
            "Excluding Rail Cash and Subtracting T-Bills Payable: $9 billion "
            "(Down 1.9% from Jun 30, 2026)",
        )
        out = app.proc_brk([self.tabla()], cuerpo)

        self.assertEqual(out["fecha_efectivo"], "2026-09-30")
        self.assertEqual(out["cash_neto"], 9_000_000_000)
        self.assertEqual(out["cash_cambio"], 3.3)
        self.assertEqual(out["cash_cambio_desde"], "2026-06-30")
        self.assertEqual(out["cash_neto_cambio"], -1.9)
        self.assertEqual(out["cash_neto_cambio_desde"], "2026-06-30")
        self.assertEqual(
            app.fmt_variacion(3.3, "2026-06-30"),
            " · +3.3% vs. 30/06/26",
        )

    def test_rechaza_tabla_parcial_total_ausente_y_diferencia_material(self):
        incompleta = self.tabla().replace("<td>TOTAL</td>", "<td>SUMMARY</td>")
        with self.assertRaisesRegex(RuntimeError, "incompleta") as cm:
            app.proc_brk([incompleta], self.cuerpo())
        self.assertIn("TOTAL filas=0", str(cm.exception))

        parcial = self.tabla(posiciones=[["Apple Inc.", "AAPL", 98_000_000_000]])
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            app.proc_brk([parcial], self.cuerpo())

        sin_nombre = self.tabla(posiciones=[["", "AAPL", 99_500_000_000]])
        with self.assertRaisesRegex(RuntimeError, "sin nombre de posición"):
            app.proc_brk([sin_nombre], self.cuerpo())

        desajustada = self.tabla(total=90_000_000_000)
        with self.assertRaisesRegex(RuntimeError, r"diferencia=10\.56%"):
            app.proc_brk([desajustada], self.cuerpo())

        esquema_nuevo = self.tabla().replace("Symbol", "Ticker")
        with self.assertRaisesRegex(RuntimeError, "Ticker"):
            app.proc_brk([esquema_nuevo], self.cuerpo())

    def test_excluye_metadatos_que_cnbc_agrega_despues_de_total(self):
        tabla = self.tabla().replace(
            "</table>",
            '<tr><td></td><td>Berkshire Market Capitalization:</td><td>$200 billion</td></tr>'
            '<tr><td>Berkshire Cash as of November 1, 2026:</td><td></td><td></td></tr>'
            '<tr><td>$10 billion (Up 3% from prior quarter)</td><td></td><td></td></tr>'
            '<tr><td>Excluding Rail Cash:</td><td></td><td></td></tr>'
            '<tr><td>$8 billion</td><td></td><td></td></tr></table>',
        )
        out = app.proc_brk([tabla], self.cuerpo())

        self.assertAlmostEqual(out["dif_total"], 0.5)
        self.assertEqual(out["pub"], 99_500_000_000)
        self.assertEqual(out["lineas"], 3)

    def test_rechaza_tickers_duplicados_y_valores_negativos(self):
        duplicada = self.tabla(
            total=100,
            posiciones=[["Apple Inc.", "AAPL", 50], ["Other Apple", "AAPL", 49.5]],
        )
        with self.assertRaisesRegex(RuntimeError, "repetidos"):
            app.proc_brk([duplicada], self.cuerpo())

        negativa = self.tabla(
            total=100,
            posiciones=[["Apple Inc.", "AAPL", 101], ["Other Inc.", "MSFT", -1]],
        )
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            app.proc_brk([negativa], self.cuerpo())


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
                patch.object(app, "procesar_resultados_brk", return_value={"periodo": "Q1 2027"}) as parsear:
            resultado = app.bajar_resultados_brk()

        self.assertEqual(resultado["periodo"], "Q1 2027")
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

    def test_convencion_numerica_usa_coma_miles_y_punto_decimal_en_todas_las_vistas(self):
        self.assertEqual(f"{1234567.89:,.2f}", "1,234,567.89")
        self.assertEqual(app.fmt_mil_millones(1_234_567_890_000), "US$ 1,234.6 mil millones")
        source = leer_fuente_actualizar()
        self.assertIn("new Intl.NumberFormat('en-US'", source)
        self.assertIn("locale:'en'", source)
        self.assertIn("separators:'.,'", source)
        self.assertIn("P/G forward: %{y:.1f}", source)
        self.assertIn("Precio · base 100", source)
        self.assertIn("tickformat:',.0f'", source)
        self.assertIn("ticksuffix:'%'", source)
        self.assertIn("symbol:'cross'", source)
        self.assertIn("margin:{l:34,r:54,t:14,b:cantidad>80?84:74}", source)
        self.assertIn("valor / 1e9:,.1f", source)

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
        payload = app.extraer_cache_pagina()
        html = app.renderizar_payload(payload)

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
        self.assertIn("const infoSector=gruposSector.map(g=>detalleOrigen(g));", html)
        self.assertNotIn("Aportes por origen:", html)
        self.assertIn("clasesSector.join(' + ')", html)
        self.assertIn("gruposIndustria.length===1?'industria':'industrias'", html)
        self.assertIn("slice.style.opacity=i===p.pointNumber?'1':'.22'", html)
        self.assertIn("Cobertura acumulada (%)',font:{size:13,color:'#D7B8FF'}", html)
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
        self.assertIn("feriados recurrentes y cierres anticipados de NYSE", html_cache)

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

        self.assertIn(f"const PAYLOAD_SHA256='{digest}'", html)
        self.assertIn(f"ultima_publicacion.json?v={digest}", html)
        self.assertIn("crypto.subtle.digest('SHA-256'", html)
        self.assertIn("fetch(PAYLOAD_URL,{credentials:'same-origin'})", html)
        self.assertIn("credentials:'same-origin'", html)
        self.assertIn("new TextDecoder('utf-8')", html)
        self.assertIn("Reintentar carga", html)
        self.assertIn("Ingresando automáticamente al terminar la lectura", html)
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


    def test_comparativa_usa_close_y_reinvierte_dividendos_netos(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function ser(k){")
        fin = source.index("\nfunction cart", inicio)
        funcion = source[inicio:fin]
        self.assertIn("const valores=o.v", funcion)
        self.assertIn("netDividend:true", funcion)
        self.assertIn("RETENCION_DIVIDENDOS = 0.35", source)
        self.assertIn("FRACCION_DIVIDENDO_NETA = 1.0 - RETENCION_DIVIDENDOS", source)
        self.assertIn("Close (splits) + distribuciones netas reinvertidas en fecha ex", source)
        self.assertIn("35% de retención supuesta", source)
        self.assertNotIn("No se descuenta una retención del 35%", source)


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


    def test_bienvenida_visible_desde_el_primer_pintado_y_cartera_oculta_hasta_ingresar(self):
        source = leer_fuente_actualizar()
        html = app.renderizar_payload(app.leer_cache())
        self.assertIn('<div class="fin-splash" id="finSplash"', html)
        self.assertIn('id="finSplashPortrait"', html)
        self.assertIn('id="finGuino"', html)
        self.assertNotIn('class="fin-wink-smile"', html)
        self.assertIn('media/warren-buffett.webp?v=20261205b', html)
        self.assertIn("Preparando una idea de Warren Buffett…", html)
        self.assertIn("#w.app-preparing>.nav,#w.app-preparing>.pages{visibility:hidden}", source)
        cita_inicio = source.index("const CITA_BUFFETT_ACTUAL=await (async function(){")
        cita_fin = source.index("if($('spxNotes'))", cita_inicio)
        cita = source[cita_inicio:cita_fin]
        self.assertNotIn("app.classList.remove('app-preparing')", cita)
        cierre_inicio = source.index("function cerrarBienvenida(){")
        cierre_fin = source.index("\nfunction avanzarCuentaInicio(ahora){", cierre_inicio)
        cierre = source[cierre_inicio:cierre_fin]
        self.assertIn("app.classList.remove('app-preparing')", cierre)
        self.assertLess(
            cierre.index("app.classList.remove('app-preparing')"),
            cierre.index("finSplash.classList.add('is-hidden')")
        )
        self.assertIn("finSplashCerrado?'Ingresando'", source)
        self.assertNotIn("finSplashEnter", source)
        self.assertIn("FIN_SPLASH_FADE_MS=1000", source)
        self.assertLess(source.index("window.setTimeout(iniciarCuentaInicio,180);"), source.index("if(typeof Plotly==='undefined')"))
        self.assertIn("Los gráficos no están disponibles en esta sesión.", source)
        self.assertIn("window.setTimeout(completarIngreso,PAUSA_FIN_GUINO_MS);", cierre)
        self.assertIn("const DURACION_CUADRO_GUINO_MS=90,PAUSA_FIN_GUINO_MS=120;", source)
        self.assertNotIn("finSplashIngresoManualDesde", source)

    def test_privados_directo_omite_bienvenida_y_selecciona_vista_antes_de_mostrarla(self):
        source = leer_fuente_actualizar()
        self.assertIn("ir:'/InversionRacional/privados'", source)
        self.assertIn("const entradaDirectaPrivados=rutaNumero()===4;", source)

        splash_inicio = source.index("function iniciarCuentaInicio(){")
        omision_inicio = source.index("if(entradaDirectaPrivados){", splash_inicio)
        omision_fin = source.index("function actualizarAntiguedad", omision_inicio)
        omision = source[omision_inicio:omision_fin]
        self.assertIn("finSplashCerrado=true;", omision)
        self.assertIn("retirarPreparadoresAudioInicio();", omision)
        self.assertIn("finSplash.remove()", omision)
        self.assertNotIn("reproducirSonidoInicio()", omision)

        inicio = source.index("actualizarAntiguedad();")
        fin = source.index("})();", inicio)
        arranque = source[inicio:fin]
        mostrar = arranque.index("show(rutaNumero(),false);")
        entrada_directa = arranque.index("if(entradaDirectaPrivados){", mostrar)
        self.assertLess(mostrar, entrada_directa)
        self.assertIn("app.classList.remove('app-preparing')", arranque[entrada_directa:])
        self.assertIn("iniciarMusicaPreferida();", arranque)

    def test_audio_inicio_no_deja_reproduccion_pendiente_y_reinicia_desde_cero(self):
        source = leer_fuente_actualizar()
        inicio = source.index("// El primer gesto durante la lectura inicia el reproductor en silencio y en bucle.")
        fin = source.index("const DURACION_CUADRO_GUINO_MS=90", inicio)
        audio = source[inicio:fin]
        self.assertIn("function prepararAudioLectura(event)", audio)
        self.assertIn("event.isTrusted", audio)
        self.assertIn("sonidoInicio.muted=true", audio)
        self.assertIn("sonidoInicio.play()", audio)
        self.assertIn("temporizador=window.setTimeout(finalizar,7000);", audio)
        self.assertIn("window.clearTimeout(temporizador);", audio)
        self.assertIn("sonidoInicioHabilitado=true", audio)
        self.assertIn("window.addEventListener('pointerdown',prepararAudioLectura", audio)
        self.assertIn("window.addEventListener('keydown',prepararAudioLectura", audio)
        self.assertIn("function reproducirSonidoInicio(alArrancar=()=>{})", audio)
        self.assertIn("sonidoInicio.currentTime=0", audio)
        self.assertIn("if(sonidoInicioEmitido)return Promise.resolve();", audio)
        self.assertIn("return new Promise(resolve=>", audio)
        self.assertIn("sonidoInicio.addEventListener('ended',finalizar", audio)
        cierre_inicio = source.index("function cerrarBienvenida(){")
        cierre_fin = source.index("\nfunction avanzarCuentaInicio(ahora){", cierre_inicio)
        cierre = source[cierre_inicio:cierre_fin]
        avance_inicio = source.index("function avanzarCuentaInicio(ahora){")
        avance_fin = source.index("\nfunction iniciarCuentaInicio", avance_inicio)
        avance = source[avance_inicio:avance_fin]
        self.assertIn("cerrarBienvenida();", avance)
        self.assertIn("if(finSplashRestante<=0)", avance)
        self.assertIn("const entradaSonido=reproducirSonidoInicio(arrancoSonido);", cierre)
        self.assertIn("then(animarRetratoIngreso);", cierre)
        self.assertIn("Promise.all([entradaSonido,animacionRetrato]).then(()=>", cierre)
        self.assertLess(cierre.index("const entradaSonido=reproducirSonidoInicio(arrancoSonido);"), cierre.index("Promise.all([entradaSonido,animacionRetrato]).then(()=>"))
        self.assertGreater(cierre.index("window.setTimeout(iniciarMusicaPreferida"), cierre.index("Promise.all([entradaSonido,animacionRetrato]).then(()=>"))
        self.assertIn("window.setTimeout(iniciarMusicaPreferida,PAUSA_MUSICA_POST_ENTRADA_MS);", cierre)
        self.assertIn("PAUSA_MUSICA_POST_ENTRADA_MS=600", source)
        self.assertIn("DURACION_CUADRO_GUINO_MS=90", source)
        self.assertIn("PAUSA_FIN_GUINO_MS=120", source)
        self.assertNotIn("fin-wink-smile", source)
        self.assertNotIn("sonidoInicioPendiente", audio)
        self.assertNotIn("AudioContext", audio)


    def test_resultados_brk_renderiza_con_datos_validados_sin_error_de_inicializacion(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function renderBrkFinanzas(){")
        fin = source.index("\nconst spxPeriod", inicio)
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
            "let llamadas=0,etiquetas=[];const Plotly={purge(){},react(id,trazas){"
            "if(id!=='brkFlow'||trazas[0].type!=='sankey')throw new Error('Sankey no generado');"
            "etiquetas=trazas[0].node.label;llamadas++;}};"
            + funcion
            + "renderBrkFinanzas();"
            "if(llamadas!==1||!elementos.brkFinSub.textContent.includes(BF.periodo))"
            "throw new Error('La vista de Berkshire no se completó');"
            "if(!etiquetas.some(x=>x.includes('+14%')))throw new Error('No se calcularon las variaciones de los nodos');"
            "const delta=elementos.brkFinSub.children.find(x=>x&&x.className&&x.className.indexOf('brk-delta-')===0);"
            "const variacion=(BF.actual.ingresos-BF.actual.gastos)/BF.actual.ingresos*100-(BF.anterior.ingresos-BF.anterior.gastos)/BF.anterior.ingresos*100;"
            "if(!delta||delta.className!==(variacion<0?'brk-delta-neg':variacion>0?'brk-delta-pos':'brk-delta-neutral'))throw new Error('No se coloreó el delta del margen operativo');"
            "if(!delta.textContent.endsWith('%)')||delta.textContent.includes('pp'))throw new Error('El delta del margen debe expresarse como porcentaje con precisión decimal');"
            "if(!elementos.brkFinNote.textContent.startsWith('Variación porcentual interanual.'))throw new Error('Falta aclarar la base interanual');"
        )
        subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)

    def test_musica_de_fondo_opcional_persistente_y_con_transiciones(self):
        source = leer_fuente_actualizar()
        self.assertIn('id="musicToggle"', source)
        self.assertIn('aria-pressed="false"', source)
        self.assertIn("ir_musica_fondo", source)
        self.assertIn("function siguientePistaMusica()", source)
        self.assertIn("function fundirMusica(", source)
        self.assertIn("Math.random()", source)
        self.assertIn("const CLAVE_MUSICA='ir_musica_fondo_v2',VOLUMEN_MUSICA=.022,CRUCE_MUSICA_MS=8000,DURACION_ENTRADA_MUSICA_MS=1800", source)
        self.assertIn("function volumenPistaMusica(pista)", source)
        self.assertIn("Math.pow(10,(-18-lufs)/20)", source)
        self.assertIn("Math.min(.035,Math.max(.015", source)
        self.assertIn("function prepararMusicaSilenciosa()", source)
        self.assertIn("function activarMusicaPreparada(", source)
        self.assertIn("boton.setAttribute('aria-pressed',activa?'true':'false');", source)
        self.assertIn("Math.max(0,Math.min(1,(ahora-inicio)/DURACION_ENTRADA_MUSICA_MS))", source)
        self.assertIn("Math.max(0,Math.min(1,(ahora-inicio)/duracion))", source)
        self.assertIn("function desbloquearMusicaLectura(event)", source)
        self.assertIn("preload='auto'", source)
        self.assertIn("audio.volume=0;audio.muted=true;", source)
        self.assertIn("audio.muted=false;", source)
        self.assertIn("audio.loop=true;", source)
        self.assertIn("musicaIntento", source)
        self.assertIn("musicaInicioSolicitado=true;", source)
        self.assertIn("window.addEventListener('pointerdown',desbloquearMusicaLectura", source)
        self.assertIn("window.addEventListener('keydown',desbloquearMusicaLectura", source)
        self.assertIn("colaMusica=PISTAS_MUSICA.filter(p=>p.nombre!==ultimaPistaMusica);", source)
        self.assertIn("if(musicaPreferida)detenerMusica(true);", source)
        self.assertIn("return valor===null?false:valor==='on';", source)
        self.assertIn("catch(e){return false;}})();", source)
        self.assertIn("https://huggingface.co/datasets/SoundSafari/Public-Domain-Music/resolve/main/HoliznaCC0%20-%20First%20Snow.mp3.mp3", source)
        self.assertIn("https://huggingface.co/datasets/SoundSafari/Public-Domain-Music/resolve/main/John%20Bartmann%20-%20Somewhere%20Nice.mp3", source)
        self.assertIn("https://huggingface.co/datasets/SoundSafari/Public-Domain-Music/resolve/main/John%20Bartmann%20-%20above-the-clouds-master.mp3", source)
        self.assertNotIn("Mellow Cafe Vibe", source)
        self.assertIn("if(audio.duration-audio.currentTime<=CRUCE_MUSICA_MS/1000+.5)fundirMusica();", source)
        self.assertIn("iniciarMusicaPreferida();", source)
        self.assertIn("const entradaSonido=reproducirSonidoInicio(arrancoSonido);\n  const animacionRetrato=Promise.race([inicioSonido,new Promise(r=>window.setTimeout(r,200))]).then(animarRetratoIngreso);\n  Promise.all([entradaSonido,animacionRetrato]).then(()=>{\n    window.setTimeout(iniciarMusicaPreferida,PAUSA_MUSICA_POST_ENTRADA_MS);", source)
        self.assertIn("PAUSA_MUSICA_POST_ENTRADA_MS=600", source)
        self.assertNotIn("const entradaSonido=reproducirSonidoInicio(arrancoSonido);\n  iniciarMusicaPreferida();", source)
    def test_bienvenida_sin_scroll_y_ayuda_contextual_cabe_en_una_pantalla(self):
        source = leer_fuente_actualizar()
        self.assertIn("body:has(#w.app-preparing)", source)
        self.assertIn("html:has(#w .fin-splash:not(.is-hidden))", source)
        self.assertIn("#w .fin-splash{overflow:hidden!important", source)
        self.assertIn("#w .screen-help-backdrop", source)
        self.assertIn("backdrop-filter:blur(9px)", source)
        self.assertIn("grid-template-rows:repeat(2,minmax(0,1fr))", source)
        self.assertIn("overflow:hidden", source)
        html = app.renderizar_payload(app.leer_cache())
        self.assertIn("Cartera", html)
        self.assertIn("Comparativa", html)
        self.assertIn("Resultados de Berkshire Hathaway", html)
        self.assertIn("Ganancias del S&P 500", html)
        self.assertIn("Más información sobre esta pantalla", html)
        self.assertIn('aria-label="Cerrar ayuda"', html)
        self.assertIn("screen-help-grid", html)
        self.assertNotIn('<section id="p3"', html)
        self.assertNotIn('id="nav3"', html)
        self.assertIn("autor.textContent='Warren Buffett'", source)
        self.assertIn("fin-splash-legal", source)
        self.assertIn('media/finance-welcome-bg.svg?v=20261208', source)
        self.assertIn("#w .fin-splash-content{position:relative;z-index:1;isolation:isolate", source)
        self.assertIn("Proyecto independiente y sin fines comerciales", html)
        self.assertIn("no constituye asesoramiento financiero", html)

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
        self.assertIn("Arrastrá la línea vertical", draw)
        self.assertIn("Rebalanceo:", draw)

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
            + "const uno=calcularOptimo(N-366,N-1);"
            + "console.log(JSON.stringify({llamados:llamados.length,amplio:amplio.short,"
            + "tres:tres.short,tresCorto:tres.shortSample,cinco:cinco.short,"
            + "uno:uno.short,train:tres.trainDays,test:tres.testDays,"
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
        self.assertTrue(ventana["uno"])
        self.assertEqual(ventana["llamados"], 3)
        self.assertGreaterEqual(ventana["train"], 2 * 365)
        self.assertGreaterEqual(ventana["test"], 0.5 * 365)
        self.assertIn("markowitz(window.first,window.trainLast,keys)", funciones)
        self.assertIn("short:trainDays<2*365.25||testDays<.5*365.25", funciones)

    def test_porcentaje_entrenamiento_modula_el_corte_sin_cambiar_el_rango(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function ventanaOptimizacion(a,b,series){")
        fin = source.index("\nfunction calcularOptimo", inicio)
        funcion = source[inicio:fin]
        script = (
            "const TS=Array.from({length:1001},(_,i)=>i*86400000);"
            "const C={trainPct:70};const N=TS.length;"
            "const series=[{s:0},{s:0},{s:0}];"
            + funcion
            + "\nconst set=p=>{C.trainPct=p;const r=ventanaOptimizacion(0,1000,series);return Math.round((r.trainLast-r.first)/(r.last-r.first)*100);};"
            + "console.log(JSON.stringify([set(70),set(80),set(60)]));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(resultado.stdout), [70, 80, 60])

    def test_comparativa_cabe_sin_scroll_vertical_interno(self):
        source = leer_fuente_actualizar()
        self.assertIn("#w #p2 .stats-overlay{", source)
        self.assertIn("grid-template-columns:minmax(0,1fr) clamp(278px,26cqw,420px)!important;", source)
        self.assertIn("grid-template-rows:minmax(0,1fr)!important;", source)
        self.assertIn("container-type:size;container-name:cmpstage", source)
        self.assertIn("grid-template-rows:auto minmax(0,1fr)!important;", source)
        self.assertIn("display:flex!important;flex-direction:column!important;width:auto!important;height:100%!important;", source)
        self.assertIn("position:relative!important;inset:auto!important;z-index:1!important;", source)
        self.assertNotIn("max-height:225px!important", source)
        self.assertIn("#w #p2 .chart-panel{", source)
        self.assertIn("#w #p2 .chart-panel #cch{", source)
        self.assertIn("ResizeObserver", source)
        self.assertIn("@container workspace (max-width:900px)", source)
        self.assertIn("#w #p2 .stats-overlay #ct th,#w #p2 .stats-overlay #ct td{", source)
        self.assertNotIn("panel.getBoundingClientRect().bottom", source[source.index("function drawMarkowitz(a,b){"):source.index("function sincronizarAplicarOptimo(){")])
        self.assertNotIn("result.basePoints.map", source)
        self.assertNotIn("result.frontier.map", source)

    def test_comparativa_inicializa_plotly_con_el_panel_visible_y_recupera_resize(self):
        source = leer_fuente_actualizar()
        self.assertIn("function programarComparativaVisible(redibujar=true){", source)
        self.assertIn("panel.getBoundingClientRect()", source)
        self.assertIn("caja.width<120||caja.height<160", source)
        self.assertIn("requestAnimationFrame(()=>requestAnimationFrame(intentar));", source)
        self.assertIn("if(n===2)programarComparativaVisible(true);", source)
        self.assertIn("else if(tab===2&&cmpOK)programarComparativaVisible(false);", source)
        self.assertIn("if(!grafico||!grafico._fullLayout){programarComparativaVisible(false);return;}", source)
        self.assertIn("El panel del gráfico no obtuvo dimensiones suficientes.", source)

    def test_encabezados_centrados_y_ayuda_delta_sin_leyenda_larga(self):
        source = leer_fuente_actualizar()
        self.assertIn("#ct th:not(:first-child){text-align:center}", source)
        self.assertNotIn('class="delta-help"', source)
        self.assertNotIn('id="deltaHint"', source)
        self.assertNotIn(".delta-help", source)
        self.assertNotIn(".delta-note", source)
        self.assertNotIn('<th class="delta-col">Δ</th>', source)
        self.assertNotIn('id="cmpDelta"', source)
        self.assertIn("Máx. caída", source)
        self.assertNotIn("Negociado promedio 60 ruedas (M USD)", source)
        self.assertNotIn("Negociado promedio 60 ruedas", source)
        self.assertNotIn("Correlación vs.", source)
        self.assertNotIn("metric-target", source)
        self.assertIn("Eficiencia", source)
        self.assertIn("['Retorno','ann',0,'%','Rendimiento anualizado compuesto',1]", source)
        self.assertIn("['Riesgo','dsd',0,'%','Volatilidad negativa anualizada',-1]", source)
        self.assertIn("['Eficiencia','rr',0,'%',", source)
        self.assertIn("(cagrPct/dsd-1)*100", source)
        self.assertIn("fm(valor,d,u,true)", source)
        self.assertNotIn("st.res[k][key]*100", source)
        self.assertNotIn("valores[key]*100", source)
        self.assertIn("metric-highlight", source)
        self.assertIn("#w #ct tr.metric-highlight td{font-weight:700}", source)
        self.assertNotIn("Beta vs.", source)
        self.assertNotIn("metric-target", source)
        self.assertNotIn("max-height:38px;overflow:hidden", source)
        self.assertIn('<div id="cf" class="cmp-panel-meta stats-context"></div>', source)
        self.assertNotIn('HISTÓRICO:', source)
        self.assertNotIn("cmp-meta-extra", source)
        self.assertNotIn('<div class="nt" id="cf">', source)
        self.assertIn("#w .cmp-meta{display:flex", source)
        self.assertNotIn('id="cd"', source)
        self.assertNotIn("Verde: mejor, amarillo: medio", source)

    def test_comparativa_muestra_metadatos_junto_a_cada_titulo_y_expande_graficos(self):
        source = leer_fuente_actualizar()
        self.assertIn('<div class="ctl cmp-toolbar" id="cc">', source)
        self.assertIn('<div class="section-head"><h1>Comparativa</h1><div class="sub">Evolución relativa, rendimiento y riesgo en un mismo período.</div></div>', source)
        self.assertIn('grid-template-rows:auto auto!important;', source)
        self.assertIn('class="cmp-toolbar-row cmp-toolbar-series"', source)
        self.assertIn("#w #p2 .chart-panel .date-controls .date-text", source)
        self.assertIn("#w #p2 .cmp-toolbar .cmp-delta select", source)
        self.assertNotIn('id="chartLegend"', source)
        self.assertNotIn('class="cmp-toolbar-row cmp-toolbar-settings"', source)
        self.assertNotIn('<div class="cmp-chart-head"><strong>Evolución relativa</strong>', source)
        self.assertIn('grid-template-columns:minmax(0,1fr) clamp(278px,26cqw,420px)!important;', source)
        self.assertIn('<div class="cmp-meta cmp-panel-head"><h2>RESULTADOS</h2><span id="cs" class="cmp-panel-meta" role="status" aria-live="polite"></span></div>', source)
        self.assertIn('<div class="stats-overlay">', source)
        self.assertIn('<div id="cf" class="cmp-panel-meta stats-context"></div>', source)
        self.assertIn('<div id="opt" hidden aria-hidden="true"></div>', source)
        self.assertNotIn('HISTÓRICO:', source)
        self.assertIn("#w .cmp-meta{display:flex;flex-direction:row", source)
        self.assertIn("flex-wrap:wrap;white-space:normal;overflow:visible", source)
        self.assertIn("#w #cf{max-width:none;overflow:visible;white-space:normal", source)
        self.assertIn("#w #p2 .opt-head{justify-content:flex-start;gap:8px;flex-wrap:nowrap}", source)
        self.assertIn("min-height:0;overflow:visible;text-overflow:clip;white-space:normal", source)
        self.assertIn("flex-direction:row;flex-wrap:wrap;align-items:baseline;justify-content:flex-start;gap:3px 7px", source)
        self.assertIn("#w #p2 .cmp-panel-meta{font-size:10.5px;line-height:1.3}", source)
        self.assertIn("#w #p2 .stats-overlay{", source)
        self.assertIn("width:auto!important;max-width:none!important;min-width:0!important;", source)
        self.assertIn("#w #p2 .chart-panel{", source)
        self.assertIn("margin:{l:margenIzquierdo,r:hayDelta?62:12,t:10", source)
        self.assertIn("const fuenteGrafico=Math.max(10,Math.min(14,anchoGrafico/145));", source)
        self.assertIn("edits:{shapePosition:true,axisTitleText:false}", source)
        self.assertNotIn("renderLegendComparativa", source)
        self.assertNotIn('id="chartLegend"', source)
        self.assertIn("const renderSelector=()=>", source)
        self.assertIn('id="chips"', source)
        self.assertIn("'+nmK(k)+' vs '+nmK(C.dB)+' %{customdata[0]:+,.0f}%", source)
        self.assertIn("const serieReferencia=C.dB?get(C.dB):null", source)
        self.assertNotIn("const serieSpy=ser('SPY')", source)
        self.assertIn("OB=['CG','EQ','SPY','QQQ','BRK-A']", source)
        self.assertIn("if(C.dA&&C.dA===C.dB)C.dB='';", source)
        self.assertIn("op.disabled=!!(C.dB&&op.value===C.dB)", source)
        self.assertIn("op.disabled=!!(C.dA&&op.value===C.dA)", source)
        self.assertIn("EQ:'Igual'", source)
        self.assertIn("fm(valor,d,u,true)", source)
        self.assertIn('width:clamp(66px,8cqw,92px)!important;min-width:66px!important;flex-basis:66px!important;', source)
        self.assertLess(source.index('id="dateFromText"'), source.index('id="dateToText"'))
        self.assertLess(source.index('id="dateToText"'), source.index('id="rangeControls"'))
        self.assertIn("fillcolor:'rgba(161,0,255,.09)'", source)
        self.assertIn("title:{text:'',subtitle:{text:''}}", source)
        inicio = source.index("function drawC(){")
        fin = source.index("function animarCartera", inicio)
        draw = source[inicio:fin]
        self.assertIn("Prueba '+(100-Number(C.trainPct))+'%: '", draw)
        self.assertIn("const inicioMetricas=usarPeriodoPrueba?splitIdx:ca;", draw)
        self.assertIn("st=stats(statsKeys,inicioMetricas,cb", draw)
        self.assertIn("(st.dias/365.25).toFixed(1)+' años'", draw)
        self.assertNotIn("st.n+' ruedas'", draw)
        inicio = source.index("function drawMarkowitz(a,b){")
        fin = source.index("function sincronizarAplicarOptimo(){", inicio)
        historic = source[inicio:fin]
        self.assertIn("formatoTramoComparativa(ventana.first,ventana.trainLast)", historic)
        self.assertIn("Rebalanceo: '+result.best.plan.label.toLowerCase()", historic)
        self.assertIn("historia completa y sin frecuencia de rebalanceo", historic)
        self.assertIn("Óptimo no recalculado al aplicar Portafolio", historic)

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
        self.assertIn("const base=Number(C.trainPct)===0?['CG','EQ','SPY','QQQ','BRK-A']:['OPT','CG','EQ','SPY','QQQ','BRK-A'];", source)
        self.assertNotIn("COMPOSICIÓN (%)", source)
        self.assertIn('<div class="cmp-meta cmp-panel-head"><h2>RESULTADOS</h2>', source)
        self.assertNotIn("' pp'", source)
        self.assertNotIn(" p.p.", source)
        self.assertNotIn(" pp)", source)
        self.assertIn("fm(valor,d,u,true)", source)
        self.assertIn('id="optWeightDonut"', source)
        self.assertIn("label:OPT_LABELS[k]||nmK(k),valor:Math.max(0,Number(result.best.weights[i])*100)", source)
        self.assertIn("type:'pie',hole:.68", source)
        self.assertIn("const leyenda=partes.map((x,i)=>{", source)
        self.assertIn("showlegend:false", source)
        self.assertIn("Asignación estimada para el tramo de ajuste", source)
        self.assertNotIn("fm(pesos[tipo][activos.indexOf(activo)]||0,1,'%')", source)
        self.assertIn("function serieCombinada(weights,keys,first,last,plan)", source)
        self.assertIn("searchMethod:'multi-start'", source)
        self.assertIn("Simulación retrospectiva; no es recomendación", source)
        self.assertIn("sesgo de supervivencia", source)
        self.assertNotIn("Equilibrado", source)
        self.assertIn("Óptimo no disponible:", source)
        self.assertIn("Rebalanceo:", source)
        self.assertIn("result.best.plan.label", source)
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

    def test_periodo_1d_usa_las_dos_ultimas_ruedas_y_periodos_se_anclan_al_ultimo_cierre(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function aplicarPeriodo(periodo,redraw=true){")
        fin = source.index("\nfunction aplicarFechas", inicio)
        funcion = source[inicio:fin]
        self.assertIn("cb=N-1;", funcion)
        self.assertIn("periodo==='1d')ca=Math.max(0,N-2", funcion)
        self.assertIn("new Date(PX.f[N-1]+'T00:00:00Z')", funcion)
        self.assertIn("seriesBaseSeleccionadas()", funcion)
        self.assertIn("function clavesBaseSeleccionadas()", source)
        self.assertNotIn("selK()", funcion)
        self.assertNotIn("if(cb-ca<1)return;", funcion)
        self.assertNotIn("delete cache.CG;delete cache.OPT;delete cache.markowitz;", funcion)
        self.assertIn("cache.claveCG", source)
        self.assertIn("cache.claveOpt", source)

    def test_anillo_optimo_usa_el_espacio_libre_y_se_ajusta_al_panel(self):
        source = leer_fuente_actualizar()
        self.assertIn("#w #p2 .stats-overlay .opt-weights-overlay{flex:1 1 0!important;min-height:0!important}", source)
        self.assertIn("grid-template-columns:minmax(0,1.12fr) minmax(0,.88fr)!important", source)
        self.assertIn("autosize:true", source)
        self.assertIn("Object.assign({},cfg,{responsive:true})", source)
        self.assertIn("Plotly.Plots.resize(grafico)", source)

    def test_eje_derecho_ponderacion_muestra_cobertura_acumulada_porcentual(self):
        source = leer_fuente_actualizar()
        self.assertIn("tickformat:'.0f',ticksuffix:'%'", source)
        self.assertIn("const limiteEje=Math.max(25,Math.min(100,Math.ceil(maxAcumulado/25)*25))", source)
        self.assertIn("const marcasEje=[0,25,50,75,100].filter(v=>v<=limiteEje)", source)
        self.assertIn("tickvals:marcasEje", source)
        self.assertIn("title:{text:'Cobertura acumulada (%)'", source)
        self.assertIn("hovertemplate:'<b>%{x}</b><br>Cobertura: %{y:.1f}%<extra></extra>'", source)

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
        self.assertIn("uirevision:'comparativa-base100-v6-rango-'+PX.f[ca]+'-'+PX.f[cb]", draw)

    def test_metricas_no_aplicables_se_muestran_como_guion_y_no_como_cero(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function metricasSerie(o,inicio,fin){")
        fin = source.index("\nconst OPT_BASE=", inicio)
        funcion = source[inicio:fin]
        script = (
            "const prices={SPY:[100,101],QQQ:[100,99],'BRK-A':[100,100.5]};"
            "const TS=[Date.UTC(2026,0,1),Date.UTC(2026,0,2)];"
            "const get=k=>({s:0,p:prices[k]});"
            "const mean=x=>x.reduce((s,v)=>s+v,0)/x.length;"
            "const sd=x=>{const m=mean(x);return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};"
            + funcion
            + ";const corto=stats(['SPY','QQQ','BRK-A'],0,1,'SPY');console.log(JSON.stringify(corto.res));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertAlmostEqual(valores["SPY"]["tot"], 1.0, places=9)
        for key in ("ann", "dsd", "mdd", "dist", "rr"):
            self.assertIsNone(valores["SPY"][key])
            self.assertIsNone(valores["QQQ"][key])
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
        self.assertEqual(valores["a2"], 45)
        self.assertEqual(valores["spy"], 45)
        self.assertEqual(valores["cg"], 45)
        self.assertEqual(valores["opt"], 45)
        self.assertTrue(all(math.isfinite(valores[k]) for k in ("spyTot", "cgTot", "optTot")))
        draw_inicio = source.index("function drawC(){")
        draw_fin = source.index("\nfunction animarCartera", draw_inicio)
        draw = source[draw_inicio:draw_fin]
        self.assertIn("const inicioSerie=Math.max(ca,o.s),baseIdx=mostrarCorte?Math.max(splitIdx,o.s):inicioSerie,b0=o.p[baseIdx]", draw)
        self.assertIn("for(let i=inicioSerie;i<=cb;i++)", draw)
        self.assertIn("const mostrarCorte=Number(C.trainPct)>0&&Number.isInteger(splitIdx)&&", draw)
        self.assertIn("x0:PX.f[splitIdx],x1:PX.f[splitIdx]", draw)
        self.assertIn("...(mostrarCorte?[{type:'line'", draw)
        self.assertIn("const esPrueba=usarPeriodoPrueba;", draw)
        self.assertIn("'Prueba '+(100-Number(C.trainPct))+'%: '", draw)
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

    def test_controles_de_periodo_y_escala_logaritmica_persistente(self):
        source = leer_fuente_actualizar()
        for periodo in ("1d", "1w", "1m", "3m", "6m", "ytd", "1y", "3y", "5y", "10y", "all"):
            self.assertIn('data-period="'+periodo+'"', source)
        self.assertIn('data-period="ytd">Año', source)
        self.assertIn("else if(periodo==='1d')ca=Math.max(0,N-2", source)
        self.assertIn("cb=N-1;", source)
        self.assertIn("new Date(PX.f[N-1]+'T00:00:00Z')", source)
        self.assertNotIn('data-period="ytd">YTD', source)
        self.assertIn("function aplicarPeriodo(periodo,redraw=true){", source)
        self.assertIn("if(periodo==='all')", source)
        self.assertIn("lgx=!!sv.lgx", source)
        self.assertIn("Object.assign({},C,{lgx:lgx})", source)
        self.assertNotIn('id="fee"', source)
        self.assertNotIn('id="rebalance"', source)
        self.assertNotIn('id="drift"', source)
        self.assertNotIn("oninput=actualizarFriccion", source)
        self.assertIn("const plan={kind:'months',months:12,label:'Anual'}", source)
        self.assertIn("const fee=Math.max(0,Math.min(5,Number(C.fee)||0))/100,v=W.slice();", source)
        self.assertIn("for(let i=desde+1;i<=hasta;i++)", source)
        self.assertIn("const solicitado=C.from&&C.to?idx(C.from,C.to):[ca,cb];", source)
        self.assertIn('id="dateFrom"', source)
        self.assertIn('id="dateTo"', source)
        self.assertIn("fee:.1815", source)
        self.assertNotIn("rangeslider:{", source)
        self.assertNotIn("rangeselector:{", source)

    def test_resultado_operativo_se_integra_en_sankey_y_margen_en_titulo(self):
        source = leer_fuente_actualizar()
        self.assertNotIn('id="brkSummary"', source)
        self.assertIn('id="brkFinTitle">Resultados de Berkshire Hathaway</h1>', source)
        self.assertNotIn('class="brk-ir-link"', source)
        self.assertNotIn('class="brk-ir-label"', source)
        self.assertIn("BF.periodo+' vs. '+BF.comparacion+' · Margen operativo: '", source)
        self.assertIn("$('p'+i).style.display=activo?(i===5?'flex':''):'none';", source)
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
        self.assertIn("const operating=addNode('Resultado operativo',BF.operativo,resultadoOperativoAnterior,'#27966d',.36,.75)", source)
        self.assertIn("'Resultado antes de participadas':'Resultado antes de<br>participadas'", source)
        self.assertIn("'Resultado antes de impuestos':'Resultado antes de<br>impuestos'", source)
        self.assertIn("const height=Math.max(360,flow.clientHeight||Math.max(360,window.innerHeight-180));", source)
        self.assertIn("pad:compacto?10:14", source)
        self.assertIn("size:compacto?10:12", source)
        self.assertIn("textContent='Según el informe oficial'", source)
        self.assertIn("box.textContent='Variación porcentual interanual. '+nota;", source)
        self.assertIn("delta.textContent=' (Δ '+signo+fmtN(Math.abs(deltaMargen),1)+'%)'", source)
        self.assertNotIn("Ingresos segmentados y resultado consolidado, conciliados con el", source)
        self.assertNotIn("detalleMargen", source)
        self.assertIn("labels.push('<b>'+(nombresGrafico[label]||label)+'</b><br>'+fmtG(current)+'<br>'+variacionPorcentualBrk(current,prior))", source)
        self.assertIn("arrangement:'fixed'", source)
        self.assertIn("x:nodeX,y:nodeY", source)
        self.assertIn("segmentos_no_negativos", source)

    def test_historial_comparativo_usa_base_100_y_dos_series_de_origen(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function drawC(){")
        fin = source.index("\nfunction animarCartera", inicio)
        draw = source[inicio:fin]
        self.assertIn("const inicioSerie=Math.max(ca,o.s),baseIdx=mostrarCorte?Math.max(splitIdx,o.s):inicioSerie,b0=o.p[baseIdx]", draw)
        self.assertIn("for(let i=inicioSerie;i<=cb;i++)", draw)
        self.assertIn("const mostrarCorte=Number(C.trainPct)>0&&Number.isInteger(splitIdx)&&", draw)
        self.assertIn("validationFirst:window.trainLast,validationLast:window.last", source)
        self.assertIn("const valor=100*actual/b0;y[i]=valor;", draw)
        self.assertIn("const baseNivel=nivelBaseComparativa;", draw)
        self.assertIn("indiceShapeBase100=mostrarCorte?2:0;", draw)
        self.assertIn("{type:'line',editable:true,xref:'paper',yref:'y'", draw)
        self.assertIn("Math.log10(Math.max(Number.MIN_VALUE,lo/1.04))", draw)
        self.assertIn("title:{text:'Índice base 100'", draw)
        self.assertIn("range:rg,ticksuffix:''", draw)
        self.assertIn("x0:PX.f[splitIdx],x1:PX.f[splitIdx]", draw)
        self.assertIn("...(mostrarCorte?[{type:'line'", draw)
        self.assertIn("const esPrueba=usarPeriodoPrueba;", draw)
        self.assertIn("'Prueba '+(100-Number(C.trainPct))+'%: '", draw)
        self.assertIn("y0:baseNivel,y1:baseNivel", draw)
        self.assertIn("annotations:annotations", draw)
        self.assertIn("if(i>=ca&&i<=cb)", draw)
        self.assertNotIn("arrowhead:", draw)
        self.assertNotIn("const yEtiqueta", draw)
        self.assertNotIn("Datos de entrenamiento", draw)
        self.assertNotIn("Datos de prueba", draw)
        self.assertIn("const margenIzquierdo=Math.max(52,Math.min(68,fuenteGrafico*5.2));", draw)
        self.assertIn("if(!Number.isFinite(lo)||!Number.isFinite(hi))", draw)
        self.assertNotIn("Datos de entrenamiento", draw)
        self.assertNotIn("Datos de prueba", draw)
        self.assertIn("showlegend:false", draw)
        self.assertIn("dash:'solid'", draw)
        self.assertNotIn("dash:k==='EQ'?'dash'", draw)
        self.assertIn('id="cmpRetry"', source)
        self.assertIn('aria-live="polite"', source)
        self.assertIn("function mostrarReintentoComparativa(mensaje)", source)
        self.assertIn("Falló el render del gráfico.", source)
        self.assertNotIn("renderLegendComparativa", source)
        self.assertNotIn('id="chartLegend"', source)
        self.assertIn("const renderSelector=()=>", source)
        self.assertIn('id="chips"', source)
        self.assertNotIn("hiddenChartSeries", source)
        self.assertNotIn("plotly_legendclick", draw)
        self.assertNotIn("(actual/b0-1)*100", draw)


    def test_nota_y_corte_muestran_porcentaje_de_entrenamiento_configurable(self):
        source = leer_fuente_actualizar()
        self.assertIn("Ajuste '+trainPct+'%'+(tramo?': '+tramo:'')", source)
        self.assertIn("Rebalanceo: '+result.best.plan.label.toLowerCase()", source)
        self.assertIn("formatoTramoComparativa(ventana.first,ventana.trainLast)", source)
        self.assertIn("historia completa y sin frecuencia de rebalanceo", source)
        self.assertNotIn("no es una regla universal", source)
        self.assertIn("trainPct:70", source)
        self.assertIn('id="trainPct"', source)
        self.assertIn("Math.floor((last-first)*trainPct/100)", source)
        self.assertIn("if(Number(C.trainPct)===0)", source)
        self.assertIn("if(trainPct===0)return null", source)
        self.assertIn("0%", source)
        self.assertIn("Ajuste 0%: optimización desactivada", source)


    def test_selector_unico_controla_series_y_diferencial_independiente(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function drawC(){")
        fin = source.index("\nfunction animarCartera", inicio)
        draw = source[inicio:fin]
        self.assertIn("showlegend:false", draw)
        self.assertNotIn("renderLegendComparativa", source)
        self.assertNotIn('id="chartLegend"', source)
        self.assertIn("const renderSelector=()=>", source)
        self.assertIn('id="chips"', source)
        self.assertNotIn("plotly_legendclick", draw)
        self.assertNotIn("hiddenChartSeries", source)
        self.assertIn("const disponibles=Number(C.trainPct)===0?['CG','EQ','SPY','QQQ','BRK-A']:['CG','OPT','EQ','SPY','QQQ','BRK-A']", source)
        self.assertIn("const renderSelector=()=>", source)
        self.assertIn("if(sv&&sv.chk&&!Object.prototype.hasOwnProperty.call(sv.chk,'OPT'))C.chk.OPT=1", source)
        self.assertIn("dA:'CG',dB:'OPT'", source)
        self.assertIn("Brecha relativa (%)", draw)
        self.assertIn("const valor=((a/baseA)/(b/baseB)-1)*100;", draw)
        self.assertNotIn("Brecha acumulada", draw)
        self.assertAlmostEqual(((227.5 / 100) / (268.9 / 100) - 1) * 100, -15.4, places=1)
        self.assertAlmostEqual(((80 / 100) / (90 / 100) - 1) * 100, -11.11, places=2)
        self.assertAlmostEqual(((80 / 100) / (80 / 100) - 1) * 100, 0.0, places=8)
        self.assertIn("Base 100 · arrastrar", draw)
        self.assertNotIn("Ventaja relativa", draw)
        self.assertIn("metric-rank-", source)
        self.assertIn("Math.max(st.a2,serieA.s,serieB.s)", draw)
        self.assertIn("fillcolor:'rgba(85,214,165,.22)'", draw)
        self.assertIn("fillcolor:'rgba(255,102,150,.22)'", draw)
        self.assertIn("corte de ajuste.", source)
        self.assertIn("const ex=OTHER_ETFS.filter(k=>Object.prototype.hasOwnProperty.call(PX.a,k)).sort();", source)
        self.assertIn("deltaKeys=['OPT'].concat(OB,C.x&&C.x!==TODOS_ETF?[C.x]:[])", source)
        self.assertIn("if(C.dA&&C.dB&&C.dA!==C.dB&&st)", source)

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

    def test_actualizacion_tiene_segundo_intento_diario(self):
        workflow = open(os.path.join(os.path.dirname(app.__file__), ".github/workflows/actualizar.yml"), encoding="utf-8").read()
        self.assertIn('cron: "30 21 * * *"', workflow)
        self.assertIn('cron: "30 23 * * *"', workflow)
        self.assertIn('EVENT_SCHEDULE: ${{ github.event.schedule || \'\' }}', workflow)
        self.assertIn('from datetime import datetime, timedelta', workflow)
        self.assertIn('re.match(r"(\\d{2}/\\d{2}/\\d{2} \\d{2}:\\d{2})"', workflow)
        self.assertIn('"%d/%m/%y %H:%M"', workflow)
        self.assertIn('corte = ahora.replace(hour=18, minute=30', workflow)
        self.assertIn('saltar = corte <= publicada <= ahora', workflow)
        self.assertIn('salida.write(f"skip=', workflow)
        self.assertIn("steps.gate.outputs.skip != 'true'", workflow)
        self.assertIn("- .github/refresh-now", workflow)
        self.assertIn("contains(github.event.head_commit.message, 'Forzar refresco excepcional')", workflow)
        self.assertIn("git rm -q --ignore-unmatch .github/refresh-now", workflow)
        self.assertIn("pdfplumber", workflow)
        self.assertIn("git add .github/ultima_fuente_publicada.sha docs/index.html docs/ganancias_sp500_auditoria.csv docs/ultima_publicacion.json data/sp500_forward_eps_full.csv data/sp500_forward_eps_integrado.csv", workflow)
        self.assertIn("git rm -q --ignore-unmatch data/ultima_publicacion.json", workflow)
        self.assertNotIn("data/ultima_publicacion.json", workflow.split("git add", 1)[1].split("git commit", 1)[0])
        self.assertIn("Registrar hora real de inicio", workflow)
        self.assertNotIn("issues: write", workflow)
        self.assertNotIn("gh issue", workflow.lower())
        self.assertNotIn("RUN_URL:", workflow)

    def test_gate_segundo_intento_funciona_con_fecha_de_dos_digitos_y_cron_demorado(self):
        workflow = open(os.path.join(os.path.dirname(app.__file__), ".github/workflows/actualizar.yml"), encoding="utf-8").read()
        script = workflow.split("python - <<'PY'\n", 1)[1].split("\n          PY", 1)[0]
        script = textwrap.dedent(script)

        def evaluar(consulta, momento):
            class RelojFijo(DateTime):
                @classmethod
                def now(cls, tz=None):
                    return cls(momento.year, momento.month, momento.day,
                               momento.hour, momento.minute, momento.second,
                               tzinfo=tz)

            modulo_datetime = types.ModuleType("datetime")
            modulo_datetime.datetime = RelojFijo
            modulo_datetime.timedelta = timedelta

            with tempfile.TemporaryDirectory() as directorio:
                os.makedirs(os.path.join(directorio, "docs"))
                with open(os.path.join(directorio, "docs", "ultima_publicacion.json"), "w", encoding="utf-8") as archivo:
                    json.dump({"meta": {"consulta": consulta}}, archivo)
                salida = os.path.join(directorio, "output.txt")
                anterior = os.getcwd()
                try:
                    os.chdir(directorio)
                    with patch.dict(sys.modules, {"datetime": modulo_datetime}), patch.dict(
                        os.environ,
                        {"EVENT_SCHEDULE": "30 23 * * *", "GITHUB_OUTPUT": salida},
                    ):
                        exec(script, {})
                finally:
                    os.chdir(anterior)
                with open(salida, encoding="utf-8") as archivo:
                    return archivo.read().strip()

        # El segundo cron puede llegar después de medianoche: se compara con el último corte 18:30 vencido.
        ahora = DateTime(2026, 12, 10, 3, 5)
        self.assertEqual(evaluar("10/12/26 02:55 (hora de Buenos Aires)", ahora), "skip=true")
        self.assertEqual(evaluar("09/12/26 20:00 (hora de Buenos Aires)", ahora), "skip=true")
        self.assertEqual(evaluar("09/12/26 17:45 (hora de Buenos Aires)", ahora), "skip=false")
        self.assertEqual(evaluar("10/12/26 03:10 (hora de Buenos Aires)", ahora), "skip=false")

    def test_comparativa_respeta_el_ocultamiento_de_solapas(self):
        html = app.pagina(app.renderizar_payload(app.leer_cache()))
        reglas_p2 = re.findall(r"#w #p2\s*\{([^}]*)\}", html)

        self.assertTrue(reglas_p2)
        self.assertIn('#w #p2[style*="display: none"]{display:none!important}', html)

    def test_diseno_general_mas_legible_en_las_seis_solapas(self):
        source = leer_fuente_actualizar()
        self.assertIn("--accent:#A100FF", source)
        self.assertIn("--font-display:\"Source Serif 4\"", source)
        self.assertIn("columns:2", source)
        self.assertIn("prefers-reduced-motion:reduce", source)
        self.assertIn("lang=\"es-AR\"", source)
        self.assertIn('property="og:type"', source)
        self.assertIn('role="tablist"', source)
        self.assertIn('role="tabpanel"', source)
        self.assertIn("Saltar al contenido", source)
        self.assertIn('href="favicon.svg?v=20261205"', source)
        self.assertIn('class="fin-splash"', source)
        self.assertIn('<div id="w" class="app-preparing">', source)
        self.assertIn("#w.app-preparing>.nav,#w.app-preparing>.pages{visibility:hidden}", source)
        self.assertIn("if(app)app.classList.remove('app-preparing');", source)
        self.assertIn('id="finSplash"', source)
        self.assertIn('<blockquote class="fin-splash-quote is-loading" id="finSplashQuote" aria-busy="true">', source)
        self.assertIn('<span class="fin-splash-skeleton" aria-hidden="true">', source)
        self.assertIn('Preparando una idea de Warren Buffett…</blockquote>', source)
        self.assertIn('id="finSplashSource"></div>', source)
        self.assertIn("#w .fin-splash{position:fixed", source)
        self.assertIn("#w .fin-splash{overflow:hidden}", source)
        self.assertIn("@media(max-width:1450px),(max-height:850px)", source)
        self.assertIn("grid-template-rows:repeat(4,minmax(0,1fr))", source)
        self.assertIn("classList.remove('is-loading')", source)
        self.assertIn("removeAttribute('aria-busy')", source)
        self.assertIn('aria-label="Secciones de Inversión Racional" inert', source)
        self.assertIn('<main class="pages" inert>', source)
        self.assertIn("if(nav)nav.removeAttribute('inert');", source)
        self.assertIn("if(paginas)paginas.removeAttribute('inert');", source)
        self.assertIn("@keyframes ir-view-enter", source)
        self.assertIn("let vistaInicializada=false;", source)
        self.assertIn("classList.add('view-enter')", source)
        self.assertNotIn("Traducción al español", source)
        citas = app.leer_citas_buffett()
        self.assertGreaterEqual(len(citas), 35)
        self.assertTrue(any(c["year"] == 2025 and "nov1025.pdf" in c["url"] for c in citas))
        self.assertTrue(any(c["year"] == 2026 and "sep1826.pdf" in c["url"] for c in citas))
        self.assertTrue(any(c["year"] == 2026 and "nov1626.pdf" in c["url"] for c in citas))
        self.assertIn("INVERSIÓN RACIONAL", source)
        self.assertLess(source.index('<section id="p4"'), source.index('<section id="p5"'))
        self.assertNotIn("Sin afiliación con Accenture", source)
        self.assertIn("#w .fin-splash-main{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)", source)
        self.assertIn("background:#09080F", source)
        inicio_css = source.index("/* Bloquear cualquier desplazamiento mientras se muestra la bienvenida. */")
        fin_css = source.index("@media(max-height:850px)", inicio_css)
        css_bienvenida = source[inicio_css:fin_css]
        self.assertIn("overflow:hidden!important", css_bienvenida)
        self.assertIn("html:has(#w .fin-splash:not(.is-hidden))", css_bienvenida)
        self.assertIn('<button class="brand" type="button"', source)
        self.assertIn('aria-label="Recargar Inversión racional"', source)
        self.assertIn("window.location.reload()", source)
        self.assertIn("media/warren-buffett.webp?v=20261205", source)
        self.assertIn("finSplash", source)
        self.assertIn("Pausar lectura", source)
        self.assertNotIn("Ingresar ahora", source)
        self.assertNotIn("finSplashEnter", source)
        self.assertIn("fin-splash-portrait-column", source)
        # La bienvenida actual usa tres zonas horizontales: marca, retrato centrado y cita.
        self.assertIn("#w .fin-splash-content{position:relative;z-index:1;isolation:isolate;width:min(1400px,100%);height:100%;max-height:920px", source)
        self.assertIn("#w .fin-splash-main{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)", source)
        self.assertIn("#w .fin-splash-portrait-column{position:relative;isolation:isolate;display:flex;flex-direction:column;justify-content:center;align-items:center", source)
        self.assertIn("#w .fin-splash-controls{display:flex;flex-direction:column;align-items:center;justify-content:flex-start", source)
        self.assertIn("width:min(260px,100%);margin:10px 0 0", source)
        self.assertIn("#w .fin-splash-pause{display:flex;align-items:center;justify-content:center", source)
        self.assertIn("width:min(176px,100%);min-width:0;height:44px", source)
        self.assertIn("#w .fin-splash-status{display:flex;align-items:center;justify-content:center;width:100%;height:2.6em", source)
        self.assertIn("#w .fin-splash-copy{display:grid;grid-template-rows:1.3em auto 2.8em", source)
        self.assertIn("width:min(100%,36ch);min-width:0", source)
        self.assertIn("#w .fin-splash-quote{position:relative;min-width:0;height:auto;min-height:calc(9lh + 4px)", source)
        self.assertIn("font:italic 500 clamp(24px,2.2vw,36px)/1.23", source)
        self.assertIn("Ingresando automáticamente al terminar la lectura.'", source)
        self.assertIn("#w .fin-splash.is-entering .fin-splash-count{display:none}", source)
        self.assertIn("#w .fin-splash.is-entering .fin-splash-pause{justify-content:center;min-height:44px}", source)
        self.assertIn("const VOLUMEN_FINAL_SONIDO=.18", source)
        self.assertIn("contenido.style.height=contenido.getBoundingClientRect().height+'px'", source)
        self.assertIn("principal.style.height=principal.getBoundingClientRect().height+'px'", source)
        self.assertIn("@media(max-width:960px){\n  #w .fin-splash{padding:clamp(12px,2.5vw,22px)}", source)
        self.assertIn("#w .fin-splash-main{grid-template-columns:minmax(0,1fr);grid-auto-rows:auto", source)
        self.assertIn("#w .fin-splash-copy{justify-self:center;width:min(100%,460px)", source)
        self.assertIn("@media(max-width:420px){\n  #w .fin-splash{padding:10px 12px}", source)
        self.assertIn("white-space:nowrap;overflow-wrap:normal", source)
        self.assertIn("max-height:none;height:100%;object-fit:contain", source)
        inicio_apaisado = source.index("@media(min-width:700px) and (max-width:960px) and (max-height:520px){")
        fin_apaisado = source.index("@media(prefers-reduced-motion:reduce)", inicio_apaisado)
        css_apaisado = source[inicio_apaisado:fin_apaisado]
        self.assertIn("grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)", css_apaisado)
        self.assertNotIn("grid-template-columns:176px minmax(0,1fr)", css_apaisado)
        self.assertIn("#w .fin-splash-portrait{width:min(40vh,210px)}", css_apaisado)
        self.assertIn("#w .fin-splash-controls{width:min(230px,100%)", css_apaisado)
        self.assertIn("FIN_SPLASH_FADE_MS=1000", source)
        self.assertIn("transition:opacity .7s ease,visibility 0s linear .7s", source)
        self.assertNotIn("position:absolute;left:0;right:0;width:auto;height:auto", source)
        self.assertNotIn("position:absolute;width:0;height:0;margin:0;padding:0;overflow:hidden;opacity:0", source)
        self.assertIn('onclick="window.__IR_WELCOME_EARLY=window.__IR_WELCOME_EARLY||', source)
        self.assertLess(source.index('id="finSplashPause"'), source.index("const respuesta=await fetch"))
        self.assertNotIn("setTimeout(reproducirSonidoInicio,180)", source)
        self.assertIn("new Audio('/InversionRacional/sounds/cash-register.mp3')", source)
        self.assertIn("window.addEventListener('pointerdown',prepararAudioLectura", source)
        self.assertIn("retirarPreparadoresAudioInicio();", source)
        self.assertNotIn("sonidoInicioPendiente", source)
        self.assertNotIn("gestionarGestoSonidoInicio", source)
        self.assertIn("iniciarCuentaInicio();", source)
        self.assertIn("CITAS_BUFFETT=payload.CITAS_BUFFETT", source)
        self.assertIn("ir_buffett_citas_v1", source)
        self.assertNotIn("AudioContext", source)
        self.assertNotIn("reproducirClink", source)
        self.assertNotIn("PORTFOLIO LAB", source)
        self.assertIn('nav-heading">Global', source)
        self.assertIn('nav-heading">S&amp;P 500', source)
        self.assertIn('<a class="nav-heading nav-heading-link" href="https://www.berkshirehathaway.com/"', source)
        self.assertIn('Berkshire<br>Hathaway</a>', source)
        self.assertNotIn('Hathaway · Sitio oficial', source)
        self.assertLess(source.index('nav-heading">S&amp;P 500'), source.index('id="nav5"'))
        self.assertIn('id="p6" class="view"', source)
        self.assertIn("6:'ganancias'", source)
        self.assertIn("botonesPestana.length-1", source)
        self.assertNotIn('id="nav3"', source)
        self.assertIn('id="screenHelpButton"', source)
        self.assertIn('Más información sobre esta pantalla', source)
        self.assertIn('id="screenHelpBackdrop"', source)
        self.assertIn('id="restore"', source)
        self.assertIn('id="applyOpt"', source)
        self.assertIn('id="spy100"', source)
        self.assertIn('id="qqq100"', source)
        self.assertIn('id="brk100"', source)
        self.assertIn("preset-selected", source)
        self.assertIn("aria-pressed", source)
        self.assertIn("cg_preset_activo_v1", source)
        self.assertIn("marcarPreset('applyOpt')", source)
        self.assertIn("marcarPreset('restore')", source)
        self.assertIn("aplicarPesosPreset({S:100,Q:0,B:0},'spy100')", source)
        self.assertIn("aplicarPesosPreset({S:0,Q:100,B:0},'qqq100')", source)
        self.assertIn("aplicarPesosPreset({S:0,Q:0,B:100},'brk100')", source)
        self.assertIn("marcarPreset('es')", source)
        self.assertIn('id="equalWeights"', source)
        self.assertIn("aplicarPesosPreset({S:34,Q:33,B:33},'equalWeights')", source)
        self.assertLess(source.index('id="nav5"'), source.index('id="nav4"'))
        self.assertIn("turnover=v.reduce", source)
        self.assertIn("animarCartera();", source)
        self.assertIn('df.columns = raw.iloc[h].astype(str).str.strip()\n    requeridas =', source)
        self.assertIn('amount = float(percent.group(1).replace(",", ""))\n            price =', source)
        self.assertIn("grid-template-rows:repeat(3,minmax(0,1fr))", source)
        self.assertIn("position:sticky;top:0;z-index:100", source)
        self.assertNotIn("dec0126.pdf", source)
        self.assertNotIn("archivo histórico", source.lower())
        self.assertIn("function cart(){  // rebalanceo anual fijo, descontando compras y ventas", source)
        self.assertIn("function renderEstadisticos(result,st)", source)
        self.assertIn("function serieCombinada(weights,keys,first,last,plan)", source)
        self.assertIn("searchMethod:'multi-start'", source)
        self.assertIn("function repartirPorcentaje(pesos)", source)
        self.assertIn("stats(statsKeys,inicioMetricas,cb,ref,clavesBaseSeleccionadas())", source)
        self.assertNotIn("oninput=actualizarFriccion", source)
        self.assertIn("transactionCostInitialPct", source)
        self.assertNotIn("Regla automática:", source)
        self.assertIn("Óptimo no disponible:", source)
        self.assertIn("Rebalanceo:", source)
        self.assertIn("result.best.plan.label", source)
        self.assertIn("stats(statsKeys,inicioMetricas,cb,ref,clavesBaseSeleccionadas())", source)
        self.assertNotIn("Correlación y beta se calculan", source)
        for section in ('id="nav1"', 'id="nav2"', 'id="nav4"', 'id="nav5"', 'id="nav6"'):
            self.assertIn(section, source)
        self.assertNotIn('id="nav3"', source)
        self.assertNotIn('id="p3"', source)
        self.assertIn("AYUDA_PANTALLAS", source)
        self.assertIn("screenHelpSources", source)
        self.assertIn("overflow:hidden", source)
        self.assertIn("rebalanceo anual fijo", source)
        self.assertIn("sesgo de supervivencia", source)
        self.assertIn("costo inicial de conformación", source)
        self.assertIn("feriados recurrentes y cierres anticipados de NYSE", source)
        self.assertIn("cache.claveEQ", source)
        self.assertIn("const bloqueado=!!C.x", source)
        self.assertNotIn("Regla automática:", source)
        self.assertNotIn("Costo acumulado", source)
        self.assertNotIn("Correlación se calcula contra el segundo activo elegido", source)
        self.assertIn('<option value="0">0%</option>', source)
        self.assertIn('<option value="10">10%</option>', source)
        self.assertIn('<option value="90">90%</option>', source)
        self.assertIn("2*365.25", source)
        self.assertIn(".5*365.25", source)
        self.assertNotIn("metric-target", source)
        self.assertNotIn("Correlación vs.", source)
        self.assertNotIn("Cartera',carteraPesos", source)
        self.assertNotIn("result.basePoints.map", source)
        self.assertNotIn("result.frontier.map", source)
        self.assertIn("Arrastrá la línea vertical", source)
        self.assertNotIn("punto('Equilibrado'", source)
        self.assertIn("deltaKeys=['OPT'].concat(OB,C.x&&C.x!==TODOS_ETF?[C.x]:[])", source)
        self.assertIn("SPY · State Street", source)
        self.assertIn("QQQ · Invesco", source)
        self.assertIn("Yahoo Finance", source)
        self.assertIn("Rendimiento anual", source)
        self.assertNotIn("Bimensual", source)
        self.assertNotIn("Cuatrimestral", source)
        self.assertIn("Eficiencia", source)
        self.assertIn("metric-highlight", source)
        self.assertIn("#w #ct tr.metric-highlight td{font-weight:700}", source)
        self.assertIn('data-period="1d">1d', source)
        self.assertNotIn("Caída desde el máximo del rango (%)", source)
        self.assertIn('id="brkFinTitle">Resultados de Berkshire Hathaway</h1>', source)
        self.assertNotIn('class="brk-ir-link"', source)
        self.assertIn("Privados: {negocios} {'negocio privado' if negocios == 1 else 'negocios privados'} de Berkshire Hathaway", source)
        self.assertIn('data-purpose="ajustar la mezcla SPY/QQQ/BRK y ver su exposición consolidada."', source)
        self.assertIn('data-purpose="comparar retorno, riesgo y liquidez; explorar combinaciones históricas sin ventas cortas."', source)


    def test_citas_buffett_distingue_traducciones_y_lecciones_editoriales_sin_duplicados(self):
        citas = app.leer_citas_buffett()
        self.assertGreaterEqual(len(citas), 111)
        self.assertEqual(len({c["id"] for c in citas}), len(citas))
        self.assertEqual({c["kind"] for c in citas}, {"traducción", "lección editorial"})
        traducciones = [c for c in citas if c["kind"] == "traducción"]
        lecciones = [c for c in citas if c["kind"] == "lección editorial"]
        lecciones_cartas = [c for c in lecciones if c["source"] == "Carta a los accionistas"]
        lecciones_adicionales = [c for c in lecciones if c["source"] != "Carta a los accionistas"]
        self.assertEqual(len(traducciones), 36)
        self.assertEqual(len(lecciones_cartas), 48)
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
        self.assertIn("ideas · una nueva por cada inicio", source)
        self.assertIn("function elegirIndiceCitaBuffett(", source)
        self.assertIn("async function obtenerClaveHistorialBuffett()", source)
        self.assertIn("https://api64.ipify.org?format=json", source)
        self.assertIn("crypto.subtle.digest('SHA-256'", source)
        self.assertIn("ir_buffett_citas_v2", source)
        self.assertIn("ip_hash", source)
        self.assertIn("vistos.slice(-total)", source)
        self.assertIn("localStorage.removeItem(claveAnterior)", source)
        self.assertIn("prefijoAntiguo", source)
        self.assertIn("localStorage.removeItem(key)", source)
        self.assertNotIn("ir_buffett_cita_diaria_v1", source)
        self.assertNotIn("diaria.fecha===hoy", source)
        self.assertNotIn("una nueva por día", source)
        self.assertIn("una nueva por cada inicio", source)
        self.assertIn("['3','En tres'],['2','En dos']", source)
        self.assertIn("const ipv4=partes.length===4&&partes.every(p=>/^\\d{1,3}$/.test(p)&&Number(p)<=255);", source)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to test random Buffett welcome selection")
    def test_bienvenida_elije_ideas_aleatorias_sin_repetir_hasta_agotar_el_catalogo(self):
        source = leer_fuente_actualizar()
        inicio = source.index("function elegirIndiceCitaBuffett(")
        fin = source.index("const CITA_BUFFETT_ACTUAL=", inicio)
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

    def test_ayuda_contextual_cubre_cinco_pantallas_sin_scroll_y_sin_tab_metodologia(self):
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
        self.assertIn("<li><b>Cartera:</b>", source)
        self.assertIn("Igual reparte el capital en 34/33/33.", source)
        inicio_ayuda = source.index("const AYUDA_PANTALLAS={")
        fin_ayuda = source.index("\n};\nconst ayudaEsc", inicio_ayuda)
        bloque_ayuda = source[inicio_ayuda:fin_ayuda]
        for campo in ("para", "lectura", "premisas"):
            listas = re.findall(campo + r":'(<ul>.*?</ul>)'", bloque_ayuda, re.S)
            self.assertEqual(len(listas), 7)
            for lista in listas:
                self.assertLessEqual(lista.count("<li>"), 2)
        self.assertNotIn("<b>Igual</b>", source)
        self.assertIn("Base 100 compara el crecimiento desde un inicio común.", source)
        self.assertNotIn("CAGR", source)
        for screen in ("Cartera", "Comparativa", "Privados", "Resultados de Berkshire Hathaway", "Ganancias del S&P 500"):
            self.assertIn("titulo:'" + screen + "'", source)
        self.assertIn("overflow:hidden", source)
        self.assertIn("grid-template-rows:repeat(2,minmax(0,1fr))", source)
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
            "<td>cantidades al 30/09/2026 (13F presentado el 16/11/2026), "
            "valuadas al cierre del 01/12/2026</td>"
            "<td>Excepciones de fecha: BNSF 14/10/2026, DaVita 27/10/2026</td></tr>"
            "<tr><td>BRK · efectivo bruto</td><td>30/09/2026</td><td>Incluye Rail</td></tr>"
            "<tr><td>BRK · efectivo neto</td><td>30/09/2026</td><td>Excluye Rail</td></tr>"
            "<tr><td>BRK · capitalización</td><td>01/12/2026</td><td>Último cierre</td></tr>"
            "</table>"
        )
        zona = app.ZoneInfo("America/Argentina/Buenos_Aires")
        with patch.object(app, "AHORA", app.datetime(2026, 12, 3, 12, 0, tzinfo=zona)):
            resultado = app.metodologia_fechas(fragmento)
        self.assertIn("13F: 30/09/26 · presentado 16/11/26 · valuado 01/12/26", resultado)
        self.assertIn("<details>", resultado)
        self.assertIn("<summary>2 excepciones con fecha propia</summary>", resultado)
        self.assertIn("BNSF 14/10/26", resultado)
        self.assertIn("DaVita 27/10/26", resultado)
        self.assertIn('data-date="2026-12-01"', resultado)
        self.assertEqual(resultado.count("· 2 d"), 2)
        self.assertIn('href="https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy"', resultado)
        self.assertIn('href="https://www.invesco.com/qqq-etf/en/home.html"', resultado)
        self.assertEqual(resultado.count('href="https://www.cnbc.com/berkshire-hathaway-portfolio/"'), 1)
        self.assertEqual(app.dmy("2026-12-01"), "01/12/26")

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


    def test_botones_portafolio_y_vacio_fueron_retirados(self):
        source = leer_fuente_actualizar()
        self.assertNotIn('id="cp"', source)
        self.assertNotIn('id="cv"', source)
        self.assertNotIn("$('cp').onclick", source)
        self.assertNotIn("$('cv').onclick", source)
        inicio = source.index('<section id="p2"')
        fin = source.index('</section>', inicio)
        comparativa = source[inicio:fin]
        self.assertNotIn(">Portafolio</button>", comparativa)
        self.assertNotIn(">Vacío</button>", comparativa)
        self.assertIn("drawMarkowitz(ca,cb)", source)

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

    def test_diseno_aplica_escala_legible_y_tokens_compartidos(self):
        source = leer_fuente_actualizar()
        self.assertIn("--spy:#A100FF;--qqq:#FF50A0;--brk:#E6E6DC", source)
        self.assertIn("--optimal:#BE82FF;--portfolio:#FFFFFF", source)
        self.assertIn("--positive:#8CE1AA;--negative:#FF9A9D", source)
        self.assertIn("font:16px/1.5 var(--font-ui),sans-serif", source)
        self.assertIn("#w .sb{columns:3;column-gap:28px", source)
        self.assertIn("#w .mt{overflow:auto;font:14px/1.42", source)
        self.assertIn("#w .date-controls .date-text{width:78px;min-width:78px", source)
        self.assertIn("size:compacto?10:12", source)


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

    def test_otro_no_menciona_la_busqueda_por_haz_ni_el_paso_del_cinco(self):
        source = leer_fuente_actualizar()
        self.assertIn("function markowitzAmplio(keys,returns,first,days,n){", source)
        self.assertIn("searchMethod:'multi-start'", source)
        self.assertNotIn("searchStepPct", source)
        self.assertNotIn("searchBeamWidth", source)
        self.assertNotIn("let haz=", source)
        self.assertNotIn("búsqueda por haz en saltos de 5%", source)
        self.assertIn("optWeightsOverlay", source)
        self.assertIn("TODOS_ETF+'\">Todos</option>", source)
        self.assertIn('id="optWeightDonut"', source)
        self.assertIn("type:'pie',hole:.68", source)
        self.assertIn("const aviso=universo.broad||C.x===TODOS_ETF", source)
        self.assertIn(
            "const ex=OTHER_ETFS.filter(k=>Object.prototype.hasOwnProperty.call(PX.a,k)).sort();",
            source,
        )
        self.assertIn("const extras=[C.x].filter(k=>k&&k!=='__TODOS__'&&!base.includes(k));", source)
        self.assertIn("const extras=[C.x].filter(k=>k&&k!=='__TODOS__'&&!columnasStats.includes(k));", source)
        self.assertNotIn("[C.x,C.dA,C.dB]", source)
        self.assertIn("deltaKeys=['OPT'].concat(OB,C.x&&C.x!==TODOS_ETF?[C.x]:[])", source)
        self.assertIn("RETENCION_DIVIDENDOS = 0.35", source)
        self.assertIn("const score=downsideVol>1e-12?cagr/downsideVol", source)
        self.assertNotIn("function reproducirCajaRegistradora()", source)
        self.assertNotIn("AudioContext", source)


    def test_comparativa_objetivo_original_equiponderada_y_etiquetas(self):
        source = leer_fuente_actualizar()
        self.assertIn('Ajuste <select id="trainPct"', source)
        self.assertIn('<option value="0">0%</option>', source)
        self.assertIn('<option value="">Ninguno</option>', source)
        self.assertIn("function obtenerSerieEquiponderada()", source)
        self.assertIn("Eficiencia", source)
        self.assertIn("EQ:'Igual'", source)
        self.assertIn("const OPT_REBALANCE_PLANS=[", source)
        self.assertIn("{kind:'months',months:12,label:'Anual'}", source)
        self.assertNotIn("Sortino vs. BIL", source)
        self.assertNotIn("ser('BIL')", source)

class UniversoComparativaTests(unittest.TestCase):
    def test_otro_solo_incluye_el_universo_etf_ordenado(self):
        esperado = [
            "BND", "CWB", "DBC", "EEM", "EFA", "EMB", "GBTC", "GLD",
            "HYG", "IWD", "IWF", "IWM", "LQD", "MDY", "PFF", "TIP", "TLT",
            "VNQ", "VWO",
        ]
        self.assertEqual(app.ETFS_EXTRA, esperado)
        self.assertEqual(app.ETFS_EXTRA, sorted(app.ETFS_EXTRA))
        self.assertNotIn("AAPL", app.ETFS_EXTRA)
        self.assertNotIn("BTC-USD", app.ETFS_EXTRA)
        self.assertIn("no ETF", app.NOMBRES_ETF["BTC-USD"])
        self.assertIn("Bitcoin Trust ETF", app.NOMBRES_ETF["GBTC"])

    def test_otro_no_puede_agregar_series_individuales_ni_multiples(self):
        source = leer_fuente_actualizar()
        self.assertIn("const OTHER_ETFS=__OTROS_ETF__,TODOS_ETF='__TODOS__';", source)
        self.assertIn("function markowitzAmplio(keys,returns,first,days,n){", source)
        self.assertIn("searchMethod:'multi-start'", source)
        self.assertNotIn("searchStepPct", source)
        self.assertNotIn("searchBeamWidth", source)
        self.assertIn("optWeightsOverlay", source)
        self.assertIn("TODOS_ETF+'\">Todos</option>", source)
        self.assertIn('id="optWeightDonut"', source)
        self.assertIn("type:'pie',hole:.68", source)
        self.assertIn("const aviso=universo.broad||C.x===TODOS_ETF", source)
        self.assertIn(
            "const ex=OTHER_ETFS.filter(k=>Object.prototype.hasOwnProperty.call(PX.a,k)).sort();",
            source,
        )
        self.assertIn("const extras=[C.x].filter(k=>k&&k!=='__TODOS__'&&!base.includes(k));", source)
        self.assertIn("const extras=[C.x].filter(k=>k&&k!=='__TODOS__'&&!columnasStats.includes(k));", source)
        self.assertNotIn("[C.x,C.dA,C.dB]", source)
        self.assertIn("deltaKeys=['OPT'].concat(OB,C.x&&C.x!==TODOS_ETF?[C.x]:[])", source)
        self.assertNotIn("function reproducirCajaRegistradora()", source)
        self.assertNotIn("AudioContext", source)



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
            "const ventanaOptimizacion=()=>({short:false,trainLast:40});"
            "const serieCombinada=(weights,keys,first,last,plan)=>({id:++calls,weights,keys,first,last,plan});"
            + funcion +
            "\nconst a=obtenerSerieEquiponderada(),b=obtenerSerieEquiponderada();"
            + "C.x='IWM';const c=obtenerSerieEquiponderada();"
            + "C.fee=1;const d=obtenerSerieEquiponderada();"
            + "ca=5;const e=obtenerSerieEquiponderada();"
            + "C.trainPct=0;const f=obtenerSerieEquiponderada();"
            + "console.log(JSON.stringify({calls,same:a===b,changed:[a!==c,c!==d,d!==e,e!==f],first:f.first}));"
        )
        resultado = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        valores = json.loads(resultado.stdout)
        self.assertEqual(valores["calls"], 5)
        self.assertTrue(valores["same"])
        self.assertEqual(valores["changed"], [True, True, True, True])
        self.assertEqual(valores["first"], 5)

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

    def test_titulo_de_consolidado_refleja_solo_las_fuentes_activas(self):
        source = leer_fuente_actualizar()
        self.assertIn(
            "$('s3').textContent='Cartera · distribución '+macroActivos.map(x=>x.label).join(' / ');",
            source,
        )
        self.assertNotIn("Cartera · distribución SPY / QQQ / BRK';", source)


class GananciasSP500Tests(unittest.TestCase):
    def test_exportacion_auditoria_ganancias_conserva_todas_las_filas_y_metadatos(self):
        base = pd.DataFrame([
            {
                "fecha": "1979-01-01", "precio_indice": 99.93,
                "ganancia_esperada_12m": 13.0, "pg_futura": 7.6869,
                "fuente": "Yardeni", "definicion": "Operating EPS forward a 12 meses",
                "frecuencia": "trimestral",
                "calidad": "aproximado digitalizado",
                "tipo_dato": "aproximado_digitalizado", "rol": "principal",
                "url": "https://archive.yardeni.com/pub/ts85cc.pdf",
            },
            {
                "fecha": "1988-01-01", "precio_indice": 252.0,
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
        self.assertTrue({"fuente", "definicion", "frecuencia", "calidad", "tipo_dato", "url"}.issubset(exportado.columns))
        self.assertEqual(exportado.iloc[1]["url"], "https://archive.yardeni.com/pub/ts85cc.pdf")

    def test_csv_auditoria_se_incluye_en_workflows_de_build_y_actualizacion(self):
        root = os.path.dirname(app.__file__)
        for nombre in ("publicar.yml", "actualizar.yml"):
            with open(os.path.join(root, ".github", "workflows", nombre), encoding="utf-8") as archivo:
                self.assertIn("docs/ganancias_sp500_auditoria.csv", archivo.read())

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
        self.assertEqual(banda["count"], 468)
        self.assertEqual(banda["from"], "1988-01-01")
        self.assertEqual(banda["to"], "2026-12-04")
        self.assertAlmostEqual(banda["p10"], 11.91, places=2)
        self.assertAlmostEqual(banda["p50"], 15.58, places=2)
        self.assertAlmostEqual(banda["p90"], 21.73, places=2)
        self.assertAlmostEqual(banda["price_p10"], 5041, places=0)
        self.assertAlmostEqual(banda["price_p50"], 6595, places=0)
        self.assertAlmostEqual(banda["price_p90"], 9195, places=0)
        descomposicion = {fila["period"]: fila for fila in resultado["decomposition"]}
        self.assertEqual(descomposicion["1 año"]["from"], "2025-11-21")
        self.assertEqual(descomposicion["1 año"]["elapsed_days"], 378)
        self.assertEqual(descomposicion["3 años"]["from"], "2023-12-01")
        self.assertEqual(descomposicion["5 años"]["from"], "2021-12-02")
        self.assertEqual(descomposicion["10 años"]["from"], "2016-12-01")
        self.assertEqual(descomposicion["Desde 2000"]["from"], "2000-01-01")
        self.assertEqual(descomposicion["Desde 1979"]["from"], "1979-01-01")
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
            with patch.object(app, "SP500_CSV", csv_path), patch.object(app, "SP500_CHECKS", checks_path), \
                    patch.object(app, "AHORA", app.datetime(2026, 12, 3, 18, 30, tzinfo=zona)), \
                    patch.object(app.requests, "Session", return_value=sesion):
                self.assertIsNone(app.actualizar_informes_sp500())
            checks = pd.read_csv(checks_path)
            self.assertEqual(len(checks), 1)
            self.assertEqual(checks.iloc[0]["dia"], "2026-12-03")
            self.assertEqual(int(checks.iloc[0]["status"]), 404)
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
            with patch.object(app, "SP500_CSV", csv_path), patch.object(app, "SP500_CHECKS", checks_path), patch.object(app, "AHORA", app.datetime(2026, 12, 3, 18, 30, tzinfo=zona)), patch.object(app.requests, "Session", return_value=sesion):
                error = app.actualizar_informes_sp500()

            checks = pd.read_csv(checks_path).set_index("dia")
            self.assertEqual(len(calls), 2)
            self.assertEqual(checks.loc["2026-12-02", "status"], "error")
            self.assertEqual(int(checks.loc["2026-12-03", "status"]), 404)
            self.assertIn("timeout de prueba", error)
            self.assertEqual(pd.read_csv(csv_path).iloc[0]["fecha"], "2026-12-01")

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

    def test_panel_ganancias_separa_precio_eps_banda_y_descomposicion(self):
        payload = app.leer_cache()
        payload["SPX"] = app.procesar_datos_sp500()
        html = app.renderizar_payload(payload)
        source = leer_fuente_actualizar()

        self.assertIn('id="nav6"', html)
        self.assertIn('id="p6"', html)
        self.assertIn("04/12/2026", json.dumps(payload["SPX"]))
        self.assertIn('id="spxGrowth"', html)
        self.assertIn('id="spxValuation"', html)
        self.assertIn('id="spxDecompTable"', html)
        self.assertIn('id="spxExportCSV"', html)
        self.assertIn('href="ganancias_sp500_auditoria.csv"', html)
        self.assertNotIn('id="spxReturnFive"', html)
        self.assertNotIn("Ganancia realizada TTM", html)
        self.assertNotIn("P/E ex post", html)
        self.assertNotIn("P/E trailing 12 meses", html)
        self.assertNotIn("EPS TTM FactSet", html)
        self.assertNotIn("R² ajustado", html)
        self.assertNotIn("Regresión lineal", html)
        self.assertNotIn("Shiller", html)
        self.assertIn('id="spxLogToggle"', html)
        self.assertIn("Escala logarítmica: Sí", html)
        self.assertIn('data-spx-period="all" class="on"', html)
        self.assertIn("Índice base 100", html)
        self.assertIn("Precio y EPS forward · ambos base 100", html)
        self.assertIn("Proyección de precio · 12 meses", source)
        self.assertIn("Proyección de ganancia esperada · 12 meses", source)
        self.assertIn("Actualización de la ganancia por acción prevista a 12 meses", source)
        self.assertIn("P/G forward", html)
        self.assertIn("P10", source)
        self.assertIn("Mediana", source)
        self.assertIn("Niveles condicionales con EPS forward constante; no son pronósticos ni objetivos.", source)
        self.assertIn("EPS constante", source)
        self.assertIn("Cruza definiciones", source)
        self.assertNotIn("Precio/ganancias previstas", html)
        self.assertNotIn("trailing_pe", html)
        self.assertNotIn("realized_eps", html)
        self.assertNotIn("mínimo 7 ventanas", html)
        self.assertNotIn("P/E esperado", html)
        self.assertNotIn("P/E inicial", html)
        self.assertIn("Ganancia esperada a 12 meses · base 100", html)
        self.assertIn("Percentil histórico:", source)
        self.assertIn("toLocaleString('en-US'", source)
        self.assertIn("vs. informe anterior (", source)
        self.assertIn("spxSigned(r.change_pct,1)", source)
        self.assertIn("spxFmt(m.pe,1)", source)
        self.assertIn("Última observación disponible:", source)
        draw = source[source.index("function drawSPX(period,scale){"):source.index("function drawSPXValuation", source.index("function drawSPX(period,scale){"))]
        self.assertIn("connectgaps:true", draw)
        self.assertIn("name:'Ganancia esperada a 12 meses · base 100'", draw)
        self.assertNotIn("P/G futura EPS", draw)
        self.assertNotIn("yaxis2", draw)
        self.assertNotIn("overlaying:'y'", draw)
        valuation = source[source.index("function drawSPXValuation"):source.index("document.querySelectorAll('[data-spx-period]'", source.index("function drawSPXValuation"))]
        self.assertIn("name:'P/G forward'", valuation)
        self.assertIn("connectgaps:true", valuation)
        self.assertIn("tickformat:'.1f'", valuation)
        self.assertNotIn("ticksuffix:'x'", valuation)
        self.assertIn("margin:{l:55,r:16,t:25,b:27}", source)
        self.assertIn("legend:{orientation:'h',x:0,y:1.02", source)
        self.assertIn("#w #p6 .section-head .sub{margin:0;font-size:13px}", source)
        self.assertIn("#w #p6 .spx-intro{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:12px;min-width:0;margin:0;color:#C9C0D3;font-size:13px", source)
        self.assertIn("#w #p6 .spx-revision{flex:0 0 auto;margin:0;color:#C9C0D3;font-size:13px", source)
        self.assertIn("padding:5px 10px;font:600 11px var(--font-ui)", source)
        self.assertIn("font:{size:12,color:'#A100FF'}", source)
        self.assertIn("font:{family:font,color:'#D8CEE1',size:12}", source)
        self.assertIn("font:{size:11,color:'#D8CEE1'}", source)
        self.assertIn("36 muestras trimestrales", source)
        metodologia_yardeni = open(os.path.join(os.path.dirname(app.__file__), "data", "FUENTES_SP500_EPS_YARDENI_1979_1989.md"), encoding="utf-8").read()
        self.assertIn("±USD 1.50", metodologia_yardeni)
        self.assertIn("ts85cc.pdf", metodologia_yardeni)
        self.assertIn("interpolación lineal solo visual", source)
        self.assertNotIn('id="spxNotes" class="spx-notes"', html)
        self.assertIn("Precio y ganancia esperada", html)
        self.assertNotIn("US$ '+spxFmt(m.eps", source)
        self.assertNotIn("percentil histórico P", source)
        self.assertIn("spxFmt(m.pe,1)", source)
        ayuda = source[source.index("const AYUDA_PANTALLAS="):source.index("const ayudaEsc=")]
        self.assertNotIn("Yardeni", ayuda)
        self.assertNotIn("LSEG", ayuda)
        self.assertNotIn("FactSet", ayuda)


    def test_base_historica_integra_yardeni_fed_lseg_y_factset(self):
        resultado = app.procesar_datos_sp500()
        fuentes = {fila["source"] for fila in resultado["series"]}
        self.assertIn("Yardeni", fuentes)
        self.assertIn("FED / LSEG", fuentes)
        self.assertIn("FactSet", fuentes)
        self.assertEqual(sum(fila["source"] == "Yardeni" for fila in resultado["series"]), 36)
        self.assertEqual(resultado["series"][0]["date"], "1979-01-01")
        self.assertEqual(resultado["price_series"][0]["date"], "1979-01-01")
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


    def test_backfill_factset_es_manual_y_limitado_a_tandas_pequenas(self):
        workflow = open(os.path.join(os.path.dirname(app.__file__), ".github/workflows/backfill-factset.yml"), encoding="utf-8").read()
        source = leer_fuente_actualizar()
        self.assertIn("type: number", workflow)
        self.assertIn("default: 3", workflow)
        self.assertIn("SP500_BACKFILL_MAX_DAYS", workflow)
        self.assertIn("timeout-minutes: 30", workflow)
        self.assertIn('os.environ.get("SP500_BACKFILL_MAX_DAYS", "3")', source)
        self.assertIn("max_dias = max(1, min(max_dias, 10))", source)
        self.assertIn("actualizar_backfill_factset_historico(max_dias=max_dias, workers=1)", source)
        # El refresco automático no habilita el rastreo histórico.
        actualizar = open(os.path.join(os.path.dirname(app.__file__), ".github/workflows/actualizar.yml"), encoding="utf-8").read()
        self.assertNotIn("SP500_BACKFILL_ENABLED", actualizar)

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


if __name__ == "__main__":
    unittest.main()
