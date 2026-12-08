"""Stripe UK vs Square Year-1 card fee page: answer, rates, links, and queue."""
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REL = "pricing/stripe-uk-vs-square-card-fees-year-1-calculator/index.html"
SLUG = "/pricing/stripe-uk-vs-square-card-fees-year-1-calculator/"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


class TestStripeUkSquare(unittest.TestCase):
    def test_page_answer_sources_and_layout(self):
        html = read(REL)
        self.assertEqual(html, read(os.path.join("public", REL)))
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertEqual(title, "Stripe UK vs Square Year-1 fees – saasbill.io")
        self.assertLessEqual(len(title), 60)
        self.assertIn("<h1>What do Stripe UK card fees cost versus Square in Year 1?</h1>", html)
        self.assertIn(
            "On £10,000 a month online and £5,000 in person, with a £25 average sale, 20% premium UK cards and 5% EEA cards, Square's Year-1 card fees are £4,041.00 (2.2%). Stripe's are £4,212.00 (2.3%).",
            html,
        )
        self.assertIn("Checked 8 Dec 2026.", html)
        self.assertIn("2026-12-08T00:00:00+00:00", html)
        self.assertIn("https://stripe.com/gb/pricing", html)
        self.assertIn("https://squareup.com/gb/en/pricing", html)
        self.assertIn("https://support.stripe.com/questions/what-s-the-difference-between-standard-and-premium-cards", html)
        self.assertIn("https://beyondthebasket.beehiiv.com/p/beyond-the-basket-31-07-26", html)
        self.assertIn("https://www.blinkpayment.co.uk/stripe-pricing-increase/", html)
        self.assertIn("1.4% + 10p", html)
        self.assertIn("2.9% + 10p", html)
        self.assertIn("1.5% + 20p", html)
        self.assertIn("2.8% + 20p", html)
        self.assertIn("2.5% + 20p", html)
        self.assertIn("3.15% + 20p", html)
        self.assertIn("1.4% + 25p", html)
        self.assertIn("2.5% + 25p", html)
        self.assertIn("1.75%", html)
        self.assertIn("does not publish a separate premium rate", html)
        self.assertIn("not Stripe's own wording", html)
        self.assertIn("Lowest Year-1 fees: Square at £4,041.00.", html)
        self.assertIn("Square is £171.00 lower.", html)
        self.assertIn('"@type": "FAQPage"', html)
        self.assertIn('id="uksq-share-note" hidden style="display:none"', html)
        self.assertIn(">Show calculation<", html)
        self.assertIn("True Year-1 cost", html)
        self.assertNotIn("/go/", html)
        self.assertNotIn("reddit", html.lower())
        self.assertNotIn("Some links are affiliate links. They never change the math.", html)
        self.assertNotIn("\u2014", html)
        self.assertNotIn("Best option", html)
        self.assertNotIn("Winner", html)
        self.assertNotIn("SaaSTruth", html)
        for label in ("Provider", "Year-1 fees", "Effective rate", "Fee", "Stripe UK", "Square UK"):
            self.assertIn('data-label="%s"' % label, html)
        lib = html.split("function uksqMoney", 1)[1].split("/* uksq-lib-end */", 1)[0]
        runner = "function uksqMoney" + lib + "\nprocess.stdout.write(JSON.stringify(uksqBuildPayload()));"
        out = json.loads(subprocess.check_output(["node", "-e", runner], text=True))
        self.assertEqual(out["defaults"]["stripePence"], 421200)
        self.assertEqual(out["defaults"]["squarePence"], 404100)
        self.assertEqual(out["onlineStandard"]["stripePence"], 42000)
        self.assertEqual(out["onlineStandard"]["squarePence"], 46800)
        self.assertEqual(out["personStandard"]["squarePence"], 21000)
        self.assertEqual(out["onlinePremium"]["stripePence"], 36000)
        self.assertEqual(out["onlinePremium"]["squarePence"], 19800)
        self.assertEqual(out["empty"]["stripeRate"], "unknown")

    def test_backlinks_queue_sitemap_and_directory(self):
        for rel in (
            "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "index.html",
        ):
            self.assertIn("stripe-uk-vs-square-card-fees-year-1-calculator", read(rel), rel)
            self.assertEqual(read(rel), read(os.path.join("public", rel)))
        home = read("index.html")
        cards = home[home.index('id="all-calculators"'):home.index('id="site-directory"')]
        directory = home[home.index('id="site-directory"'):]
        self.assertIn("./pricing/stripe-uk-vs-square-card-fees-year-1-calculator/", cards)
        self.assertIn("./pricing/stripe-uk-vs-square-card-fees-year-1-calculator/", directory)
        sitemap = read("sitemap.xml")
        self.assertEqual(sitemap, read("public/sitemap.xml"))
        self.assertIn("https://saasbill.io" + SLUG, sitemap)
        line = next(row for row in sitemap.splitlines() if SLUG in row)
        self.assertIn("<lastmod>2026-12-08T00:00:00+00:00</lastmod>", line)
        for name in ("llms.txt", "llms-full.txt"):
            text = read(name)
            self.assertEqual(text, read(os.path.join("public", name)))
            self.assertIn("https://saasbill.io" + SLUG, text)
        queue = json.loads(read("data/publishing_queue.json"))
        item = next(row for row in queue if row["slug"] == SLUG)
        self.assertEqual(item["status"], "published")
        self.assertEqual(item["url"], "https://saasbill.io" + SLUG)
        self.assertEqual(item["published_at"], "2026-12-08")
        self.assertIn("1.4% + 10p", item["verification_note"])
        self.assertIn("Bacs Direct Debit", item["verification_note"])
        self.assertNotIn("reddit.com", item["verification_note"])


if __name__ == "__main__":
    unittest.main()
