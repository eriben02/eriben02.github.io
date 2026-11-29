"""Pipedrive vs Salesforce Starter and Pro Suite. Prices rechecked 2026-11-29."""
import json
import os
import re
import unittest

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REL = "compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/index.html"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class TestPipedriveSalesforce(unittest.TestCase):
    def page(self):
        root = read(os.path.join(BASE, REL))
        public = read(os.path.join(BASE, "public", REL))
        self.assertEqual(root, public)
        return root

    def test_copy_sources_and_affiliate(self):
        html = self.page()
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertLess(len(title), 60, title)
        self.assertEqual(title, "Pipedrive vs Salesforce 2026 Year-1 – saasbill.io")
        self.assertEqual(title, re.search(r'property="og:title" content="(.*?)"', html).group(1))
        self.assertEqual(title, re.search(r'name="twitter:title" content="(.*?)"', html).group(1))
        description = re.search(r'<meta name="description" content="(.*?)"', html).group(1)
        self.assertLess(len(description), 155, description)
        self.assertIn("2026", description)
        self.assertIn("Year-1", description)
        self.assertIn("$1,500", description)
        self.assertIn("$2,340", description)
        self.assertEqual(description, re.search(r'property="og:description" content="(.*?)"', html).group(1))
        self.assertIn("<h1>Pipedrive vs Salesforce Year-1 cost</h1>", html)
        lead = re.search(r'<p class="lead">(.*?)</p>', html).group(1)
        self.assertIn("2026", lead)
        self.assertIn("$1,500", lead)
        self.assertIn("$2,340", lead)
        self.assertEqual(html.count(lead), 1)
        self.assertIn("Lowest Year-1 cost:", html)
        self.assertNotIn("Best option", html)
        self.assertNotIn("Winner", html)
        self.assertNotIn("answer first", html.lower())
        self.assertNotIn("SaaSTruth", html)
        self.assertNotIn("Erik", html)
        self.assertNotIn("—", html)
        self.assertNotIn("&mdash;", html)
        self.assertIn("https://www.pipedrive.com/en/pricing", html)
        self.assertIn("https://www.pipedrive.com/en/features/leadbooster", html)
        self.assertIn("https://support.pipedrive.com/en/article/new-pipedrive-plans", html)
        self.assertIn("https://www.salesforce.com/editions-pricing/sales-cloud/", html)
        self.assertIn("https://www.salesforce.com/sales/pricing/", html)
        self.assertIn("https://www.salesforce.com/platform/pricing-add-ons/", html)
        self.assertIn("https://www.salesforce.com/en-us/wp-content/uploads/sites/4/documents/all-add-ons.pdf", html)
        self.assertIn("29 Nov 2026", html)
        self.assertNotIn("5 Nov 2026", html)
        self.assertIn("src-cluster", html)
        self.assertGreaterEqual(html.count('href="../../go/pipedrive/"'), 2)
        self.assertIn('data-cta-location="hero"', html)
        self.assertIn('data-cta-location="workbench"', html)
        self.assertIn("See Pipedrive pricing", html)
        self.assertIn('rel="sponsored nofollow noopener"', html)
        self.assertNotIn("salesforce.com\" class=\"btn", html)
        self.assertNotRegex(html, r'btn-cta[^>]*salesforce\.com|salesforce\.com[^<]*btn-cta')
        self.assertEqual(html.count("Some links are affiliate links. They never change the math."), 1)
        self.assertIn("unknown", html)
        self.assertIn("$1,500", html)
        self.assertIn("$2,340", html)
        self.assertIn("$6,000", html)
        self.assertIn("$7,500", html)
        self.assertIn('id="shell-big">$1,500<', html)
        self.assertIn('id="shell-sticker">$1,500 / yr<', html)
        self.assertIn('id="shell-gap">+$4,500<', html)
        self.assertIn('id="shell-amt-base">$1,500<', html)
        self.assertIn('id="shell-amt-seats">$2,340<', html)
        self.assertIn('id="shell-amt-hidden">$6,000<', html)
        self.assertIn("Salesforce Starter, 5 seats", html)
        self.assertNotIn('id="shell-big">$0<', html)
        self.assertNotIn('id="shell-sticker">$0<', html)
        self.assertNotIn('id="shell-gap">$0<', html)
        self.assertIn("mobile-cards", html)
        self.assertNotIn("<td>", html)
        self.assertNotIn("<style", html.lower())
        self.assertGreaterEqual(len(html.encode("utf-8")), 20 * 1024)
        self.assert_faq_matches_jsonld(html)
        self.assert_crm_related_links(html)
        self.assert_inbound_from_crm_pages()
        home = read(os.path.join(BASE, "index.html"))
        self.assertEqual(home, read(os.path.join(BASE, "public", "index.html")))
        self.assertIn("./compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/", home)
        with open(os.path.join(BASE, "data", "publishing_queue.json"), encoding="utf-8") as handle:
            queue = json.load(handle)
        item = next(row for row in queue if row["priority"] == 14)
        self.assertEqual(item["status"], "published")
        self.assertEqual(item["published_at"], "2026-11-05")
        self.assertEqual(
            item["url"],
            "https://saasbill.io/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
        )
        self.assertEqual(item["primary_affiliate"], "pipedrive")
        sitemap = read(os.path.join(BASE, "sitemap.xml"))
        self.assertEqual(sitemap, read(os.path.join(BASE, "public", "sitemap.xml")))
        self.assertIn(
            "<loc>https://saasbill.io/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/</loc><lastmod>2026-11-29T00:00:00+00:00</lastmod>",
            sitemap,
        )
        for name in ("llms.txt", "llms-full.txt"):
            text = read(os.path.join(BASE, name))
            self.assertEqual(text, read(os.path.join(BASE, "public", name)))
            self.assertIn("Checked 2026-11-29.", text)
            self.assertIn("$1,500", text)
            self.assertIn("$2,340", text)

    def assert_faq_matches_jsonld(self, html):
        visible = re.findall(
            r'<div class="faq-item".*?<h3 itemprop="name">(.*?)</h3>.*?<p itemprop="text">(.*?)</p>',
            html,
            re.S,
        )
        self.assertGreaterEqual(len(visible), 4)
        self.assertLessEqual(len(visible), 6)
        questions = " ".join(q for q, _ in visible)
        self.assertIn("cheaper for a small team", questions)
        self.assertIn("Year-1 cost", questions)
        self.assertIn("free trial", questions.lower())
        self.assertIn("add-ons", questions.lower())
        block = html.split('"@type": "FAQPage"', 1)[1].split("</script>", 1)[0]
        for question, answer in visible:
            self.assertIn(json.dumps(question)[1:-1], block)
            self.assertIn(json.dumps(answer)[1:-1], block)
            self.assertIn("29 Nov 2026", answer)

    def assert_crm_related_links(self, html):
        grid = html.split('class="related-calc-grid"', 1)[1].split("<details", 1)[0]
        hrefs = re.findall(r'href="([^"]+)"', grid)
        self.assertEqual(
            hrefs,
            [
                "../../compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/",
                "../../compare/close-vs-pipedrive-year-1-cost-calculator/",
                "../../pricing/pipedrive-true-year-1-cost-calculator/",
            ],
        )

    def assert_inbound_from_crm_pages(self):
        expected = {
            "compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/index.html": "../pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
            "compare/close-vs-pipedrive-year-1-cost-calculator/index.html": "../pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
            "pricing/pipedrive-true-year-1-cost-calculator/index.html": "../compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
        }
        for rel, href in expected.items():
            root = read(os.path.join(BASE, rel))
            public = read(os.path.join(BASE, "public", rel))
            self.assertEqual(root, public, rel)
            self.assertIn('href="%s"' % href, root, rel)
            self.assertIn("Pipedrive vs Salesforce Year-1 cost", root)


if __name__ == "__main__":
    unittest.main()
