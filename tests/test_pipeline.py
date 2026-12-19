"""The ranking uses real figures only: nothing invented, missing means missing, and old data is called old."""
import contextlib
import io
import logging
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import KMI30_REAL_SNAPSHOT, KSE100_TICKERS  # noqa: E402
from src import analysis, data_fetcher, main, report  # noqa: E402

PAGE = ("<table><tr><th>Symbol</th><th>Name</th><th>Price</th><th>EPS Annual</th><th>P/E</th><th>ROE</th></tr>"
        "<tr><td>FFC</td><td>Fauji</td><td>600.00</td><td>60.00</td><td>10.00</td><td>30.00</td></tr></table>")


def stock(**kw):
    return {"ticker": "X", "price": 100.0, "eps": 10.0, "pe": 10.0, "peg": None, "roe_pct": 30.0,
            "debt_to_equity": None, "source": "saved_snapshot", **kw}


class Offline(unittest.TestCase):
    """No test touches the network; page is what the SCSTRade site answers, or an error."""
    page = OSError("offline")

    def setUp(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.requests = mock.Mock()
        if isinstance(self.page, str):
            self.requests.get.return_value.text = self.page
        else:
            self.requests.get.side_effect = self.page
        p = mock.patch.object(data_fetcher, "requests", self.requests)
        p.start()
        self.addCleanup(p.stop)

    def run_main(self, *args):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            code = main.main([*args, "--output-dir", d])
            with open(os.path.join(d, "report.html"), encoding="utf-8") as f:
                return code, out.getvalue(), f.read()


class NoLiveData(Offline):
    def test_only_stocks_with_real_figures(self):
        got = data_fetcher.fetch_all(KSE100_TICKERS)
        self.assertEqual({r["ticker"] for r in got}, set(KMI30_REAL_SNAPSHOT))
        for r in got:
            self.assertEqual(r["price"], KMI30_REAL_SNAPSHOT[r["ticker"]]["price"])
            self.assertEqual((r["peg"], r["debt_to_equity"], r["source"]), (None, None, "saved_snapshot"))

    def test_placeholder_api_is_not_called(self):
        data_fetcher.fetch_all(KSE100_TICKERS)
        self.assertEqual(self.requests.get.call_count, 1)       # the SCSTRade page only

    def test_report(self):
        code, md, html = self.run_main("--top", "50")
        self.assertEqual(code, 0)
        rows = [line for line in md.split("\n") if line.startswith("| ") and "**" in line]
        self.assertEqual(len(rows), 28)                         # 30 real ones, CPHL and NML have no ROE
        for text in (md, html):
            self.assertIn("NOT LIVE DATA for 28 of 28", text)
            self.assertIn("Top-28", text)
            self.assertIn("138 tickers are left out", text)
            for never in ("DOIC", "99.0", "None", "leverage"):
                self.assertNotIn(never, text)

    def test_nothing_known(self):
        code, md, html = self.run_main("--tickers", "DOIC")
        self.assertEqual(code, 1)
        self.assertIn("No stock could be ranked", md)
        self.assertIn("No stock could be ranked", html)

    def test_min_return_leaves_out_unknown_growth(self):
        code, md, _ = self.run_main("--min-return", "20")
        self.assertEqual(code, 1)                               # the snapshot has no growth figures
        self.assertIn("none passed the filter", md)

    def test_lower_case_and_repeated_tickers(self):
        _, md, _ = self.run_main("--tickers", "ffc", "FFC", "gal")
        self.assertIn("Ranked: 2 of 2 tickers", md)


class LivePage(Offline):
    page = PAGE

    def test_live_page_wins_over_the_snapshot(self):
        got = {r["ticker"]: r for r in data_fetcher.fetch_all(["FFC", "GAL"])}
        self.assertEqual((got["FFC"]["price"], got["FFC"]["source"]), (600.0, "scstrade"))
        self.assertEqual(got["GAL"]["source"], "saved_snapshot")

    def test_warning_counts_only_old_figures(self):
        self.assertIn("NOT LIVE DATA for 1 of 2", self.run_main("--tickers", "FFC", "GAL")[1])
        self.assertNotIn("NOT LIVE DATA", self.run_main("--tickers", "FFC")[1])


class Scoring(unittest.TestCase):
    def test_missing_measures_neither_help_nor_hurt(self):
        s = analysis.score_stock(stock())
        self.assertEqual((s["composite_score"], s["measures"], s["score_peg"], s["score_debt"]), (1.0, 2, None, None))
        half = analysis.score_stock(stock(pe=20.0, roe_pct=15.0))
        self.assertEqual(half["composite_score"], 0.5)

    def test_all_measures_use_the_set_weights(self):
        s = analysis.score_stock(stock(peg=2.0, debt_to_equity=1.5))
        self.assertEqual((s["composite_score"], s["measures"]), (0.55, 4))

    def test_a_loss_is_a_bad_pe_not_a_missing_one(self):
        s = analysis.score_stock(stock(eps=-2.0, pe=None, roe_pct=-4.0))
        self.assertEqual((s["score_pe"], s["composite_score"]), (0.0, 0.0))
        self.assertIn("making a loss", report._rationale(s))

    def test_too_few_figures_are_not_ranked(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.assertEqual(analysis.rank_stocks([stock(roe_pct=None)]), [])

    def test_min_return(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        got = analysis.rank_stocks([stock(ticker="A", growth_pct=25.0), stock(ticker="B", growth_pct=5.0), stock(ticker="C")], min_return=20)
        self.assertEqual([(r["ticker"], r["expected_return"], r["rank"]) for r in got], [("A", 25.0, 1)])

    def test_pe_and_roe_clean_up(self):
        self.assertEqual(data_fetcher._pe(None, 100.0, 8.0), 12.5)
        self.assertIsNone(data_fetcher._pe(0.0, 100.0, -1.0))
        self.assertIsNone(data_fetcher._pe(None, 100.0, None))
        self.assertIsNone(data_fetcher._roe(0.0, 3.4))
        self.assertEqual(data_fetcher._roe(0.0, -3.4), 0.0)


if __name__ == "__main__":
    unittest.main()
