"""Stripe $1 subscription fee page: answer, sources, links, and queue."""
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REL = "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html"
SLUG = "/pricing/stripe-micro-subscription-fixed-fee-calculator/"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


class TestStripeMicroFee(unittest.TestCase):
    def test_page_answer_sources_and_layout(self):
        html = read(REL)
        self.assertEqual(html, read(os.path.join("public", REL)))
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertEqual(title, "Stripe fees on a $1 subscription – saasbill.io")
        self.assertLessEqual(len(title), 60)
        self.assertIn("<h1>Stripe fees on a $1 subscription</h1>", html)
        self.assertIn(
            "On a $1 charge, Stripe's 2.9% + $0.30 takes $0.33 (33%). Billed yearly at $12, it is $0.65 (5.4%).",
            html,
        )
        self.assertIn("1 Dec 2026", html)
        self.assertIn("https://stripe.com/pricing", html)
        self.assertIn("https://stripe.com/billing/pricing", html)
        self.assertIn("https://www.paddle.com/pricing", html)
        self.assertIn("https://www.lemonsqueezy.com/pricing", html)
        self.assertIn("https://docs.lemonsqueezy.com/help/getting-started/fees", html)
        self.assertIn("https://docs.whop.com/fees", html)
        self.assertIn("not verified", html)
        self.assertIn("Who should pick which", html)
        self.assertIn("How to cut the fixed fee", html)
        self.assertIn('"@type": "FAQPage"', html)
        self.assertIn("/go/whop", html)
        self.assertIn('rel="sponsored nofollow noopener"', html)
        self.assertIn("Some links are affiliate links. They never change the math.", html)
        self.assertNotIn("\u2014", html)
        self.assertNotIn("Best option", html)
        self.assertNotIn("Winner", html)
        for link in (
            "/faq/stripe-vs-paddle-true-cost/",
            "/compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/",
            "/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/",
        ):
            self.assertIn(link, html)
        self.assertTrue(os.path.isdir(os.path.join(ROOT, "go", "whop")))

    def test_backlinks_queue_and_sitemap(self):
        for rel in (
            "faq/stripe-vs-paddle-true-cost/index.html",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "index.html",
        ):
            self.assertIn("stripe-micro-subscription-fixed-fee-calculator", read(rel), rel)
            self.assertEqual(read(rel), read(os.path.join("public", rel)))
        sitemap = read("sitemap.xml")
        self.assertEqual(sitemap, read("public/sitemap.xml"))
        self.assertIn("https://saasbill.io" + SLUG, sitemap)
        line = next(row for row in sitemap.splitlines() if SLUG in row)
        self.assertIn("<lastmod>2026-12-01T00:00:00+00:00</lastmod>", line)
        queue = json.loads(read("data/publishing_queue.json"))
        item = next(row for row in queue if row["slug"] == SLUG)
        self.assertEqual(item["status"], "published")
        self.assertIn("whop.com/pricing did not show a rate card", item["verification_note"])


if __name__ == "__main__":
    unittest.main()
