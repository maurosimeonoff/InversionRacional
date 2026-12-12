import importlib.util
import json
import unittest
from datetime import date, timedelta
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("narrativa", Path(__file__).resolve().parents[1] / "narrativa.py")
narrativa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(narrativa)


class NarrativeTests(unittest.TestCase):
    def test_dow_jones_counts_as_one_editorial_voice(self):
        articles = [
            {"source":"WSJ","group":"Dow Jones","ts":100,"link":"https://wsj.com/a","title":"Nvidia shares fall after chip export limits","tokens":["nvidia","shares","fall","chip","export","limits"]},
            {"source":"MarketWatch","group":"Dow Jones","ts":110,"link":"https://marketwatch.com/a","title":"Nvidia stock falls on new chip export restrictions","tokens":["nvidia","stock","fall","chip","export","restrictions"]},
            {"source":"Bloomberg","group":"Bloomberg","ts":120,"link":"https://bloomberg.com/a","title":"Nvidia shares slide as chip export curbs tighten","tokens":["nvidia","shares","slide","chip","export","curbs","tighten"]},
        ]
        themes = narrativa.cluster(articles, embeddings=[
            [1.00, 0.00, 0.00],
            [0.98, 0.02, 0.00],
            [0.96, 0.04, 0.00],
        ])
        self.assertEqual(len(themes), 1)
        self.assertEqual(themes[0]["votes"], 2)
        self.assertEqual(set(themes[0]["sources"]), {"WSJ", "MarketWatch", "Bloomberg"})

    def test_market_filter_omits_personal_finance(self):
        self.assertTrue(narrativa.relevant("Bloomberg", "Oil prices fall as futures rise", "Brent crude"))
        self.assertFalse(narrativa.relevant("MarketWatch", "How to retire by the ocean", "Personal finance guide"))
        self.assertFalse(narrativa.relevant("MarketWatch", "Should I start tax-loss harvesting and sell my mutual funds?", "My financial adviser says yes."))
        self.assertFalse(narrativa.relevant("Bloomberg", "Brazil Backs Lula Plan to Curb Spending, Tax Banks and Big Techs", ""))
        self.assertFalse(narrativa.relevant("MarketWatch", "Trump Media shareholders are about to vote on their merger", ""))
        self.assertTrue(narrativa.relevant("Financial Times", "Tech stocks stabilise after sharp sell-off", ""))

    def test_editorial_noise_and_proxy_headlines_are_excluded(self):
        self.assertFalse(narrativa.relevant("Financial Times", "Market strategists should be bolder", ""))
        self.assertFalse(narrativa.relevant("Financial Times", "Chart of the Week: Korea and Taiwan are US chip stock proxies", ""))
        self.assertFalse(narrativa.relevant("MarketWatch", "The next stock-market winners are revealing themselves. Here's where to look.", ""))
        self.assertFalse(narrativa.relevant("MarketWatch", "19 stocks that were up at least 5% as the S&P 500 sank this week", ""))

    def test_known_headlines_have_correct_spanish_translations(self):
        casos = {
            "Plunging US Bank Stocks Flash a Dangerous Sign for Markets":
                "La fuerte caída de las acciones bancarias estadounidenses enciende una señal de alerta para los mercados.",
            "Iran expands attacks to throttle Gulf oil exports":
                "Irán amplía sus ataques para frenar las exportaciones de petróleo del Golfo.",
            "The Bitcoin Faithful Are Losing Their Religion and Cashing Out":
                "Los inversores más fieles de bitcoin empiezan a perder la fe y a retirar sus ganancias.",
            "U.S. Stocks Mixed as Major Indexes Slide for the Week":
                "Las acciones estadounidenses cerraron dispares y los principales índices retrocedieron en la semana.",
            "Treasury Yields Bounce Back Up as Stocks Recover":
                "Los rendimientos de los bonos del Tesoro vuelven a subir mientras se recuperan las acciones.",
        }
        for original, esperado in casos.items():
            clave = narrativa.clave_traduccion(original)
            self.assertEqual(narrativa.TRADUCCIONES_DIRECTAS[clave], esperado)

    def test_market_filter_requires_market_relevance_in_the_headline(self):
        self.assertFalse(narrativa.relevant("Bloomberg", "Nissan to invest $1.4 billion in U.S. plants", "Shares and earnings may benefit."))
        self.assertTrue(narrativa.relevant("Reuters", "Oil prices fall as Brent crude slides", ""))
        self.assertFalse(narrativa.relevant("Financial Times", "Gadi Eisenkot's rise to power in Israel sends oil prices lower", ""))

    def test_embedding_clustering_groups_similar_market_stories(self):
        articles = [
            {"source":"WSJ","group":"Dow Jones","ts":100,"link":"https://wsj.com/1","title":"Oil prices fall as supply fears ease","summary":"","tokens":["oil","prices","fall"]},
            {"source":"MarketWatch","group":"Dow Jones","ts":110,"link":"https://mw.com/1","title":"Crude slides as traders see lower risk","summary":"","tokens":["crude","slides","traders"]},
            {"source":"Bloomberg","group":"Bloomberg","ts":120,"link":"https://bloomberg.com/1","title":"Gold rises as dollar weakens","summary":"","tokens":["gold","rises","dollar"]},
        ]
        # cluster ordena por fecha descendente: Bloomberg, MarketWatch, WSJ.
        themes = narrativa.cluster(articles, embeddings=[
            [0.00, 1.00, 0.00],
            [1.00, 0.00, 0.00],
            [0.99, 0.01, 0.00],
        ])
        self.assertEqual(len(themes), 2)
        oil = next(x for x in themes if x["sources"] == ["MarketWatch", "WSJ"])
        self.assertEqual(oil["votes"], 1)

    def test_history_has_a_hard_retention_limit(self):
        today = date(2026, 12, 11)
        snapshots = []
        for age in range(40, -1, -1):
            day = (today - timedelta(days=age)).isoformat()
            topics = [{"id":f"{day}-{i}","title":"Oil markets","tokens":["oil","markets"],"votes":2,"sources":["Bloomberg"]} for i in range(10)]
            snapshots.append({"date":day,"active_groups":6,"topics":topics})
        bounded = narrativa.trim_history({"schema":1,"snapshots":snapshots}, today.isoformat())
        self.assertLessEqual(len(bounded["snapshots"]), 30)
        self.assertLessEqual(sum(len(x["topics"]) for x in bounded["snapshots"]), 300)
        self.assertEqual(bounded["snapshots"][-1]["date"], today.isoformat())
        self.assertLessEqual(len(json.dumps(bounded, ensure_ascii=False).encode()), 180000)

    def test_streak_breaks_when_a_calendar_day_is_missing(self):
        history = {"snapshots": [
            {"date":"2026-12-09","active_groups":5,"topics":[
                {"id":"oil","title":"Oil prices","tokens":["oil","prices"],"votes":2,"sources":["Bloomberg"]}
            ]},
            {"date":"2026-12-10","active_groups":5,"topics":[]},
            {"date":"2026-12-11","active_groups":5,"topics":[
                {"id":"oil","title":"Oil prices","tokens":["oil","prices"],"votes":2,"sources":["Bloomberg"]}
            ]},
        ]}
        rows = narrativa.thermometer(history, lambda title: title + ".")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["days_present"], 2)
        self.assertEqual(rows[0]["streak"], 1)
        self.assertEqual(rows[0]["trend"], "sin base")

    def test_topic_id_reuses_a_sufficiently_similar_story(self):
        old = [{"date":"2026-12-10","active_groups":5,"topics":[
            {"id":"stable-topic","title":"Oil prices fall","tokens":["oil","prices","fall"],"votes":2,"sources":["Bloomberg"]}
        ]}]
        current = [{"rep":{"title":"Oil prices fall as supply concerns ease","tokens":["oil","prices","fall","supply","concerns","ease"]},
                    "tokens":["oil","prices","fall","supply","concerns","ease"]}]
        self.assertEqual(narrativa.identify(current, old, "2026-12-11")[0]["id"], "stable-topic")


if __name__ == "__main__":
    unittest.main()
