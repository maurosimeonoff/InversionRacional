import importlib.util
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "narrativa", Path(__file__).resolve().parents[1] / "narrativa.py"
)
narrativa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(narrativa)


class OfficialNewsTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 12, 18, 0, tzinfo=timezone.utc)

    def atom(self, title, cik, published, summary="", url="https://www.sec.gov/Archives/edgar/data/example"):
        return f"""<entry xmlns="http://www.w3.org/2005/Atom">
          <title>{title} ({cik}) (Filer)</title>
          <link rel="alternate" href="{url}"/>
          <updated>{published.isoformat().replace('+00:00', 'Z')}</updated>
          <summary type="html">{summary}</summary>
        </entry>"""

    def test_sources_are_primary_and_portfolio_focused(self):
        self.assertEqual(len(narrativa.FEEDS), 8)
        self.assertEqual(narrativa.MAX_ITEMS, 8)
        self.assertEqual(narrativa.WINDOW_HOURS, 24)
        self.assertTrue(all(feed["url"].startswith("https://") for feed in narrativa.FEEDS))
        self.assertEqual(narrativa.ISSUERS["0001067983"], ("Berkshire Hathaway", "BRK"))
        self.assertEqual(narrativa.ISSUERS["0000320193"][1], "SPY · QQQ")

    def test_sec_filings_only_include_watchlist_issuers_and_form_category(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "SEC · 8-K")
        xml = f"""<feed xmlns="http://www.w3.org/2005/Atom">
          {self.atom("8-K - BERKSHIRE HATHAWAY INC.", "0001067983", self.now - timedelta(hours=2),
                     "Filed: 2026-12-12; Accession Number: 123; Size: 2 MB; Items: 2.02 Results of Operations and Financial Condition")}
          {self.atom("8-K - UNRELATED COMPANY", "0000000000", self.now - timedelta(hours=1))}
          {self.atom("8-K - BERKSHIRE HATHAWAY INC.", "0001067983", self.now - timedelta(hours=26))}
        </feed>"""
        items = narrativa.parse_feed_xml(feed, xml, self.now)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["scope"], "BRK")
        self.assertEqual(items[0]["source"], "SEC · EDGAR")
        self.assertIn("informó ante la SEC", items[0]["source_text"])
        self.assertIn("2.02 Results of Operations", items[0]["source_text"])

    def test_sec_fallback_describes_filing_without_inventing_materiality(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "SEC · 10-Q")
        xml = f"""<feed xmlns="http://www.w3.org/2005/Atom">
          {self.atom("10-Q - BERKSHIRE HATHAWAY INC.", "0001067983", self.now - timedelta(hours=3))}
        </feed>"""
        items = narrativa.parse_feed_xml(feed, xml, self.now)
        self.assertEqual(len(items), 1)
        self.assertEqual(
            items[0]["sentence"],
            "Berkshire Hathaway presentó un formulario 10-Q ante la SEC.",
        )
        self.assertEqual(items[0]["source_text"], "")

    def test_macro_feed_is_assigned_to_all_three_portfolio_exposures(self):
        feed = next(x for x in narrativa.FEEDS if x["name"] == "BLS · Inflación")
        xml = f"""<rss><channel><item>
          <title>Consumer Price Index - December 2026</title>
          <link>https://www.bls.gov/news.release/cpi.nr0.htm</link>
          <pubDate>{(self.now - timedelta(hours=1)).strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>
          <description>Consumer prices increased modestly in November. Energy prices declined.</description>
        </item></channel></rss>"""
        items = narrativa.parse_feed_xml(feed, xml, self.now)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["scope"], "SPY · QQQ · BRK")
        self.assertEqual(items[0]["source"], "BLS · Inflación")
        self.assertEqual(items[0]["sentence"], "Consumer prices increased modestly in November.")

    def test_nasdaq_feed_filters_to_index_specific_announcements(self):
        feed = next(x for x in narrativa.FEEDS if x["kind"] == "nasdaq")
        self.assertTrue(narrativa.NASDAQ_RELEVANT.search("Nasdaq announces Nasdaq-100 annual reconstitution"))
        self.assertFalse(narrativa.NASDAQ_RELEVANT.search("Nasdaq reports quarterly revenue"))
        self.assertEqual(feed["scope"], "QQQ")

    def test_one_sentence_keeps_one_complete_statement_and_punctuation(self):
        self.assertEqual(
            narrativa.one_sentence("La Reserva Federal publicó una decisión. El resto se omite."),
            "La Reserva Federal publicó una decisión.",
        )
        self.assertEqual(narrativa.one_sentence("Una noticia relevante"), "Una noticia relevante.")
        self.assertEqual(narrativa.one_sentence("¿Qué publicó la Fed? Otra oración."), "¿Qué publicó la Fed?")
        self.assertEqual(narrativa.one_sentence("La Fed dio una señal!"), "La Fed dio una señal!")

    def test_last_good_discards_old_theme_schema(self):
        self.assertEqual(narrativa.SCHEMA, 3)
        data = narrativa.read_last_good()
        self.assertNotIn("themes", data)
        self.assertIsInstance(data["items"], list)


if __name__ == "__main__":
    unittest.main()
