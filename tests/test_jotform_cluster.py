"""Jotform cost-page cluster and the ZoomInfo Apollo button."""
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CLUSTER = [
    ("/pricing/jotform-pricing-tier-calculator/", "Jotform pricing tiers calculator", "/go/jotform-pricing"),
    ("/pricing/jotform-multi-user-vs-enterprise-year-1-cost/", "Jotform Enterprise vs multi-user Year-1 cost", "/go/jotform"),
    ("/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/", "Typeform vs Jotform HIPAA cost", "/go/jotform"),
    ("/pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/", "PandaDoc vs DocuSign vs Jotform Sign", "/go/jotform-pricing"),
    ("/guides/jotform-wix-app-setup-and-pricing-guide/", "Jotform Wix app pricing", "/go/jotform-pricing"),
]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


class TestJotformCluster(unittest.TestCase):
    def test_module_on_each_page(self):
        go_dir = set(os.listdir(os.path.join(ROOT, "go")))
        for slug, _anchor, partner in CLUSTER:
            rel = slug.strip("/") + "/index.html"
            html = read(rel)
            public = read(os.path.join("public", rel))
            self.assertEqual(html, public, rel)
            self.assertNotIn("\u2014", html, rel)
            module = html.split('id="related-jotform-cost-pages"', 1)[1].split("</section>", 1)[0]
            self.assertIn("Related Jotform cost pages", module, rel)
            for other, anchor, _partner in CLUSTER:
                if other == slug:
                    self.assertNotIn(">" + anchor + "<", module, rel)
                    continue
                self.assertIn('href="%s"' % other, module, rel)
                self.assertIn(">" + anchor + "<", module, rel)
            button = re.search(r'<a class="btn-cta" href="([^"]+)" target="_blank" rel="([^"]+)"[^>]*>See Jotform pricing', module)
            self.assertIsNotNone(button, rel)
            self.assertEqual(button.group(1), partner, rel)
            self.assertIn("sponsored", button.group(2), rel)
            self.assertIn("nofollow", button.group(2), rel)
            self.assertIn(partner.strip("/").split("/")[-1], go_dir, partner)

    def test_tier_calculator_is_the_pricing_hub(self):
        multi = read("pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html")
        hero = multi.split("<h1>", 1)[1].split("editorial-workbench", 1)[0]
        self.assertIn(
            'href="/pricing/jotform-pricing-tier-calculator/" data-track="internal-audit">Jotform pricing plans compared</a>',
            hero,
        )
        self.assertNotIn("/go/jotform-pricing", multi)
        home = read("index.html")
        self.assertEqual(home, read("public/index.html"))
        self.assertIn('href="./pricing/jotform-pricing-tier-calculator/">Jotform pricing tier calculator</a>', home)
        self.assertIn(
            "'jotform-hipaa': { url: './pricing/jotform-pricing-tier-calculator/', label: 'Jotform pricing tiers calculator",
            home,
        )
        app = read("assets/app.js")
        self.assertIn('["./pricing/jotform-pricing-tier-calculator/", "Jotform pricing tiers calculator"', app)

    def test_zoominfo_apollo_button_follows_the_answer(self):
        html = read("exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html")
        self.assertEqual(html, read("public/exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html"))
        lead_end = html.find('</p>', html.find('<p class="lead">'))
        calc = html.find('id="zi-summary"')
        early = html.find('href="/go/apollo"', 0, calc)
        self.assertGreater(early, lead_end)
        self.assertLess(early, calc)
        button = html[early - 80:early + 220]
        self.assertIn('rel="sponsored nofollow noopener"', button)
        self.assertIn("View Apollo pricing", html[early:early + 280])
        self.assertIn('href="/go/apollo"', html[calc:])


if __name__ == "__main__":
    unittest.main()
