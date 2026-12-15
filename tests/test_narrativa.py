import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "narrativa", Path(__file__).resolve().parents[1] / "narrativa.py"
)
narrativa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(narrativa)


class OfficialNewsTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 12, 18, 0, tzinfo=timezone.utc)

    def test_sources_are_primary_and_portfolio_focused(self):
        self.assertEqual(len(narrativa.FEEDS), 9)
        self.assertEqual(narrativa.MAX_ITEMS, 8)
        self.assertEqual(narrativa.WINDOW_HOURS, 24)
        self.assertTrue(all(feed["url"].startswith("https://") for feed in narrativa.FEEDS))
        self.assertFalse(any("sec.gov" in feed["url"] for feed in narrativa.FEEDS))
        self.assertEqual(next(x for x in narrativa.FEEDS if x["name"] == "BLS · Indicadores")["url"], "https://blsmon1.bls.gov/feed/bls_latest.rss")
        nasdaq = next(x for x in narrativa.FEEDS if x["name"] == "Nasdaq · Relaciones con inversores")
        self.assertEqual(nasdaq["kind"], "rss")
        self.assertEqual(nasdaq["scope"], "QQQ")
        self.assertEqual(nasdaq["url"], "https://ir.nasdaq.com/rss/news-releases.xml?items=15")
        self.assertEqual(
            {feed["scope"] for feed in narrativa.FEEDS},
            {"BRK", "SPY", "SPY · QQQ · BRK", "QQQ", "SPY · QQQ"},
        )

    def test_berkshire_archive_only_accepts_releases_dated_today(self):
        feed = next(x for x in narrativa.FEEDS if x["kind"] == "berkshire")
        html = """
          <a href="dec1226.pdf">December 12, 2026</a><br/>
          Berkshire Hathaway Announces a Material Corporate Transaction
          <a href="dec1126.pdf">December 11, 2026</a><br/>
          Berkshire Hathaway Releases an Older Statement
        """
        items = narrativa.parse_official_html(feed, html, self.now)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["scope"], "BRK")
        self.assertEqual(items[0]["source"], "Berkshire Hathaway")
        self.assertEqual(items[0]["published"], "12/12/26")
        self.assertTrue(items[0]["url"].endswith("dec1226.pdf"))

    def test_sp_global_ir_feed_only_accepts_material_financial_news(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "S&P Global · Relaciones con inversores")
        entry = narrativa.ET.fromstring(f"""<item>
          <title>S&amp;P Global Reports Fourth Quarter Financial Results</title>
          <link>https://investor.spglobal.com/news-releases/news-release-details/results</link>
          <pubDate>{(self.now - timedelta(hours=1)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
          <description>S&amp;P Global reported quarterly financial results.</description>
        </item>""")
        item = narrativa.make_rss_item(entry, feed, self.now)
        self.assertEqual(item["scope"], "SPY")
        self.assertEqual(item["source"], "S&P Global · Relaciones con inversores")
        self.assertIn("quarterly financial results", item["source_text"].lower())
        entry.find("title").text = "S&P Global launches new podcast"
        self.assertIsNone(narrativa.make_rss_item(entry, feed, self.now))

    def test_bls_macro_feed_is_assigned_to_all_three_exposures_and_capped_at_24h(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "BLS · Indicadores")
        xml = f"""<rss><channel><item>
          <title>Consumer Price Index - December 2026</title>
          <link>https://www.bls.gov/news.release/cpi.nr0.htm</link>
          <pubDate>{(self.now - timedelta(hours=1)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
          <description>Consumer prices increased modestly in November. Energy prices declined.</description>
        </item><item>
          <title>Older CPI release</title>
          <link>https://www.bls.gov/news.release/old.htm</link>
          <pubDate>{(self.now - timedelta(hours=25)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
        </item></channel></rss>"""
        root = narrativa.ET.fromstring(xml)
        items = [
            item for entry in root.iter()
            if narrativa.local_name(entry) in {"item", "entry"}
            if (item := narrativa.make_rss_item(entry, feed, self.now))
        ]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["scope"], "SPY · QQQ · BRK")
        self.assertEqual(items[0]["source"], "BLS · Indicadores")
        self.assertEqual(items[0]["source_text"], "Consumer prices increased modestly in November.")

    def test_nasdaq_official_rss_filters_to_nasdaq100(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "Nasdaq · Relaciones con inversores")
        entries = [
            narrativa.ET.fromstring(f"""<item>
              <title>Nasdaq Announces Annual Reconstitution of the Nasdaq-100 Index®</title>
              <link>https://ir.nasdaq.com/news-and-events/press-release/nasdaq-reconstitution</link>
              <pubDate>{(self.now - timedelta(hours=1)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
              <description>Nasdaq announced the annual reconstitution of the Nasdaq-100 index.</description>
            </item>"""),
            narrativa.ET.fromstring(f"""<item>
              <title>Nasdaq to Launch Issuer-Centric Venue for Tokenized Equities</title>
              <link>https://ir.nasdaq.com/news-and-events/press-release/tokenized-equities</link>
              <pubDate>{(self.now - timedelta(hours=1)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
              <description>Nasdaq announced a new trading venue.</description>
            </item>"""),
        ]
        items = [narrativa.make_rss_item(entry, feed, self.now) for entry in entries]
        items = [item for item in items if item]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["scope"], "QQQ")
        self.assertEqual(items[0]["source"], "Nasdaq · Relaciones con inversores")
        self.assertEqual(items[0]["published"], "12/12/26 14:00")
        self.assertTrue(items[0]["url"].endswith("nasdaq-reconstitution"))

    def test_company_rss_requires_material_financial_or_governance_news(self):
        feed = next(x for x in narrativa.FEEDS if x["kind"] == "rss_company")
        entry = narrativa.ET.fromstring(f"""<item>
          <title>NVIDIA Reports Record Quarterly Financial Results</title>
          <link>https://nvidia.com/news/earnings</link>
          <pubDate>{(self.now - timedelta(hours=1)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
          <description>Quarterly financial results were reported.</description>
        </item>""")
        self.assertIsNotNone(narrativa.make_rss_item(entry, feed, self.now))
        entry.find("title").text = "NVIDIA Unveils New Gaming Product"
        self.assertIsNone(narrativa.make_rss_item(entry, feed, self.now))

    def test_macro_feed_rejects_items_older_than_24_hours_or_future_dated(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "BLS · Indicadores")
        for published in (self.now - timedelta(hours=24, minutes=1), self.now + timedelta(hours=1)):
            entry = narrativa.ET.fromstring(f"""<item>
              <title>Employment Situation</title>
              <link>https://www.bls.gov/news.release/empsit.nr0.htm</link>
              <pubDate>{published.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
            </item>""")
            self.assertIsNone(narrativa.make_rss_item(entry, feed, self.now))

    def test_every_summary_is_one_complete_punctuated_sentence(self):
        self.assertEqual(
            narrativa.one_sentence("La Reserva Federal publicó una decisión. El resto se omite."),
            "La Reserva Federal publicó una decisión.",
        )
        self.assertEqual(narrativa.one_sentence("Una noticia relevante"), "Una noticia relevante.")
        self.assertEqual(narrativa.one_sentence("¿Qué publicó la Fed? Otra oración."), "¿Qué publicó la Fed?")
        self.assertEqual(narrativa.one_sentence("La Fed dio una señal!"), "La Fed dio una señal!")

    def test_last_good_ignores_previous_theme_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "narrativa.json"
            path.write_text(json.dumps({
                "schema": 2, "themes": [{"label": "Mercados globales"}],
                "updated": "11/12/26 18:00",
            }), encoding="utf-8")
            with patch.object(narrativa, "PUBLIC", path):
                data = narrativa.read_last_good()
        self.assertEqual(data["schema"], 3)
        self.assertEqual(data["items"], [])
        self.assertNotIn("themes", data)


if __name__ == "__main__":
    unittest.main()
