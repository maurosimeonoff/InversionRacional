import importlib.util
import json
import sys
import tempfile
import types
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("narrativa", Path(__file__).resolve().parents[1] / "narrativa.py")
narrativa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(narrativa)


class NarrativeTests(unittest.TestCase):
    def test_twelve_channels_and_eleven_editorial_groups(self):
        self.assertEqual(len(narrativa.SOURCES), 12)
        groups = {entry[0] for entry in narrativa.SOURCES.values()}
        self.assertEqual(len(groups), 11)
        self.assertEqual(narrativa.SOURCES["WSJ"][0], narrativa.SOURCES["MarketWatch"][0])

    def test_reuters_and_ap_use_publisher_domain_not_article_path(self):
        self.assertTrue(narrativa.publisher_matches("https://www.reuters.com/", "reuters.com"))
        self.assertTrue(narrativa.publisher_matches("https://apnews.com/article/example", "apnews.com"))
        self.assertFalse(narrativa.publisher_matches("https://news.google.com/", "reuters.com"))
        self.assertFalse(narrativa.publisher_matches("https://example.com/reuters.com/markets/", "reuters.com"))

    def test_rss_accepts_reuters_google_news_wrapper_and_caps_at_24_hours(self):
        now = datetime(2026, 12, 12, 18, 0, tzinfo=timezone.utc).timestamp()
        recent = datetime.fromtimestamp(now - 23 * 3600, timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
        stale = datetime.fromtimestamp(now - 25 * 3600, timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
        xml = f"""<rss><channel>
          <item><title>Oil prices rise as supply risks return to markets</title>
            <link>https://news.google.com/rss/articles/reuters-story</link><pubDate>{recent}</pubDate>
            <source url="https://www.reuters.com">Reuters</source>
            <description>Crude futures climbed amid fresh supply concerns.</description>
          </item>
          <item><title>Gold prices rise as investors seek safe havens</title>
            <link>https://news.google.com/rss/articles/old-story</link><pubDate>{stale}</pubDate>
            <source url="https://www.reuters.com">Reuters</source>
          </item>
          <item><title>Stocks rally after new market data</title>
            <link>https://news.google.com/rss/articles/wrong-publisher</link><pubDate>{recent}</pubDate>
            <source url="https://example.com">Reuters</source>
          </item>
        </channel></rss>"""
        class Response:
            content = xml.encode("utf-8")
            def raise_for_status(self):
                return None
        with patch.object(narrativa.requests, "get", return_value=Response()):
            name, rows, status = narrativa.fetch_one(("Reuters", narrativa.SOURCES["Reuters"]), now)
        self.assertEqual(name, "Reuters")
        self.assertEqual(status, "ok")
        self.assertEqual(len(rows), 1)
        self.assertIn("news.google.com", rows[0]["link"])
        self.assertEqual(rows[0]["publisher_url"], "https://www.reuters.com")

    def test_market_filter_drops_personal_finance_but_keeps_macro(self):
        self.assertIn(r"\b", narrativa.NOISE.pattern)
        self.assertNotIn(r"\\b", narrativa.NOISE.pattern)
        self.assertTrue(narrativa.relevant("Bloomberg", "Oil prices fall as Brent futures retreat", ""))
        self.assertTrue(narrativa.relevant("Reuters", "US inflation cools as consumer prices slow", ""))
        self.assertTrue(narrativa.relevant("AP", "Central bank signals a shift in monetary policy", ""))
        self.assertFalse(narrativa.relevant("MarketWatch", "How to retire by the ocean", "Personal finance guide"))
        self.assertFalse(narrativa.relevant("MarketWatch", "Should I start tax-loss harvesting and sell my funds?", ""))
        self.assertFalse(narrativa.relevant("AP", "A Federal Ban on Hemp Sales Is in Effect: Here’s What to Know.", "Market for hemp products"))
        self.assertFalse(narrativa.relevant("WSJ", "11 of the Best Financial Advisor Companies", "Stocks and brokerages"))
        self.assertFalse(narrativa.relevant("Investing.com", "CYBER MONDAY EXTENDED SALE: Find the market’s best deals with 55% off InvestingPro", ""))

    def test_near_identical_republication_counts_one_editorial_vote(self):
        articles = [
            {"source":"WSJ","group":"Dow Jones","ts":100,"link":"https://wsj.com/a","title":"Oil prices rise as supply risks return","text":"Oil prices rise as supply risks return.","level":"B","tokens":["oil","prices","rise","supply","risks","return"]},
            {"source":"MarketWatch","group":"Dow Jones","ts":110,"link":"https://marketwatch.com/a","title":"Oil prices rise as supply risks return","text":"Oil prices rise as supply risks return.","level":"B","tokens":["oil","prices","rise","supply","risks","return"]},
            {"source":"Bloomberg","group":"Bloomberg","ts":120,"link":"https://bloomberg.com/a","title":"Crude gains as traders assess renewed supply threats","text":"Crude gains as traders assess renewed supply threats.","level":"B","tokens":["crude","gains","traders","assess","renewed","supply","threats"]},
            {"source":"CNBC","group":"CNBC","ts":90,"link":"https://cnbc.com/gold","title":"Gold slips as the dollar strengthens","text":"Gold slips as the dollar strengthens.","level":"B","tokens":["gold","slips","dollar","strengthens"]},
        ]
        themes = narrativa.cluster(articles, embeddings=[
            [1.00, 0.00, 0.00],
            [0.99, 0.01, 0.00],
            [0.00, 1.00, 0.00],
        ])
        oil = next(x for x in themes if "WSJ" in x["sources"] or "Bloomberg" in x["sources"])
        self.assertEqual(oil["votes"], 2)
        self.assertEqual(set(oil["sources"]), {"WSJ", "MarketWatch", "Bloomberg"})
        self.assertEqual(oil["count"], 2)

    def test_semantic_clustering_groups_related_market_stories(self):
        articles = [
            {"source":"WSJ","group":"Dow Jones","ts":100,"link":"https://wsj.com/1","title":"Oil prices fall as supply fears ease","text":"Crude prices fall as traders expect more supply.","level":"B","tokens":["oil","prices","fall","supply","fears","ease"]},
            {"source":"Bloomberg","group":"Bloomberg","ts":110,"link":"https://bloomberg.com/1","title":"Crude slides as traders see lower supply risk","text":"Oil market prices fall as supply risk declines.","level":"C","tokens":["crude","slides","traders","lower","supply","risk"]},
            {"source":"CNBC","group":"CNBC","ts":120,"link":"https://cnbc.com/1","title":"Gold rises as the dollar weakens","text":"Gold prices rise while the dollar falls.","level":"B","tokens":["gold","rises","dollar","weakens"]},
        ]
        # cluster() normaliza las notas por nivel y frescura antes de asignar embeddings.
        themes = narrativa.cluster(articles, embeddings=[
            [1.00, 0.00, 0.00],  # Bloomberg: petróleo (cuerpo completo, nivel C)
            [0.00, 1.00, 0.00],  # CNBC: oro
            [0.99, 0.01, 0.00],  # WSJ: petróleo
        ])
        self.assertEqual(len(themes), 2)
        oil = next(x for x in themes if x["votes"] == 2)
        self.assertEqual(set(oil["sources"]), {"WSJ", "Bloomberg"})

    def test_body_reader_marks_c_and_does_not_publish_article_text(self):
        body = "Central banks are reassessing policy as inflation and bond yields change. " * 5
        fake_trafilatura = types.SimpleNamespace(extract=lambda *args, **kwargs: body)
        class Response:
            status_code = 200
            headers = {"content-type":"text/html"}
            text = "<html><body>public article content</body></html>"
        article = {
            "source":"Reuters","group":"Reuters","ts":1,"link":"https://www.reuters.com/article",
            "title":"Central bank shifts outlook on interest rates","summary":"Short feed description.",
            "text":"Short feed description.","level":"B","tokens":["central","bank"],
        }
        with patch.dict(sys.modules, {"trafilatura":fake_trafilatura}):
            with patch.object(narrativa.requests, "get", return_value=Response()):
                narrativa.read_body(article)
        self.assertEqual(article["level"], "C")
        self.assertIn("Central banks", article["text"])
        public = narrativa.serialize_articles({"articles":[article]})
        self.assertEqual(public[0]["level"], "C")
        self.assertFalse({"text","body","summary","content"} & set(public[0]))

    def test_body_failure_falls_back_to_rss_summary(self):
        article = {"link":"https://example.com","level":"B","summary":"RSS summary","text":"RSS summary"}
        with patch.object(narrativa.requests, "get", side_effect=TimeoutError):
            result = narrativa.read_body(article)
        self.assertEqual(result["level"], "B")
        self.assertEqual(result["text"], "RSS summary")

    def test_twenty_four_hour_cutoff_and_eight_theme_limit(self):
        self.assertEqual(narrativa.MAX_AGE_HOURS, 24)
        self.assertEqual(narrativa.MAX_DAILY, 8)

    def test_ranking_rewards_independent_coverage_persistence_and_freshness(self):
        now = datetime(2026, 12, 12, 18, 0, tzinfo=narrativa.ART)
        old_ts = int(now.timestamp() - 3600)
        previous = [{"date":"2026-12-11","active_groups":8,"topics":[
            {"id":"stable","title":"Oil story","tokens":["oil","prices"],"votes":3,"sources":["Reuters","Bloomberg"],"score":70}
        ]}]
        theme = {
            "id":"stable","is_new":False,"votes":4,"last_ts":old_ts,"tokens":["oil","prices"],
            "rep":{"title":"Oil prices rise"},"articles":[
                {"source":"Reuters","group":"Reuters","title":"Oil prices rise","text":"Oil prices rise as supply risks return.","level":"C","ts":old_ts}
            ],
        }
        ranked = narrativa.score_themes([theme], previous, "2026-12-12", now)
        self.assertEqual(ranked[0]["days_present"], 2)
        self.assertEqual(ranked[0]["history"], [3, 4])
        self.assertGreater(ranked[0]["score"], 85)
        self.assertIsNotNone(ranked[0]["delta"])

    def test_topic_id_is_stable_across_daily_cuts(self):
        old = [{"date":"2026-12-11","active_groups":5,"topics":[
            {"id":"stable-topic","title":"Oil prices fall","tokens":["oil","prices","fall"],"votes":2,"sources":["Bloomberg"]}
        ]}]
        current = [{"rep":{"title":"Oil prices fall as supply concerns ease"},"tokens":["oil","prices","fall","supply","concerns","ease"]}]
        self.assertEqual(narrativa.identify(current, old, "2026-12-12")[0]["id"], "stable-topic")

    def test_history_has_hard_limits(self):
        today = date(2026, 12, 12)
        snapshots = []
        for age in range(40, -1, -1):
            day = (today - timedelta(days=age)).isoformat()
            topics = [{"id":f"{day}-{i}","title":"Oil markets","tokens":["oil","markets"],"votes":2,"sources":["Bloomberg"]} for i in range(8)]
            snapshots.append({"date":day,"active_groups":8,"topics":topics})
        bounded = narrativa.trim_history({"schema":2,"snapshots":snapshots}, today.isoformat())
        self.assertLessEqual(len(bounded["snapshots"]), 30)
        self.assertLessEqual(sum(len(x["topics"]) for x in bounded["snapshots"]), 300)
        self.assertEqual(bounded["snapshots"][-1]["date"], today.isoformat())
        self.assertLessEqual(len(json.dumps(bounded, ensure_ascii=False).encode()), 180000)

    def test_source_label_uses_event_context(self):
        theme = {"articles":[{"title":"Fed signals interest rate hold","text":"Central bank policy and yields"}]}
        self.assertEqual(narrativa.label_theme(theme), "Fed y tasas")


if __name__ == "__main__":
    unittest.main()
