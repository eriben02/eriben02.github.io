"""Lemon Squeezy shutdown Year-1 page: verified fees, sources, and links."""
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REL = "exit/lemon-squeezy-shutdown-migration-year-1-cost/index.html"
SLUG = "/exit/lemon-squeezy-shutdown-migration-year-1-cost/"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


class TestLsShutdownYear1(unittest.TestCase):
    def test_page_fees_sources_and_unknowns(self):
        html = read(REL)
        self.assertEqual(html, read(os.path.join("public", REL)))
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertEqual(title, "Lemon Squeezy move: Year-1 fees – saasbill.io")
        self.assertLessEqual(len(title), 60)
        self.assertIn("<h1>Lemon Squeezy shutdown: Year-1 cost of moving</h1>", html)
        self.assertIn("staying on Lemon Squeezy until 31 Mar 2027 and then using Whop costs $2,454.91", html)
        self.assertIn("Checked 14 Dec 2026.", html)
        for needle in (
            "5% + $0.50",
            "1.5% + 2.9% + $0.30 until 1 Dec 2027, then 3.5% + 2.9% + $0.30",
            "2.9% + $0.30",
            "3.9% + $0.40",
            "2.7% + $0.30",
            "3.8% + $0.40, plus $20 a month",
            "https://www.lemonsqueezy.com/pricing",
            "https://docs.lemonsqueezy.com/migration/faq",
            "https://stripe.com/pricing",
            "https://www.paddle.com/pricing",
            "https://polar.sh/docs/merchant-of-record/fees",
            "https://www.creem.io/pricing",
            "https://docs.whop.com/fees",
            "https://stripe.com/pricing/local-payment-methods",
            "https://docs.lemonsqueezy.com/migration/guide/faqs",
            ">unknown<",
            "not published",
            "A longer migration is unknown.",
            "Churn from customers entering a card again is unknown.",
            "sales tax and VAT stay with you",
        ):
            self.assertIn(needle, html, needle)
        self.assertIn('href="/go/whop" target="_blank" rel="sponsored nofollow noopener"', html)
        self.assertIn("Some links are affiliate links. They never change the math.", html)
        other_go = set(re.findall(r'href="(/go/[^"]+)"', html))
        self.assertEqual(other_go, {"/go/whop"})
        self.assertNotIn("\u2014", html)
        self.assertNotIn("&mdash;", html)
        self.assertNotIn("$0.00", html)
        self.assertIn("FAQPage", html)
        for question in (
            "When does Lemon Squeezy stop?",
            "Can subscriptions move automatically?",
            "What does Stripe Managed Payments cost for migrating merchants?",
        ):
            self.assertEqual(html.count(question), 2, question)
        block = html.split('class="related-calc-grid"', 1)[1].split("<details", 1)[0]
        self.assertEqual(block.count("<a "), 3)
        self.assertIn("gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator", block)
        self.assertIn("stripe-vs-paddle-true-cost", block)
        self.assertIn("stripe-billing-0-7-percent-recurring-tax-calculator", block)

    def test_queue_sitemap_and_llms(self):
        for rel in (
            "index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        ):
            self.assertIn("lemon-squeezy-shutdown-migration-year-1-cost", read(rel), rel)
            self.assertEqual(read(rel), read(os.path.join("public", rel)))
        home = read("index.html")
        directory = home[home.index('id="site-directory"'):]
        self.assertIn("./exit/lemon-squeezy-shutdown-migration-year-1-cost/", directory)
        sitemap = read("sitemap.xml")
        self.assertEqual(sitemap, read("public/sitemap.xml"))
        self.assertIn("https://saasbill.io" + SLUG, sitemap)
        line = next(row for row in sitemap.splitlines() if SLUG in row)
        self.assertIn("<lastmod>2026-12-14T00:00:00+00:00</lastmod>", line)
        for name in ("llms.txt", "llms-full.txt"):
            text = read(name)
            self.assertEqual(text, read(os.path.join("public", name)))
            self.assertIn("https://saasbill.io" + SLUG, text)
        queue = json.loads(read("data/publishing_queue.json"))
        item = next(row for row in queue if row["slug"] == SLUG)
        self.assertEqual(item["status"], "published")
        self.assertEqual(item["published_at"], "2026-12-14")
        self.assertEqual(item["primary_affiliate"], "whop")
        self.assertIn("2.7% + $0.30", item["verification_note"])
        self.assertIn("not published", item["verification_note"])

    def test_js_matches_python(self):
        import sys
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        from build_ls_shutdown_year1 import CALC_JS, calc_move

        cases = []
        for revenue in (100, 5000, 20000):
            for txn in (1, 100, 333.5):
                for step in (0, 4, 7):
                    row = calc_move(revenue, txn, step)
                    cases.append({
                        "rev": revenue,
                        "txn": txn,
                        "step": step,
                        "whop": next(item["total"] for item in row["rows"] if item["id"] == "whop"),
                        "smp": next(item["total"] for item in row["rows"] if item["id"] == "smp"),
                        "polar": next(item["name"] for item in row["rows"] if item["id"] == "polar"),
                        "stay": row["stay_cents"],
                    })
        script = CALC_JS + "\nprocess.stdout.write(JSON.stringify(%s.map(function (c) { var r = calcLsMove(c.rev, c.txn, c.step); return {whop: r.whop, smp: r.smp, polar: r.polar.name, stay: r.stayCents}; })));\n" % json.dumps(cases)
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        got = json.loads(proc.stdout)
        for case, actual in zip(cases, got):
            self.assertEqual(actual["whop"], case["whop"])
            self.assertEqual(actual["smp"], case["smp"])
            self.assertEqual(actual["polar"], case["polar"])
            self.assertEqual(actual["stay"], case["stay"])


if __name__ == "__main__":
    unittest.main()
