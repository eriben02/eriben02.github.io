"""Search-query landing pages: titles, first answer, FAQ, and partner buttons."""
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

PAGES = {
    "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html": {
        "title": "Is Typeform HIPAA compliant? – saasbill.io",
        "h1": "Is Typeform HIPAA compliant?",
        "faq": ["Is Typeform HIPAA compliant?", "What is Jotform HIPAA pricing?"],
        "cta": "/go/jotform",
        "links": [
            "/pricing/jotform-pricing-tier-calculator/",
            "/pricing/jotform-multi-user-vs-enterprise-year-1-cost/",
        ],
        "big": "$1,188",
    },
    "pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html": {
        "title": "Jotform sub-accounts and Enterprise price – saasbill.io",
        "h1": "Jotform sub-accounts and Enterprise price",
        "faq": ["Does Jotform have sub-accounts?", "How much is Jotform Enterprise?"],
        "cta": "/go/jotform",
        "links": [
            "/pricing/jotform-pricing-tier-calculator/",
            "/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/",
        ],
        "big": "$4,752",
    },
    "pricing/jotform-pricing-tier-calculator/index.html": {
        "title": "Jotform Bronze price and limits – saasbill.io",
        "h1": "Jotform Bronze price and limits",
        "faq": ["What does Jotform Bronze include?", "Is Jotform Bronze HIPAA compliant?"],
        "cta": "/go/jotform-pricing",
        "links": [
            "/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/",
            "/pricing/jotform-multi-user-vs-enterprise-year-1-cost/",
        ],
        "big": "$408",
    },
    "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html": {
        "title": "Pipedrive vs Monday CRM cost 2026 – saasbill.io",
        "h1": "Pipedrive vs Monday CRM cost 2026",
        "faq": ["Pipedrive vs Monday CRM: what does 1 user cost?", "Does monday CRM have a 3-seat minimum?"],
        "cta": "/go/pipedrive",
        "links": [
            "/compare/close-vs-pipedrive-year-1-cost-calculator/",
            "/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
        ],
        "big": "$432",
    },
    "compare/close-vs-pipedrive-year-1-cost-calculator/index.html": {
        "title": "Close vs Pipedrive cost – saasbill.io",
        "h1": "Close vs Pipedrive cost",
        "faq": ["Close vs Pipedrive: which costs less for a calling team?"],
        "cta": "/go/pipedrive",
        "links": [
            "/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/",
            "/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
        ],
        "big": "$2,760",
    },
}


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


class TestQueryLanding(unittest.TestCase):
    def test_titles_faq_cta_and_prerender(self):
        go_dir = os.path.join(ROOT, "go")
        existing_go = set(os.listdir(go_dir))
        for rel, spec in PAGES.items():
            html = read(rel)
            public = read(os.path.join("public", rel))
            self.assertEqual(html, public, rel)
            title = re.search(r"<title>(.*?)</title>", html).group(1)
            self.assertEqual(title, spec["title"], rel)
            self.assertLessEqual(len(title), 60, title)
            self.assertIn("<h1>%s</h1>" % spec["h1"], html)
            self.assertIn(spec["title"], html)  # og/twitter use the same string
            lead = re.search(r'<p class="lead">(.*?)</p>', html, re.S).group(1)
            self.assertTrue(re.search(r"\$[\d,]+|unknown", lead), rel)
            if "monday-crm" in rel:
                self.assertIn("30 Nov 2026", html, rel)
                self.assertIn("2026-11-30", html, rel)
            else:
                self.assertIn("29 Nov 2026", html, rel)
                self.assertIn("2026-11-29", html, rel)
            hero = html.split("<h1>", 1)[1].split("editorial-workbench", 1)[0]
            if "editorial-workbench" not in html:
                hero = html.split("<h1>", 1)[1].split('class="calc-box', 1)[0]
            self.assertIn(spec["cta"], hero, rel)
            self.assertIn('rel="sponsored nofollow noopener"', hero, rel)
            self.assertIn("Some links are affiliate links. They never change the math.", hero, rel)
            self.assertIn("Who should pick which", html, rel)
            self.assertIn('"@type": "FAQPage"', html, rel)
            for question in spec["faq"]:
                self.assertIn(question, html, rel)
            for link in spec["links"]:
                self.assertIn(link, html, rel)
            self.assertIn('id="shell-big">%s<' % spec["big"], html, rel)
            self.assertNotIn("\u2014", html, rel)
            self.assertNotIn("Best option", html, rel)
            self.assertNotIn("Winner", html, rel)
            for href in re.findall(r'href="(/go/[^"]+)"', html):
                slug = href.strip("/").split("/")[1]
                self.assertIn(slug, existing_go, href)
                self.assertNotIn(slug, ("zendesk", "freshdesk"), href)
        salesforce = read("compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/index.html")
        self.assertIn("/compare/close-vs-pipedrive-year-1-cost-calculator/", salesforce)
        self.assertIn("/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/", salesforce)
        go = read("go/jotform-pricing/index.html")
        self.assertIn("https://www.jotform.com/pricing/?partner=saasbill", go)
        sitemap = read("sitemap.xml")
        self.assertEqual(sitemap, read("public/sitemap.xml"))
        for rel in PAGES:
            slug = "/" + rel[: -len("index.html")]
            self.assertIn("https://saasbill.io%s" % slug, sitemap)
            line = next(row for row in sitemap.splitlines() if slug in row)
            expected_lastmod = "2026-11-30T00:00:00+00:00" if "monday-crm" in rel else "2026-11-29T00:00:00+00:00"
            self.assertIn("<lastmod>%s</lastmod>" % expected_lastmod, line, slug)


if __name__ == "__main__":
    unittest.main()
