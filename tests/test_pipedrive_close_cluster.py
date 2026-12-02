"""Pipedrive and Close cost-page cluster, plus the Lemon Squeezy wind-down note."""
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

CLUSTER = [
    ("/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/", "Pipedrive vs Salesforce Year-1 cost", "/go/pipedrive", "See Pipedrive pricing", "../../go/pipedrive/"),
    ("/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/", "monday CRM vs Pipedrive seat minimums", "/go/pipedrive", "See Pipedrive pricing", "/go/pipedrive"),
    ("/compare/close-vs-pipedrive-year-1-cost-calculator/", "Close vs Pipedrive Year-1 cost with calling", "/go/close", "View Close pricing", "/go/pipedrive"),
    ("/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/", "Close CRM vs HubSpot Sales Hub for 5 to 20 reps", "/go/close", "View Close pricing", "/go/close"),
    ("/compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/", "Pipedrive vs HubSpot Sales Hub Year-1 cost", "/go/pipedrive", "See Pipedrive pricing", "/go/pipedrive"),
]

HERO_LABEL = {
    "/compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/": "Try Pipedrive (14-day trial)",
    "/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/": "View Close pricing",
    "/compare/close-vs-pipedrive-year-1-cost-calculator/": "See Pipedrive pricing",
    "/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/": "See Pipedrive pricing",
    "/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/": "See Pipedrive pricing",
}

WINDDOWN = "Lemon Squeezy closed new store sign-ups on 16 Nov 2026 and stops processing payments on 31 Mar 2027."
WINDDOWN_PAGES = (
    "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
    "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html",
)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


class TestPipedriveCloseCluster(unittest.TestCase):
    def test_module_on_each_page(self):
        go_dir = set(os.listdir(os.path.join(ROOT, "go")))
        for slug, _anchor, partner, label, _hero in CLUSTER:
            rel = slug.strip("/") + "/index.html"
            html = read(rel)
            public = read(os.path.join("public", rel))
            self.assertEqual(html, public, rel)
            self.assertNotIn("\u2014", html, rel)
            module = html.split('id="related-pipedrive-close-cost-pages"', 1)[1].split("</section>", 1)[0]
            self.assertIn("Related Pipedrive and Close cost pages", module, rel)
            self.assertEqual(module.count("<li>"), 4, rel)
            for other, anchor, _partner, _label, _hero_href in CLUSTER:
                if other == slug:
                    self.assertNotIn(">" + anchor + "<", module, rel)
                    continue
                self.assertIn('href="%s"' % other, module, rel)
                self.assertIn(">" + anchor + "<", module, rel)
            button = re.search(
                r'<a class="btn-cta" href="([^"]+)" target="_blank" rel="([^"]+)"[^>]*>%s' % re.escape(label),
                module,
            )
            self.assertIsNotNone(button, rel)
            self.assertEqual(button.group(1), partner, rel)
            self.assertIn("sponsored", button.group(2), rel)
            self.assertIn("nofollow", button.group(2), rel)
            self.assertIn("noopener", button.group(2), rel)
            self.assertEqual(module.count('class="btn-cta"'), 1, rel)
            self.assertIn(partner.strip("/").split("/")[-1], go_dir, partner)

    def test_existing_partner_button_follows_the_answer(self):
        for slug, _anchor, _partner, _label, hero_href in CLUSTER:
            rel = slug.strip("/") + "/index.html"
            html = read(rel)
            lead_end = html.find("</p>", html.find('<p class="lead">'))
            calc = html.find("editorial-workbench")
            self.assertGreater(calc, lead_end, rel)
            early = html.find('href="%s"' % hero_href, lead_end, calc)
            self.assertGreater(early, lead_end, rel)
            button = html[early - 120:early + 280]
            self.assertIn('rel="sponsored nofollow noopener"', button, rel)
            self.assertIn(HERO_LABEL[slug], html[early:early + 220], rel)


class TestLemonSqueezyWinddown(unittest.TestCase):
    def test_note_once_near_the_provider_table(self):
        for rel in WINDDOWN_PAGES:
            html = read(rel)
            self.assertEqual(html, read(os.path.join("public", rel)), rel)
            self.assertEqual(html.count(WINDDOWN), 1, rel)
            self.assertIn(
                'href="https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy"',
                html,
                rel,
            )
            self.assertIn("Accessed 2 Dec 2026.", html, rel)
            self.assertNotIn("\u2014", WINDDOWN)
            note_at = html.find(WINDDOWN)
            if "micro-tbody" in html:
                table_end = html.find("</table>", html.find('id="micro-tbody"'))
            else:
                table_end = html.find("</table>", html.find("Monthly fees"))
            self.assertGreater(note_at, table_end, rel)
            self.assertLess(note_at - table_end, 800, rel)
        gumroad = read(WINDDOWN_PAGES[0])
        self.assertNotIn("No shutdown date has been announced", gumroad)
        self.assertIn("The note under the fee table states the dates", gumroad)


if __name__ == "__main__":
    unittest.main()
