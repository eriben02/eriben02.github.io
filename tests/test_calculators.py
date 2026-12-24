import json
import os
import re
import subprocess
import sys
import unittest
from urllib.parse import urlparse

# Repo root (this file lives in tests/). The published site is copied from public/ to the root for GitHub Pages.
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
from layout import CF_WEB_ANALYTICS  # noqa: E402

# These pages repeat the footer sentence next to the first partner button.
HERO_AFFILIATE_NOTE = {
    "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
    "pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html",
    "pricing/jotform-pricing-tier-calculator/index.html",
    "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
    "compare/close-vs-pipedrive-year-1-cost-calculator/index.html",
    "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html",
    "exit/lemon-squeezy-shutdown-migration-year-1-cost/index.html",
}


def load_tools_and_affiliates():
    with open(os.path.join(DATA_DIR, "tools.json")) as f:
        tools = json.load(f)
    with open(os.path.join(DATA_DIR, "affiliate_links.json")) as f:
        affiliates = json.load(f)
    return {t["id"]: t for t in tools}, tools, affiliates


def run_homepage_js_calc(seats, ai_vol, mode, cat="ALL"):
    """Executes the exact JS calculator functions embedded in public/index.html via Node.js."""
    with open(os.path.join(PUBLIC_DIR, "index.html")) as f:
        html = f.read()
    m = re.search(r"<script>\s*(const TOOLS = .*?)\['cat-filter'", html, re.S)
    if not m:
        raise RuntimeError("Could not extract calculator script from public/index.html")
    js_core = m.group(1)
    runner = f"""
    {js_core}
    const cat = {json.dumps(cat)};
    const seats = {seats};
    const aiVol = {ai_vol};
    const mode = {json.dumps(mode)};
    const filtered = TOOLS.filter(t => {{
      if (cat === 'ALL') return t.category !== 'Payment Processors & MoR';
      return t.category === cat;
    }});
    const rows = filtered.map(t => calcToolYear1(t, seats, aiVol, mode));
    rows.sort((a, b) => a.year1Total - b.year1Total);
    console.log(JSON.stringify(rows));
    """
    res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


class TestSaaSBillCalculators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tools_by_id, cls.tools_list, cls.affiliates = load_tools_and_affiliates()

    def test_1_user_vs_5_users_seat_minimums(self):
        """1 user vs 5 users: monday CRM 3-seat minimum & buckets, Close CRM 1:1, Pipedrive 1:1, HubSpot Marketing Pro 3-seat base."""
        rows_1 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=1, ai_vol=0, mode="annual")}
        rows_4 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=4, ai_vol=0, mode="annual")}
        rows_5 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=5, ai_vol=0, mode="annual")}

        # monday-crm (Basic: $12/seat annual): 1 user -> 3 billed seats ($36/mo = $432/yr); 4 users -> 5 billed seats ($60/mo = $720/yr)
        self.assertEqual(rows_1["monday-crm"]["effSeats"], 3)
        self.assertEqual(rows_1["monday-crm"]["year1Total"], 3 * 12 * 12)
        self.assertEqual(rows_4["monday-crm"]["effSeats"], 5)
        self.assertEqual(rows_4["monday-crm"]["year1Total"], 5 * 12 * 12)
        self.assertEqual(rows_5["monday-crm"]["effSeats"], 5)
        self.assertEqual(rows_5["monday-crm"]["year1Total"], 5 * 12 * 12)
        rows_32 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=32, ai_vol=0, mode="annual")}
        rows_45 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=45, ai_vol=0, mode="annual")}
        rows_51 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=51, ai_vol=0, mode="annual")}
        self.assertEqual(rows_32["monday-crm"]["effSeats"], 40)
        self.assertEqual(rows_45["monday-crm"]["effSeats"], 50)
        self.assertEqual(rows_51["monday-crm"]["effSeats"], 200)

        # close-crm (Essentials: $35/user annual): 1 user -> $35*12 = $420/yr; 5 users -> 5*$35*12 = $2,100/yr
        self.assertEqual(rows_1["close-crm"]["effSeats"], 1)
        self.assertEqual(rows_1["close-crm"]["year1Total"], 1 * 35 * 12)
        self.assertEqual(rows_5["close-crm"]["effSeats"], 5)
        self.assertEqual(rows_5["close-crm"]["year1Total"], 5 * 35 * 12)

        # pipedrive-crm: 1:1 seat billing ($14/mo = $168/yr for 1 user; $70/mo = $840/yr for 5 users)
        self.assertEqual(rows_1["pipedrive-crm"]["effSeats"], 1)
        self.assertEqual(rows_1["pipedrive-crm"]["year1Total"], 1 * 14 * 12)
        self.assertEqual(rows_5["pipedrive-crm"]["effSeats"], 5)
        self.assertEqual(rows_5["pipedrive-crm"]["year1Total"], 5 * 14 * 12)

        # hubspot-marketing-pro: $800/mo includes 3 seats (+$3,000 onboarding = $12,600/yr at 1-3 seats); at 5 seats adds 2 * $45 = $890/mo ($13,680/yr)
        self.assertEqual(rows_1["hubspot-marketing-pro"]["monthlySoftware"], 800)
        self.assertEqual(rows_1["hubspot-marketing-pro"]["year1Total"], 800 * 12 + 3000)
        self.assertEqual(rows_5["hubspot-marketing-pro"]["monthlySoftware"], 890)
        self.assertEqual(rows_5["hubspot-marketing-pro"]["year1Total"], 890 * 12 + 3000)

    def test_annual_vs_monthly_billing(self):
        """Annual vs Monthly billing for HubSpot, Jotform HIPAA, Close CRM, monday CRM, and 1Password Business."""
        rows_ann_1 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=1, ai_vol=0, mode="annual")}
        rows_mo_1 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=1, ai_vol=0, mode="monthly")}
        rows_ann = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=5, ai_vol=0, mode="annual")}
        rows_mo = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=5, ai_vol=0, mode="monthly")}

        # HubSpot Sales Pro (5 seats): $90*5*12 + $1500 = $6,900 annual; $100*5*12 + $1500 = $7,500 monthly
        self.assertEqual(rows_ann["hubspot-sales-pro"]["year1Total"], 6900)
        self.assertEqual(rows_mo["hubspot-sales-pro"]["year1Total"], 7500)

        # Jotform HIPAA Gold (1-user flat plan): $99*12 = $1,188 annual; $129*12 = $1,548 monthly
        self.assertEqual(self.tools_by_id["jotform-hipaa"]["advertised_monthly_price_usd"], 99)
        self.assertEqual(self.tools_by_id["jotform-hipaa"]["monthly_billing_price_usd"], 129)
        self.assertEqual(rows_ann["jotform-hipaa"]["year1Total"], 1188)
        self.assertEqual(rows_mo["jotform-hipaa"]["year1Total"], 1548)

        # Close CRM (Essentials): $35/user/mo annual vs $49/user/mo monthly
        self.assertEqual(self.tools_by_id["close-crm"]["name"], "Close CRM (Essentials)")
        self.assertEqual(self.tools_by_id["close-crm"]["advertised_monthly_price_usd"], 35)
        self.assertEqual(self.tools_by_id["close-crm"]["monthly_billing_price_usd"], 49)
        self.assertEqual(rows_ann["close-crm"]["year1Total"], 5 * 35 * 12)  # $2,100
        self.assertEqual(rows_mo["close-crm"]["year1Total"], 5 * 49 * 12)   # $2,940

        # monday CRM (Basic): $12/seat/mo annual vs $18/seat/mo monthly (with 3-seat minimum)
        self.assertEqual(self.tools_by_id["monday-crm"]["name"], "monday CRM (Basic)")
        self.assertEqual(self.tools_by_id["monday-crm"]["advertised_monthly_price_usd"], 12)
        self.assertEqual(self.tools_by_id["monday-crm"]["monthly_billing_price_usd"], 18)
        self.assertEqual(rows_ann_1["monday-crm"]["year1Total"], 3 * 12 * 12)  # $432
        self.assertEqual(rows_mo_1["monday-crm"]["year1Total"], 3 * 18 * 12)   # $648
        self.assertEqual(rows_ann["monday-crm"]["year1Total"], 5 * 12 * 12)    # $720
        self.assertEqual(rows_mo["monday-crm"]["year1Total"], 5 * 18 * 12)     # $1,080

        # 1Password Business: $8.99/user/mo annual vs $10.99/user/mo monthly
        self.assertEqual(self.tools_by_id["1password-business"]["advertised_monthly_price_usd"], 8.99)
        self.assertEqual(self.tools_by_id["1password-business"]["monthly_billing_price_usd"], 10.99)
        self.assertEqual(rows_ann_1["1password-business"]["year1Total"], round(1 * 8.99 * 12))  # $108
        self.assertEqual(rows_mo_1["1password-business"]["year1Total"], round(1 * 10.99 * 12))  # $132
        self.assertEqual(rows_ann["1password-business"]["year1Total"], round(5 * 8.99 * 12))    # $539
        self.assertEqual(rows_mo["1password-business"]["year1Total"], round(5 * 10.99 * 12))    # $659

    def test_zero_vs_high_ai_volume_and_included_allowances(self):
        """0 AI vs 1,000 AI tickets/month across Intercom, Help Scout, Zendesk Team & Pro, and Freshdesk."""
        rows_0 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=5, ai_vol=0, mode="annual")}
        rows_1k_ann = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=5, ai_vol=1000, mode="annual")}
        rows_1k_mo = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=5, ai_vol=1000, mode="monthly")}

        self.assertEqual(rows_0["intercom-fin-ai"]["year1Total"], 1140)
        self.assertEqual(rows_1k_ann["intercom-fin-ai"]["year1Total"], 1140 + 11880)

        self.assertEqual(rows_0["help-scout-plus"]["year1Total"], 2700)
        self.assertEqual(rows_1k_ann["help-scout-plus"]["year1Total"], 2700 + 9000)

        self.assertEqual(rows_0["zendesk-suite-team"]["year1Total"], 3300)
        self.assertEqual(rows_1k_ann["zendesk-suite-team"]["year1Total"], 3300 + 17550)
        self.assertEqual(rows_1k_mo["zendesk-suite-team"]["year1Total"], 4140 + 23400)

        self.assertEqual(rows_0["zendesk-suite-professional"]["year1Total"], 6900)
        self.assertEqual(rows_1k_ann["zendesk-suite-professional"]["year1Total"], 6900 + 17100)
        self.assertEqual(rows_1k_mo["zendesk-suite-professional"]["year1Total"], 8940 + 22800)

        self.assertEqual(rows_0["freshdesk-support"]["year1Total"], 1140)
        self.assertEqual(rows_1k_ann["freshdesk-support"]["year1Total"], 1140 + 115 * 49)

    def test_payment_processors_excluded_from_default_all_ranking(self):
        """Payment processors must not appear as $0/yr 'cheapest' tools in the default ALL seat-based view."""
        default_rows = run_homepage_js_calc(seats=5, ai_vol=500, mode="annual", cat="ALL")
        self.assertEqual(len(default_rows), 15)
        for r in default_rows:
            self.assertNotEqual(r["tool"]["category"], "Payment Processors & MoR")
            self.assertGreater(r["year1Total"], 0)

        payment_rows = run_homepage_js_calc(seats=5, ai_vol=500, mode="annual", cat="Payment Processors & MoR")
        self.assertEqual(len(payment_rows), 5)

    def test_hipaa_and_soc2_flat_vs_per_seat_rules(self):
        """Jotform Gold ($99/mo) is a flat fee. Vanta and Drata use AWS Marketplace annual lists. 1Password ($8.99/mo) scales per seat."""
        rows_1 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=1, ai_vol=0, mode="annual")}
        rows_10 = {r["tool"]["id"]: r for r in run_homepage_js_calc(seats=10, ai_vol=0, mode="annual")}

        self.assertEqual(rows_1["jotform-hipaa"]["year1Total"], 99 * 12)
        self.assertEqual(rows_10["jotform-hipaa"]["year1Total"], 99 * 12)
        self.assertEqual(rows_1["vanta-soc2"]["year1Total"], 14000)
        self.assertEqual(rows_10["vanta-soc2"]["year1Total"], 14000)
        self.assertEqual(rows_1["drata-soc2"]["year1Total"], 15000)
        self.assertEqual(rows_10["drata-soc2"]["year1Total"], 15000)
        self.assertEqual(rows_1["1password-business"]["year1Total"], round(1 * 8.99 * 12))
        self.assertEqual(rows_10["1password-business"]["year1Total"], round(10 * 8.99 * 12))

    def test_stacked_bar_cost_composition_identity(self):
        """Stacked bar segments (annualSeatsCost + onboarding + aiAnnual) must sum identically to year1Total."""
        for seats in (1, 5, 12):
            for ai_vol in (0, 500, 2000):
                for mode in ("annual", "monthly"):
                    rows = run_homepage_js_calc(seats=seats, ai_vol=ai_vol, mode=mode, cat="ALL")
                    for r in rows:
                        comp_sum = r["annualSeatsCost"] + r["onboarding"] + r["aiAnnual"]
                        self.assertEqual(
                            comp_sum,
                            r["year1Total"],
                            f"Component sum mismatch for {r['tool']['id']} at seats={seats}, ai={ai_vol}, mode={mode}",
                        )
                        self.assertGreaterEqual(r["annualSeatsCost"], 0)
                        self.assertGreaterEqual(r["onboarding"], 0)
                        self.assertGreaterEqual(r["aiAnnual"], 0)

    def test_verification_status_and_inline_sources(self):
        """Every tool must have a valid verification_status ('Verified' or 'Estimated (Benchmark)') and valid https source_urls."""
        valid_statuses = {"Verified", "Estimated (Benchmark)"}
        for t in self.tools_list:
            self.assertIn(t.get("verification_status"), valid_statuses, f"Invalid status on {t['id']}")
            urls = t.get("source_urls") or []
            self.assertGreater(len(urls), 0, f"Missing source_urls on {t['id']}")
            for u in urls:
                self.assertTrue(u.startswith("https://"), f"Non-https source URL {u} on {t['id']}")

        self.assertEqual(self.tools_by_id["vanta-soc2"]["verification_status"], "Estimated (Benchmark)")
        self.assertEqual(self.tools_by_id["drata-soc2"]["verification_status"], "Estimated (Benchmark)")

        with open(os.path.join(PUBLIC_DIR, "index.html")) as f:
            index_html = f.read()
        self.assertIn('id="wb-vbar-mount"', index_html)
        self.assertIn('id="wb-result-mount"', index_html)
        self.assertIn('id="methodology"', index_html)
        self.assertIn("mobile-cards", index_html)
        self.assertIn('data-label="Platform"', index_html)
        self.assertNotIn("$7.99", index_html)

    def test_outbound_vendor_links_match_vendors(self):
        """Every tool in tools.json and every CTA link across all 7 HTML pages must point to the right vendor."""
        expected_domains = {
            "hubspot-sales-pro": "hubspot.com",
            "hubspot-marketing-pro": "hubspot.com",
            "hubspot-service-hub": "hubspot.com",
            "close-crm": "close.com",
            "pipedrive-crm": "pipedrive.com",
            "monday-crm": "monday.com",
            "intercom-fin-ai": "intercom.com",
            "freshdesk-support": "freshworks.com",
            "zendesk-suite-team": "zendesk.com",
            "zendesk-suite-professional": "zendesk.com",
            "help-scout-plus": "helpscout.com",
            "stripe-payments": "stripe.com",
            "paddle-mor": "paddle.com",
            "whop-payments": "whop.com",
            "lemon-squeezy": "lemonsqueezy.com",
            "chargeflow": "chargeflow.io",
            "jotform-hipaa": "jotform.com",
            "1password-business": "1password.com",
            "vanta-soc2": "vanta.com",
            "drata-soc2": "drata.com",
        }
        for tool_id, expected_domain in expected_domains.items():
            tool = self.tools_by_id[tool_id]
            slug = tool["affiliate_slug"]
            self.assertIn(slug, self.affiliates, f"Missing affiliate slug {slug} for {tool_id}")
            dest_url = self.affiliates[slug]["destination_url"]
            host = urlparse(dest_url).netloc.lower()
            self.assertTrue(
                host == expected_domain or host.endswith("." + expected_domain),
                f"Tool {tool_id} links to {dest_url} (expected {expected_domain})",
            )

        comp_page = os.path.join(PUBLIC_DIR, "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html")
        with open(comp_page) as f:
            comp_html = f.read()
        self.assertIn("https://trycomp.ai/", comp_html)
        self.assertIn("https://1password.com/pricing/business", comp_html)
        self.assertIn("$8.99/user/mo", comp_html)
        self.assertNotIn("$7.99", comp_html)

        hs_page = os.path.join(PUBLIC_DIR, "pricing/hubspot-true-cost-and-onboarding-fees/index.html")
        with open(hs_page) as f:
            hs_html = f.read()
        self.assertIn("seats * 35 * 12", hs_html)
        self.assertIn("Close CRM Essentials", hs_html)
        self.assertNotIn("Close CRM Startup", hs_html)
        self.assertNotIn("$47/seat", hs_html)
        self.assertIn('id="chart-dynamic-headline"', hs_html)
        self.assertIn('id="chart-dynamic-subtitle"', hs_html)
        self.assertNotIn('class="invoice-box"', hs_html)
        self.assertNotIn('id="hs-tbody"', hs_html)
        self.assertIn('href="/go/close"', hs_html)
        self.assertNotIn("refer.close.com", hs_html)

        for ic_rel in ("intercom-fin-cost-calculator/index.html", "pricing/intercom-fin-ai-resolution-cost-calculator/index.html"):
            ic_page = os.path.join(PUBLIC_DIR, ic_rel)
            with open(ic_page) as f:
                ic_html = f.read()
            self.assertIn("function calcToolYear1(t, seats, aiVol, mode)", ic_html)
            self.assertIn("const packs = Math.ceil(billableSessions / 100);", ic_html)
            self.assertIn("aiAnnual = packs * 49;", ic_html)

    def test_handoff2_conversion_ux_and_honest_ctas(self):
        """Verify Handoff 2 conversion & UX requirements across all 7 generated HTML pages."""
        pages = [
            "index.html",
            "intercom-fin-cost-calculator/index.html",
            "intercom-vs-freshdesk-cost-comparison/index.html",
            "intercom-vs-zendesk-cost-comparison/index.html",
            "pricing/hubspot-true-cost-and-onboarding-fees/index.html",
            "pricing/intercom-fin-ai-resolution-cost-calculator/index.html",
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
            "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
            "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
            "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
            "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html",
            "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html",
            "exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html",
            "chargeback-fee-and-recovery-calculator/index.html",
            "compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html",
            "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
            "faq/intercom-fin-ai-cost-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "guides/jotform-wix-app-setup-and-pricing-guide/index.html",
            "pricing/jotform-pricing-tier-calculator/index.html",
        ]
        summary_ids = {
            "index.html": "wb-result-mount",
            "intercom-fin-cost-calculator/index.html": "wb-result-mount",
            "intercom-vs-freshdesk-cost-comparison/index.html": "wb-result-mount",
            "intercom-vs-zendesk-cost-comparison/index.html": "wb-result-mount",
            "pricing/hubspot-true-cost-and-onboarding-fees/index.html": "hs-summary",
            "pricing/intercom-fin-ai-resolution-cost-calculator/index.html": "ic-summary",
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html": "hold-summary",
            "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html": "sm-summary",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html": "soc2-summary",
            "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html": "zd-summary",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html": "tr-summary",
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html": "tf-summary",
            "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html": "ch-summary",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html": "sb-summary",
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html": "ds-summary",
            "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html": "gong-summary",
            "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html": "pp-summary",
            "exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html": "zi-summary",
            "chargeback-fee-and-recovery-calculator/index.html": "cb-summary",
            "compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html": "gm-summary",
            "faq/does-hubspot-charge-onboarding-fees-2026/index.html": "faq-hs-summary",
            "faq/intercom-fin-ai-cost-calculator/index.html": "faq-ic-summary",
            "faq/stripe-vs-paddle-true-cost/index.html": "faq-sp-summary",
            "guides/jotform-wix-app-setup-and-pricing-guide/index.html": "jw-summary",
            "pricing/jotform-pricing-tier-calculator/index.html": "jf-tier-summary",
        }
        forbidden_phrases = [
            "Partner link",
            "sponsored",
            "Check pricing",
            "Try Close free",
            "Try Pipedrive free",
            "Try Freshdesk free",
            "Try Help Scout free",
            "Request Vanta quote",
            "Request Drata quote",
            "Add Whop failover",
            "Install Chargeflow",
        ]
        for rel in pages:
            full_path = os.path.join(PUBLIC_DIR, rel)
            with open(full_path) as f:
                html = f.read()
            # rel="sponsored nofollow noopener" on /go/ affiliate links is the
            # required attribute, not a visible "Sponsored" label.
            html_no_rel = html.replace("sponsored nofollow noopener", "")
            for phrase in forbidden_phrases:
                self.assertNotIn(phrase, html_no_rel, f"Forbidden phrase '{phrase}' found in {rel}")
            self.assertIn(f'id="{summary_ids[rel]}"', html, f"Missing summary strip #{summary_ids[rel]} in {rel}")
            self.assertIn("Based on ", html, f"Missing scenario description ('Based on ...') in {rel}")
            self.assertIn("Based on ", html, f"Missing scenario note in {rel}")
            self.assertIn('data-track="vendor-cta"', html, f"Missing data-track='vendor-cta' in {rel}")
            disclosure_count = 2 if rel in HERO_AFFILIATE_NOTE else 1
            self.assertEqual(html.count("Some links are affiliate links. They never change the math."), disclosure_count, f"Footer disclosure count in {rel}")
            self.assertIn('class="footer-disclosure"', html, f"Missing footer disclosure link in {rel}")
            self.assertNotIn('<span class="direct-link-tag">', html, f"Per-button .direct-link-tag should be removed in {rel}")
            self.assertIn("window.__saasbillEvents", html, f"Missing local __saasbillEvents instrumentation in {rel}")
            # Cloudflare Web Analytics beacon sits immediately before </body>.
            beacon_at = html.rfind("<!-- Cloudflare Web Analytics -->")
            body_at = html.rfind("</body>")
            self.assertGreater(beacon_at, 0, rel)
            self.assertGreater(body_at, beacon_at, rel)
            self.assertEqual(html[beacon_at:body_at].strip(), CF_WEB_ANALYTICS, rel)
            self.assertNotIn("googletagmanager.com", html)
            self.assertNotIn("posthog.com", html)

        # Verify homepage pre-filled category tabs and vendor-specific CTA dictionary
        with open(os.path.join(PUBLIC_DIR, "index.html")) as f:
            index_html = f.read()
        self.assertIn('class="cat-tabs"', index_html)
        self.assertIn('data-track="category-select"', index_html)
        self.assertIn('<option value="Helpdesk & AI Support" selected>', index_html)
        for expected_cta in [
            "View HubSpot pricing",
            "View Close pricing",
            "View Pipedrive pricing",
            "View monday CRM pricing",
            "View Intercom pricing",
            "View Freshdesk pricing",
            "View Zendesk pricing",
            "View Help Scout pricing",
            "View Vanta pricing",
            "View Drata pricing",
            "View Jotform HIPAA pricing",
            "View 1Password pricing",
            "View Stripe pricing",
            "View Whop Payments pricing",
            "View Chargeflow pricing",
            "View Paddle pricing",
            "View Lemon Squeezy pricing",
        ]:
            self.assertIn(expected_cta, index_html, f"Missing specific CTA '{expected_cta}' in index.html")

        # Verify Editorial Layout v2 + Chart-to-Table Connection (Alt 1 + Alt 2):
        self.assertNotIn('id="calc-prefill-banner"', index_html)
        self.assertNotIn('<hr class="editorial-rule" />', index_html)
        self.assertNotIn('across common scenarios', index_html)
        self.assertIn('id="wb-vbar-mount"', index_html)
        self.assertIn('id="wb-big-amount"', index_html)
        self.assertIn('Sticker Price: Base plan', index_html)
        self.assertIn('Sticker Price: Added seats', index_html)
        self.assertIn('<strong id="wb-call-title-hidden">Cost above list price</strong>', index_html)
        self.assertIn('class="legend-dot dot-sticker"', index_html)
        self.assertIn('class="legend-dot dot-hidden"', index_html)
        self.assertIn('id="gap-dynamic-subhead"', index_html)
        self.assertIn('id="unified-inspector-tray"', index_html)
        self.assertIn('id="inspector-left-rail"', index_html)
        self.assertIn('click any row to inspect its breakdown above.', index_html)
        # Ensure Sort selector is inside .gap-toolbar above the table, not inside #billing-control-group
        billing_grp = re.search(r'<div class="wb-quiet-options" id="billing-control-group">(.*?)</div>\s*</div>\s*</div>', index_html, re.S)
        self.assertIsNotNone(billing_grp)
        self.assertNotIn('id="sort-mode"', billing_grp.group(1))
        gap_tb = re.search(r'<div class="gap-toolbar">(.*?)</div>\s*</div>', index_html, re.S)
        self.assertIsNotNone(gap_tb)
        self.assertIn('id="sort-mode"', gap_tb.group(1))

        with open(os.path.join(PUBLIC_DIR, "assets/styles.css")) as f:
            css = f.read()
        for token in ["#FAF9F5", "#536B56", "#E8EEE6", "#20231F", ".prefill-banner", ".direct-link-tag"]:
            self.assertIn(token, css, f"Missing Sage Green / UX Finishing Pass token '{token}' in styles.css")


    def test_payment_processor_scenario_transparency_and_math_identity(self):
        """Verify Payment Processors & MoR separate processing fees (b + s + h == total) from temporary reserves (held), unify CTAs, and tone down hero lead."""
        with open(os.path.join(PUBLIC_DIR, "index.html")) as f:
            html = f.read()
        self.assertIn("HubSpot Sales Pro is $6,900 for 5 seats", html)
        self.assertNotIn("often doubling", html)
        self.assertNotIn("Explore Whop Payments", html)

        start = html.find("/* QUOTE_PAY_PROFILE_START */")
        end = html.find("/* QUOTE_PAY_PROFILE_END */")
        self.assertGreater(start, 0, "Could not find quotePayProfile in public/index.html")
        self.assertGreater(end, start)
        runner = "global.window = global;\n" + html[start:end] + """
        const ids = ['stripe-payments','paddle-mor','whop-payments','lemon-squeezy','chargeflow'];
        const PAY_PROFILES = {};
        ids.forEach(id => { PAY_PROFILES[id] = window.quotePayProfile(id, 50000, 1000); });
        console.log(JSON.stringify(PAY_PROFILES));
        """
        res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
        profiles = json.loads(res.stdout)
        expected_totals_and_holds = {
            "stripe-payments": (2683, 12500),
            "paddle-mor": (3390, 12500),
            "whop-payments": (2483, 0),
            "lemon-squeezy": (3833, 12500),
            "chargeflow": (0, 0),
        }
        self.assertEqual(set(profiles.keys()), set(expected_totals_and_holds.keys()))
        for pid, (exp_total, exp_held) in expected_totals_and_holds.items():
            p = profiles[pid]
            self.assertEqual(
                p["b"] + p["s"] + p["h"],
                p["total"],
                f"Payment profile {pid} fee segments ({p['b']} + {p['s']} + {p['h']}) != total ({p['total']})",
            )
            self.assertEqual(p["total"], exp_total, f"Unexpected fee total for {pid}")
            self.assertEqual(p["held"], exp_held, f"Unexpected temporary reserve hold for {pid}")
            self.assertIn("Estimated monthly processing fees:", p["quote"])
            self.assertIn("Potential funds temporarily held:", p["quote"])
            self.assertIn("Assumptions ($50k/mo GMV", p["sub"])
        stripe = profiles["stripe-payments"]
        self.assertEqual(stripe["gapLine"], "+$933/mo (+$11,196/yr, +53% above the $1,750/mo list price)")
        self.assertEqual(stripe["h"], 933)
        self.assertEqual(profiles["whop-payments"]["without"], 2483)
        self.assertEqual(profiles["whop-payments"]["h"], 833)
        self.assertEqual(profiles["paddle-mor"]["h"], 390)
        self.assertEqual(profiles["lemon-squeezy"]["h"], 833)
        self.assertEqual(profiles["chargeflow"]["netYr"], 1901)
        self.assertEqual(profiles["chargeflow"]["netMo"], 158)
        self.assertIn("Monthly GMV ($k)", html)
        self.assertIn("Monthly transactions", html)
        self.assertIn("Year-1 cost", html)
        self.assertNotIn("Estimated Monthly Fees", html)
        self.assertNotIn("25% of $2k recovered", html)


    def test_gumroad_whop_lemon_squeezy_take_rate_calculator(self):
        """JS calcPlatforms() on the take-rate page must match hand-checked fee math and the Python builder (verified 2026-10-26)."""
        import sys
        sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
        import build_gumroad_whop_lemonsqueezy_page as tr
        rel = "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html"
        with open(os.path.join(PUBLIC_DIR, rel)) as f:
            html = f.read()
        m = re.search(r"(const TR_FEES = .*?\n\}\n)const trFmt", html, re.S)
        self.assertIsNotNone(m, "Could not extract calcPlatforms() from take-rate page")
        scenarios = [
            tr.DEFAULTS,
            dict(tr.DEFAULTS, whop_tax="none"),
            dict(tr.DEFAULTS, price=100, sales=300, intl=60, paypal=20, sub=True, discover=25, dispute=1.0, payout="intl", whop_fx=False, whop_risk=False),
            dict(tr.DEFAULTS, price=10, sales=50, intl=0, paypal=0, dispute=0),
        ]
        for sc in scenarios:
            runner = m.group(1) + f"console.log(JSON.stringify(calcPlatforms({json.dumps(sc)})));"
            res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
            js = json.loads(res.stdout)
            py = tr.calc(**sc)
            for plat in ("gumroad", "ls", "whop"):
                self.assertAlmostEqual(js[plat]["total"], py[plat]["total"], places=2, msg=f"{plat} JS/Python mismatch for {sc}")
                self.assertAlmostEqual(js[plat]["net"] + js[plat]["total"], js["gmv"], places=2)

        # Hand-checked default example: $29 x 200 sales, 30% intl, 10% PayPal, 0.5% disputes, US bank, Whop 2% managed tax
        e = tr.calc(**tr.DEFAULTS)
        self.assertEqual(e["gmv"], 5800)
        self.assertAlmostEqual(e["gumroad"]["total"], 580 + 100 + 168.2 + 60, places=2)          # 10% + 50c + 2.9% + 30c
        self.assertAlmostEqual(e["ls"]["total"], 290 + 100 + 26.1 + 8.7 + 15, places=2)          # 5% + 50c + 1.5% intl + 1.5% PayPal + $15 dispute
        self.assertAlmostEqual(e["whop"]["total"], 156.6 + 60 + 26.1 + 17.4 + 116 + 20 + 15 + 10, places=2)
        self.assertAlmostEqual(tr.calc(**dict(tr.DEFAULTS, whop_tax="none"))["whop"]["total"], 305.1, places=2)
        # Gumroad high-volume rate: direct sales above $20k/month pay 5% + 50c
        hv = tr.calc(price=100, sales=300, intl=0, paypal=0, dispute=0)
        self.assertAlmostEqual(hv["gumroad"]["platform"], 20000 * 0.10 + 10000 * 0.05 + 150, places=2)
        # Discover 30% flat incl. processing
        dsc = tr.calc(price=10, sales=100, intl=0, paypal=0, dispute=0, discover=100)
        self.assertAlmostEqual(dsc["gumroad"]["total"], 300, places=2)

        # Page requirements: short title, answer-first copy, no robot labels/brand leaks, FAQPage, referral link, header date
        t = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertLessEqual(len(t), 60)
        self.assertTrue(t.endswith("– saasbill.io"))
        self.assertIn(f'<meta property="og:title" content="{t}"', html)
        self.assertIn(f'<meta name="twitter:title" content="{t}"', html)
        self.assertIn("The short version:", html)
        for bad in ["Answer First:", "Direct Answer", "TL;DR", "SaaSTruth", "Erik", "Bengtsson"]:
            self.assertNotIn(bad, html)
        self.assertIn('"FAQPage"', html)
        self.assertIn("/go/whop", html)
        self.assertNotIn("whop.com/sell?a=", html)
        result = html.split('id="shell-result"', 1)[1].split("</section>", 1)[0]
        self.assertIn('href="#comparison"', result)
        self.assertIn("See pricing", result)
        self.assertIn('href="/go/whop"', result)
        self.assertIn("See Whop pricing", result)
        self.assertIn('rel="sponsored nofollow noopener"', result)
        self.assertIn("ctaHref: low.url", html)
        self.assertIn("Start selling on Whop", html)
        self.assertIn("0.5% disputes, Whop currency conversion and Radar on, US bank payout", html)
        self.assertIn("$5,379 a month on Whop", html)
        self.assertIn("$5,845", html)
        self.assertIn("Whop currency conversion on", html)
        self.assertIn("Verified source", html)
        self.assertIn('itemprop="dateModified"', html)
        self.assertIn("byline-bar", html)
        self.assertIn("https://gumroad.com/pricing", html)
        self.assertIn("https://www.lemonsqueezy.com/pricing", html)

        with open(os.path.join(PUBLIC_DIR, "index.html")) as f:
            self.assertIn("./compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/", f.read())
        for meta in ("sitemap.xml", "llms.txt", "llms-full.txt"):
            with open(os.path.join(PUBLIC_DIR, meta)) as f:
                self.assertIn("/compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/", f.read(), meta)



    def test_mobile_usability_and_responsive_cards(self):
        """Mandatory mobile usability audit across all generated HTML pages and styles.css."""
        pages = [
            "index.html",
            "intercom-fin-cost-calculator/index.html",
            "intercom-vs-freshdesk-cost-comparison/index.html",
            "intercom-vs-zendesk-cost-comparison/index.html",
            "pricing/hubspot-true-cost-and-onboarding-fees/index.html",
            "pricing/intercom-fin-ai-resolution-cost-calculator/index.html",
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
            "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
            "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
            "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
            "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html",
            "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html",
            "exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html",
            "chargeback-fee-and-recovery-calculator/index.html",
            "compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html",
            "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
            "faq/intercom-fin-ai-cost-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "guides/jotform-wix-app-setup-and-pricing-guide/index.html",
            "pricing/jotform-pricing-tier-calculator/index.html",
        ]
        for rel in pages:
            full_path = os.path.join(PUBLIC_DIR, rel)
            with open(full_path, encoding="utf-8") as f:
                html = f.read()
            # 1. Viewport meta tag present
            self.assertIn(
                '<meta name="viewport" content="width=device-width, initial-scale=1.0" />',
                html,
                f"Missing responsive viewport meta tag in {rel}",
            )
            # 2. Every .table-wrap must use .mobile-cards so tables become vertical cards on mobile
            for m in re.finditer(r'<div class="([^"]*table-wrap[^"]*)"', html):
                classes = m.group(1).split()
                self.assertIn(
                    "mobile-cards",
                    classes,
                    f"Found .table-wrap without .mobile-cards in {rel}: {m.group(0)}",
                )
            # 3. Every <td> inside HTML or JS templates must carry data-label="..." for mobile card headers
            for td_match in re.finditer(r"<td(?![^>]*data-label=)[^>]*>", html):
                self.fail(f"Found <td> missing data-label attribute in {rel}: {td_match.group(0)}")

        with open(os.path.join(PUBLIC_DIR, "assets/styles.css"), encoding="utf-8") as f:
            css = f.read()
        # 4. Verify mobile CSS overrides exist at the end of styles.css (after desktop .editorial-gap-table)
        desktop_gap_pos = css.find(".table-wrap.editorial-gap-table td")
        mobile_polish_pos = css.find("Mobile Polish & Responsive Overrides")
        self.assertGreater(desktop_gap_pos, 0, "Missing .table-wrap.editorial-gap-table td in styles.css")
        self.assertGreater(
            mobile_polish_pos,
            desktop_gap_pos,
            "Mobile overrides must appear after desktop .editorial-gap-table rules in styles.css",
        )
        # Ensure .wb-budget-subnote is never truncated with line-clamp or overflow: hidden
        subnote_block = re.search(r"\.wb-budget-subnote\s*\{(.*?)\}", css, re.S)
        self.assertIsNotNone(subnote_block)
        self.assertNotIn("-webkit-line-clamp", subnote_block.group(1))
        self.assertNotIn("overflow: hidden", subnote_block.group(1))
        for required_mobile_rule in [
            "grid-template-columns: 118px minmax(0, 1fr);",
            ".table-wrap.editorial-gap-table.mobile-cards td",
            "width: 24px;",
            "font-size: 16px;",
        ]:
            self.assertIn(required_mobile_rule, css, f"Missing mobile CSS rule '{required_mobile_rule}' in styles.css")



    def test_seo_geo_and_answer_first_pages(self):
        """Verify SEO titles/descriptions, internal linking, sitemap.xml, GEO robots.txt, and Answer-First FAQ pages."""
        with open(os.path.join(PUBLIC_DIR, "robots.txt"), encoding="utf-8") as f:
            robots = f.read()
        for allowed_bot in ("OAI-SearchBot", "PerplexityBot", "Googlebot", "Bingbot"):
            self.assertIn(f"User-agent: {allowed_bot}\nAllow: /", robots)
        for blocked_bot in ("GPTBot", "CCBot", "Google-Extended"):
            self.assertIn(f"User-agent: {blocked_bot}\nDisallow: /", robots)

        with open(os.path.join(PUBLIC_DIR, "sitemap.xml"), encoding="utf-8") as f:
            sitemap = f.read()
        self.assertEqual(sitemap.count("<url><loc>"), 52)
        self.assertIn("https://saasbill.io/exit/lemon-squeezy-shutdown-migration-year-1-cost/", sitemap)
        self.assertIn("https://saasbill.io/pricing/stripe-uk-vs-square-card-fees-year-1-calculator/", sitemap)
        self.assertIn("https://saasbill.io/pricing/apollo-vs-zoominfo-vs-sales-navigator-year-1-cost/", sitemap)
        self.assertIn("https://saasbill.io/pricing/jotform-multi-user-vs-enterprise-year-1-cost/", sitemap)
        self.assertIn("https://saasbill.io/pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/", sitemap)
        self.assertIn("https://saasbill.io/compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/", sitemap)
        self.assertIn("https://saasbill.io/compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/", sitemap)
        self.assertIn("https://saasbill.io/compliance/okta-vs-workos-vs-1password-sso-tax-calculator/", sitemap)
        self.assertIn("https://saasbill.io/compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/", sitemap)
        self.assertIn("https://saasbill.io/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/", sitemap)
        self.assertIn("https://saasbill.io/compare/close-vs-pipedrive-year-1-cost-calculator/", sitemap)
        self.assertIn("https://saasbill.io/pricing/pipedrive-true-year-1-cost-calculator/", sitemap)
        self.assertIn("https://saasbill.io/compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/", sitemap)
        self.assertNotIn("/go/", sitemap)
        self.assertIn("https://saasbill.io/exit/shopify-payments-chargeback-threshold-and-reserve-appeal/", sitemap)
        self.assertIn("https://saasbill.io/pricing/stripe-radar-and-dispute-fee-calculator-2026/", sitemap)
        self.assertIn("https://saasbill.io/exit/intercom-to-freshdesk-ticket-and-help-center-migration/", sitemap)
        self.assertIn("https://saasbill.io/exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/", sitemap)
        self.assertIn("https://saasbill.io/chargeback-fee-and-recovery-calculator/", sitemap)
        self.assertNotIn("https://saasbill.io/pricing/stripe-shopify-chargeback-fee-and-chargeflow-roi-calculator/", sitemap)
        for loc in (
            "https://saasbill.io/zendesk-ai-cost-calculator/",
            "https://saasbill.io/zendesk-vs-freshdesk-cost-comparison/",
            "https://saasbill.io/hubspot-onboarding-fee-calculator/",
        ):
            self.assertIn(loc, sitemap)

        faq_pages = [
            "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
            "faq/intercom-fin-ai-cost-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
        ]
        for rel in faq_pages:
            with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
                html = f.read()
            t = re.search(r"<title>(.*?)</title>", html).group(1)
            self.assertLessEqual(len(t), 60, f"Title too long in {rel}: {t}")
            lead = re.search(r'<p class="lead">(.*?)</p>', html, re.S).group(1)
            self.assertIn("2026", lead)
            self.assertIn("$", lead)
            self.assertIn("source:", lead.lower())
            self.assertIn("related-calculators-heading", html)


    def test_initial_context_preselection_and_subpage_memory(self):
        """Verify index.html contains applyInitialContext supporting ?cat=, ?tool=, #hash, document.referrer, and sessionStorage."""
        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            index_html = f.read()
        for token in [
            "function applyInitialContext",
            "function resolveContextFromToken",
            "params.get('cat')",
            "params.get('tool')",
            "document.referrer",
            "sessionStorage.getItem('saasbill_last_cat')",
            "sessionStorage.setItem('saasbill_last_cat'",
            "window.addEventListener('hashchange'",
        ]:
            self.assertIn(token, index_html, f"Missing context preselection token '{token}' in index.html")

        # Execute resolveContextFromToken in Node.js across query/hash/referrer test cases
        m = re.search(r"const TOOLS = (.*?);\nconst AFFILIATES", index_html, re.S)
        fn_m = re.search(r"(function resolveContextFromToken\(raw\) \{.*?\n\})\n\nfunction applyInitialContext", index_html, re.S)
        self.assertIsNotNone(m)
        self.assertIsNotNone(fn_m)
        runner = f"""
        const TOOLS = {m.group(1)};
        {fn_m.group(1)}
        const cases = {{
          payments: resolveContextFromToken('payments'),
          stripe: resolveContextFromToken('stripe'),
          whop: resolveContextFromToken('whop-payments'),
          crm: resolveContextFromToken('crm'),
          close: resolveContextFromToken('close'),
          compliance: resolveContextFromToken('compliance'),
          jotform: resolveContextFromToken('jotform'),
          helpdesk: resolveContextFromToken('helpdesk'),
          intercom: resolveContextFromToken('intercom'),
          all: resolveContextFromToken('all'),
          ref_stripe: resolveContextFromToken('https://saasbill.io/exit/stripe-shopify-paddle-frozen-funds-alternatives/'),
          ref_hubspot: resolveContextFromToken('https://saasbill.io/pricing/hubspot-true-cost-and-onboarding-fees/'),
          ref_hipaa: resolveContextFromToken('https://saasbill.io/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/')
        }};
        console.log(JSON.stringify(cases));
        """
        res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout)
        self.assertEqual(out["payments"], {"cat": "Payment Processors & MoR", "tool": "stripe-payments"})
        self.assertEqual(out["stripe"], {"cat": "Payment Processors & MoR", "tool": "stripe-payments"})
        self.assertEqual(out["whop"], {"cat": "Payment Processors & MoR", "tool": "whop-payments"})
        self.assertEqual(out["crm"], {"cat": "CRM & Sales", "tool": "hubspot-sales-pro"})
        self.assertEqual(out["close"], {"cat": "CRM & Sales", "tool": "close-crm"})
        self.assertEqual(out["compliance"], {"cat": "Compliance, HIPAA & SOC 2", "tool": "jotform-hipaa"})
        self.assertEqual(out["jotform"], {"cat": "Compliance, HIPAA & SOC 2", "tool": "jotform-hipaa"})
        self.assertEqual(out["helpdesk"], {"cat": "Helpdesk & AI Support", "tool": "zendesk-suite-team"})
        self.assertEqual(out["intercom"], {"cat": "Helpdesk & AI Support", "tool": "intercom-fin-ai"})
        self.assertEqual(out["all"], {"cat": "ALL", "tool": ""})
        self.assertEqual(out["ref_stripe"]["cat"], "Payment Processors & MoR")
        self.assertEqual(out["ref_hubspot"]["cat"], "CRM & Sales")
        self.assertEqual(out["ref_hipaa"]["cat"], "Compliance, HIPAA & SOC 2")



    def test_priority1_progressive_disclosure_calculation_breakdown(self):
        """Priority 1: Expandable 'See calculation' / 'Show calculation' with exact dollar step sum."""
        for seats in (1, 3, 5, 12):
            for ai_vol in (0, 500, 1500):
                for mode in ("annual", "monthly"):
                    rows = run_homepage_js_calc(seats=seats, ai_vol=ai_vol, mode=mode, cat="ALL")
                    for r in rows:
                        steps = r.get("calcSteps")
                        self.assertIsInstance(steps, list, f"Missing calcSteps on {r['tool']['id']}")
                        self.assertGreaterEqual(len(steps), 3)
                        step_sum = sum(s["amount"] for s in steps)
                        self.assertEqual(
                            step_sum,
                            r["year1Total"],
                            f"calcSteps sum ({step_sum}) != year1Total ({r['year1Total']}) for {r['tool']['id']} at seats={seats}, ai={ai_vol}, mode={mode}",
                        )
                        if r["tool"]["id"] == "freshdesk-support":
                            year2_packs = (ai_vol * 12 + 99) // 100
                            self.assertEqual(r["year2Total"], r["annualSeatsCost"] + year2_packs * 49)
                        else:
                            self.assertEqual(r["year2Total"], r["annualSeatsCost"] + r["aiAnnual"])

        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            index_html = f.read()
        self.assertIn('id="wb-calc-details"', index_html)
        self.assertIn("Show calculation", index_html)
        self.assertIn("math-drawer", index_html)
        self.assertIn("function renderCalcBreakdownHtml", index_html)

        with open(os.path.join(PUBLIC_DIR, "pricing/hubspot-true-cost-and-onboarding-fees/index.html"), encoding="utf-8") as f:
            hs_html = f.read()
        self.assertIn('id="hs-calc-details"', hs_html)
        self.assertIn("Show calculation", hs_html)

    def test_priority2_cloudflare_beacon_and_local_events(self):
        """Priority 2: the Cloudflare beacon is on the homepage, and the local dispatcher records calculator events."""
        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            index_html = f.read()
        self.assertIn(CF_WEB_ANALYTICS, index_html)
        self.assertLess(index_html.rfind(CF_WEB_ANALYTICS), index_html.rfind("</body>"))
        self.assertIn("window.trackSaaSBillEvent = function(eventName, props)", index_html)
        for ev_name in ("calculator_interaction", "category_select", "result_rendered", "vendor_cta_click"):
            self.assertIn(f"'{ev_name}'", index_html)

        start = index_html.index("window.__saasbillEvents = window.__saasbillEvents || [];")
        end_marker = "window.trackEvent = window.trackSaaSBillEvent;"
        end = index_html.index(end_marker, start) + len(end_marker)
        snippet = index_html[start:end]
        runner = (
            "const vm = require('vm'); const sandbox = { Date: Date }; sandbox.window = sandbox;"
            "vm.createContext(sandbox); vm.runInContext(%s, sandbox);"
            "sandbox.trackEvent('category_select', { category: 'CRM & Sales' });"
            "sandbox.trackEvent('calculator_interaction', { control: 'seats', value: '10' });"
            "sandbox.trackEvent('result_rendered', { category: 'CRM & Sales', seats: 10 });"
            "sandbox.trackEvent('vendor_cta_click', { vendor: 'close-crm', location: 'workbench', href: 'https://refer.close.com/3k5hp07b8soi-fetl0j' });"
            "console.log(JSON.stringify(sandbox.__saasbillEvents));"
        ) % json.dumps(snippet)
        res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout)
        self.assertEqual([row["event"] for row in out], [
            "category_select",
            "calculator_interaction",
            "result_rendered",
            "vendor_cta_click",
        ])
        self.assertEqual(out[1]["control"], "seats")
        self.assertEqual(out[1]["value"], "10")
        self.assertEqual(out[3]["vendor"], "close-crm")

    def test_priority3_result_hierarchy_and_full_table_disclosure(self):
        """Priority 3: Progressive disclosure order Inputs -> Answer/Best Option -> Calculation -> CTA -> Verdict -> 'Compare all tools' (Sort + Graph + Full Table)."""
        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            index_html = f.read()
        pos_inputs = index_html.find('class="wb-col-controls"')
        pos_answer = index_html.find('id="wb-result-mount"')
        pos_best_opt = index_html.find('id="wb-best-option"')
        pos_calc = index_html.find('id="wb-calc-details"')
        pos_cta = index_html.find('id="wb-primary-cta"')
        pos_verdict = index_html.find('id="verdict-card"')
        pos_table_disclosure = index_html.find('id="full-table-details"')
        pos_sort = index_html.find('id="sort-mode"')
        pos_viz = index_html.find('id="calc-viz-panel"')
        pos_tbody = index_html.find('id="calc-tbody"')

        self.assertGreater(pos_inputs, 0)
        self.assertGreater(pos_answer, pos_inputs)
        self.assertGreater(pos_calc, pos_answer)
        self.assertGreater(pos_best_opt, pos_calc)
        self.assertGreater(pos_cta, pos_best_opt)
        self.assertGreater(pos_verdict, pos_cta)
        self.assertGreater(pos_table_disclosure, pos_verdict)
        self.assertGreater(pos_sort, pos_table_disclosure)
        self.assertGreater(pos_viz, pos_sort)
        self.assertGreater(pos_tbody, pos_viz)
        self.assertIn("Compare all tools in this category", index_html)
        self.assertIn("Compare all tools &darr;", index_html)
        self.assertNotIn("28% to 310%", index_html)

    def test_priority4_contextual_cta_labels(self):
        """Priority 4: Contextual CTAs show 'Save $X/yr with [Vendor] →' when savings exist, fallback to 'View [Vendor] pricing →'."""
        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            index_html = f.read()
        m = re.search(r"<script>\s*(const TOOLS = .*?)\['cat-filter'", index_html, re.S)
        self.assertIsNotNone(m)
        runner = f"""
        {m.group(1)}
        const fd = TOOLS.find(t => t.id === 'freshdesk-support');
        const zd = TOOLS.find(t => t.id === 'zendesk-suite-team');
        const cl = TOOLS.find(t => t.id === 'close-crm');
        const hs = TOOLS.find(t => t.id === 'hubspot-sales-pro');
        const cf = TOOLS.find(t => t.id === 'chargeflow');
        console.log(JSON.stringify({{
          fd_save: getContextualCtaLabel(fd, 3835, 11850, false),
          zd_trap: getContextualCtaLabel(zd, 11850, 15000, true),
          cl_save: getContextualCtaLabel(cl, 2100, 6900, false),
          hs_trap: getContextualCtaLabel(hs, 6900, 13680, true),
          cf_cta: getContextualCtaLabel(cf, 500, 3450, false)
        }}));
        """
        res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout)
        self.assertEqual(out["fd_save"], "Save $8,015/yr with Freshdesk →")
        self.assertEqual(out["zd_trap"], "View Zendesk pricing →")
        self.assertEqual(out["cl_save"], "Save $4,800/yr with Close →")
        self.assertEqual(out["hs_trap"], "View HubSpot pricing →")
        self.assertEqual(out["cf_cta"], "Review Chargeflow dispute recovery →")

    def test_priority5_clear_affiliate_disclosure_and_no_em_dashes(self):
        """Priority 5: One footer affiliate line on every listed page, no contradictory claims, no em-dashes."""
        expected_disclosure = "Some links are affiliate links. They never change the math."
        pages = [
            "index.html",
            "intercom-fin-cost-calculator/index.html",
            "intercom-vs-freshdesk-cost-comparison/index.html",
            "intercom-vs-zendesk-cost-comparison/index.html",
            "pricing/hubspot-true-cost-and-onboarding-fees/index.html",
            "pricing/intercom-fin-ai-resolution-cost-calculator/index.html",
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
            "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
            "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
            "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
            "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html",
            "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html",
            "exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html",
            "chargeback-fee-and-recovery-calculator/index.html",
            "compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html",
            "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
            "faq/intercom-fin-ai-cost-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "guides/jotform-wix-app-setup-and-pricing-guide/index.html",
            "pricing/jotform-pricing-tier-calculator/index.html",
        ]
        for rel in pages:
            with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
                html = f.read()
            disclosure_count = 2 if rel in HERO_AFFILIATE_NOTE else 1
            self.assertEqual(html.count(expected_disclosure), disclosure_count, f"Footer disclosure count in {rel}")
            self.assertIn('class="footer-disclosure"', html, f"Missing footer disclosure link in {rel}")
            self.assertNotIn("calc-affiliate-disclosure", html, f"Body affiliate line still present in {rel}")
            self.assertNotIn("may earn a commission", html, f"Commission sentence still present in {rel}")
            self.assertNotIn("100% independent", html.lower(), f"Contradictory claim in {rel}")
            self.assertNotIn("no sponsors", html.lower(), f"Contradictory claim in {rel}")
            self.assertNotIn("—", html, f"Em-dash character found in {rel}")
            self.assertNotIn("&mdash;", html, f"HTML entity &mdash; found in {rel}")

    def test_every_affiliate_page_has_one_footer_disclosure(self):
        """Sitemap pages keep one footer line. Affiliate pages are included. The long disclosure stays only in methodology."""
        footer = "Some links are affiliate links. They never change the math."
        full = "Independent calculations. Some vendor links are affiliate links. This never changes our rankings or calculations."
        markers = (
            'rel="sponsored',
            "/go/",
            "refer.close.com",
            "get.apollo.io",
            "partner=",
            "aff.trypipedrive.com",
        )
        with open(os.path.join(PUBLIC_DIR, "sitemap.xml"), encoding="utf-8") as f:
            locs = re.findall(r"<loc>https://saasbill\.io([^<]*)</loc>", f.read())
        self.assertGreaterEqual(len(locs), 33)
        affiliate_pages = []
        for loc in locs:
            rel = "index.html" if loc in ("", "/") else loc.strip("/") + "/index.html"
            with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
                html = f.read()
            self.assertNotIn("may earn a commission", html, rel)
            self.assertNotIn("calc-affiliate-disclosure", html, rel)
            self.assertNotIn("Paid Partnership", html, rel)
            if loc.startswith("/ai-act") or loc.startswith("/compliance/okta-vs-workos-vs-1password-sso-tax-calculator") or loc.startswith("/compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees") or loc.startswith("/compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026") or loc.startswith("/pricing/chargeflow-vs-stripe-smart-disputes-year-1-cost") or loc.startswith("/pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost") or loc.startswith("/pricing/stripe-uk-vs-square-card-fees-year-1-calculator"):
                self.assertNotIn(footer, html, rel)
                self.assertNotIn('class="footer-disclosure"', html, rel)
                self.assertNotIn("/go/1password", html, rel)
                continue
            self.assertEqual(html.count(footer), 2 if rel in HERO_AFFILIATE_NOTE else 1, rel)
            self.assertIn('class="footer-disclosure"', html, rel)
            self.assertIn("index.html#methodology", html, rel)
            if any(marker in html for marker in markers):
                affiliate_pages.append(rel)
            self.assertNotIn(full, html, rel)
            self.assertNotIn("<strong>Affiliate Disclosure", html, rel)
        self.assertGreaterEqual(len(affiliate_pages), 10)
        self.assertIn("compare/close-vs-pipedrive-year-1-cost-calculator/index.html", affiliate_pages)
        self.assertIn("index.html", affiliate_pages)

    def test_affiliate_urls_are_not_labeled_direct_vendor_links(self):
        """A link whose URL is in affiliate_links.json, or whose path is /go/, is never labeled a direct vendor link."""
        label = "Direct vendor link"
        with open(os.path.join(DATA_DIR, "affiliate_links.json"), encoding="utf-8") as f:
            affiliate_data = json.load(f)
        urls = set()

        def walk(node):
            if isinstance(node, dict):
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)
            elif isinstance(node, str):
                value = node.strip()
                if value.startswith(("http://", "https://", "/go/")):
                    urls.add(value.split("#")[0].rstrip("/"))

        walk(affiliate_data)
        self.assertIn("https://whop.com/sell?a=baggyprairieae", urls)
        self.assertTrue(any(url.startswith("/go/") for url in urls))

        def is_affiliate_href(href):
            bare = href.split("#")[0].rstrip("/")
            path = urlparse(bare).path if "://" in bare else bare
            if path.startswith("/go/") or "/go/" in path:
                return True
            return bare in urls

        def context_for(html, pos):
            anchor_start = html.rfind("<a", 0, pos)
            if anchor_start != -1:
                close = html.find("</a>", anchor_start)
                if close != -1 and pos < close:
                    return html[anchor_start:close + 4]
            start = html.rfind("{", 0, pos)
            end = html.find("}", pos)
            if start != -1 and end != -1:
                return html[start:end + 1]
            return html[max(0, pos - 120):pos + 120]

        for dirpath, dirnames, filenames in os.walk(PUBLIC_DIR):
            dirnames[:] = [name for name in dirnames if name not in ("preview", "go")]
            if "index.html" not in filenames:
                continue
            rel = os.path.relpath(os.path.join(dirpath, "index.html"), PUBLIC_DIR)
            with open(os.path.join(dirpath, "index.html"), encoding="utf-8") as f:
                html = f.read()
            seen = set()
            for match in re.finditer(r'href="([^"]+)"', html):
                href = match.group(1)
                if not is_affiliate_href(href):
                    continue
                key = (rel, href, match.start())
                if key in seen:
                    continue
                seen.add(key)
                context = context_for(html, match.start())
                self.assertNotIn(label, context, f"{rel} labels {href} as a direct vendor link")
            for url in urls:
                start = 0
                while True:
                    found = html.find(url, start)
                    if found < 0:
                        break
                    context = context_for(html, found)
                    self.assertNotIn(label, context, f"{rel} labels {url} as a direct vendor link")
                    start = found + len(url)

    def test_jotform_guide_paid_partnership_above_first_link(self):
        """The Jotform guide keeps one short paid-partnership line above the first Jotform link."""
        rel = "guides/jotform-wix-app-setup-and-pricing-guide/index.html"
        with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
            html = f.read()
        note = "Paid partnership with Jotform (#JotformPartner). Some links are affiliate links."
        self.assertIn(note, html)
        first_jotform = None
        for match in re.finditer(r'<a\b[^>]*href="([^"]+)"', html):
            if "jotform" in match.group(1).lower():
                first_jotform = match
                break
        self.assertIsNotNone(first_jotform, "Jotform guide has no Jotform link")
        self.assertLess(html.index("Paid partnership"), first_jotform.start(), rel)
        self.assertEqual(html.count("Some links are affiliate links. They never change the math."), 1)
        self.assertNotIn("partnership-disclosure-box", html)


    def test_workbench_big_total_and_summary_card_alignment(self):
        """Verify .wb-big-total does not overflow .wb-result-col and 3 summary cards align 'See calculation' without stretching neighbors."""
        with open(os.path.join(PUBLIC_DIR, "assets/styles.css"), encoding="utf-8") as f:
            css = f.read()
        big_total_block = re.search(r"\.wb-big-total\s*\{(.*?)\}", css, re.S)
        self.assertIsNotNone(big_total_block)
        self.assertNotIn("3.35rem", big_total_block.group(1))
        self.assertNotIn("white-space: nowrap", big_total_block.group(1))
        self.assertIn("flex-wrap: wrap", big_total_block.group(1))
        self.assertIn("grid-template-columns: 248px minmax(290px, 320px) minmax(280px, 1fr);", css)
        self.assertIn("#calc-summary-strip,\n.summary-strip {\n  align-items: stretch;", css)
        self.assertNotIn(".summary-strip:has(details[open])", css)

        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            index_html = f.read()
        self.assertIn("function equalizeSummaryCards(stripEl)", index_html)
        self.assertIn("equalizeSummaryCards(summaryEl);", index_html)



    def test_jotform_wix_app_campaign_guide_and_tier_calculator(self):
        """Verify /guides/jotform-wix-app-setup-and-pricing-guide/ satisfies all Jotform $200 Creator Campaign requirements."""
        guide_rel = "guides/jotform-wix-app-setup-and-pricing-guide/index.html"
        calc_rel = "pricing/jotform-pricing-tier-calculator/index.html"
        with open(os.path.join(PUBLIC_DIR, guide_rel), encoding="utf-8") as f:
            html = f.read()
        for required_token in [
            "#JotformPartner",
            "/go/jotform-pricing",
            'rel="sponsored nofollow noopener"',
            "https://www.wix.com/app-market/web-solution/jotform",
            "https://info149840.wixsite.com/my-site-1",
            "https://form.jotform.com/262996430206056",
            "jotform-wix-app-walkthrough.mp4",
            "step1-jotform-builder.webp",
            "step2a-wix-app-market.webp",
            "step2b-wix-permissions.webp",
            "step3a-wix-editor-connect.webp",
            "step3b-wix-form-selected.webp",
            "step4a-live-wix-submission.webp",
            "step4b-thank-you-confirmation.webp",
            "step5-jotform-tables-verified.webp",
            "/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/",
            "/pricing/jotform-pricing-tier-calculator/",
        ]:
            self.assertIn(required_token, html, f"Missing '{required_token}' in {guide_rel}")
        self.assertRegex(html, r"/go/jotform(?!-pricing)")
        self.assertNotIn("partner=eriben02", html)
        self.assertNotIn("https://www.jotform.com/pricing/?partner=", html)
        for bad in ["—", "&mdash;", "SaaSTruth", "Erik", "Bengtsson"]:
            self.assertNotIn(bad, html, f"Forbidden token '{bad}' in {guide_rel}")

        with open(os.path.join(PUBLIC_DIR, calc_rel), encoding="utf-8") as f:
            calc_html = f.read()
        self.assertIn('href="/go/jotform-pricing"', calc_html)
        self.assertRegex(calc_html, r"/go/jotform(?!-pricing)")
        self.assertNotIn("partner=eriben02", calc_html)
        self.assertIn('href="https://www.jotform.com/pricing/"', calc_html)
        self.assertIn("What does Jotform Bronze include?", calc_html)
        self.assertIn("Jotform Bronze price and limits", calc_html)
        self.assertIn("/guides/jotform-wix-app-setup-and-pricing-guide/", calc_html)
        grid = re.search(r'class="related-calc-grid">(.*?)</div>\s*<details', calc_html, re.S)
        self.assertIsNotNone(grid)
        cards = grid.group(1)
        self.assertIn("typeform-vs-jotform-response-limit-and-hipaa-cost/", cards)
        self.assertIn("pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/", cards)
        self.assertIn("jotform-wix-app-setup-and-pricing-guide/", cards)
        self.assertNotIn("hubspot-true-cost-and-onboarding-fees/", cards)
        self.assertNotIn("close-crm-vs-hubspot", cards)
        for bad in ["—", "&mdash;", "SaaSTruth", "Erik", "Bengtsson"]:
            self.assertNotIn(bad, calc_html, f"Forbidden token '{bad}' in {calc_rel}")

        with open(os.path.join(DATA_DIR, "affiliate_links.json"), encoding="utf-8") as f:
            jotform = json.load(f)["jotform"]
        self.assertEqual(jotform["custom_links"]["pricing_go"], "/go/jotform-pricing")
        self.assertEqual(
            jotform["custom_links"]["pricing"],
            "https://www.jotform.com/pricing/?partner=saasbill",
        )
        pricing_go = os.path.join(PUBLIC_DIR, "go", "jotform-pricing", "index.html")
        hipaa_go = os.path.join(PUBLIC_DIR, "go", "jotform", "index.html")
        with open(pricing_go, encoding="utf-8") as f:
            pricing_html = f.read()
        with open(hipaa_go, encoding="utf-8") as f:
            hipaa_html = f.read()
        with open(os.path.join(BASE_DIR, "go", "jotform-pricing", "index.html"), encoding="utf-8") as f:
            self.assertEqual(pricing_html, f.read())
        self.assertIn('content="0;url=https://www.jotform.com/pricing/?partner=saasbill"', pricing_html)
        self.assertIn('location.replace("https://www.jotform.com/pricing/?partner=saasbill")', pricing_html)
        self.assertIn('rel="sponsored nofollow"', pricing_html)
        self.assertIn('<meta name="robots" content="noindex,nofollow">', pricing_html)
        self.assertIn("https://www.jotform.com/hipaa/pricing/?partner=saasbill", hipaa_html)
        self.assertNotIn("/go/jotform-pricing", hipaa_html)
        for hipaa_rel in (
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
            "pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html",
        ):
            with open(os.path.join(PUBLIC_DIR, hipaa_rel), encoding="utf-8") as f:
                hipaa_page = f.read()
            self.assertIn('href="/go/jotform"', hipaa_page, hipaa_rel)
            self.assertNotIn("/go/jotform-pricing", hipaa_page, hipaa_rel)



    def test_intercom_fin_cost_calculator_dedicated_page(self):
        """Verify /intercom-fin-cost-calculator/ uses calcToolYear1, defaults to 10 agents & 1,500 AI/mo, and has full progressive disclosure."""
        for rel, expected_canonical, expected_lead in [
            (
                "intercom-fin-cost-calculator/index.html",
                "https://saasbill.io/intercom-fin-cost-calculator/",
                "10 agents and 1,500 Fin resolutions a month cost $20,100 in Year 1 on Essential at $19 a seat plus $0.99 a resolution (Intercom pricing, 30 Nov 2026).",
            ),
            (
                "pricing/intercom-fin-ai-resolution-cost-calculator/index.html",
                "https://saasbill.io/pricing/intercom-fin-ai-resolution-cost-calculator/",
                "10 agents and 1,500 Fin resolutions a month cost $20,100 in Year 1 on Essential at $19 a seat plus $0.99 a resolution (Intercom pricing, 30 Nov 2026).",
            ),
            (
                "intercom-vs-freshdesk-cost-comparison/index.html",
                "https://saasbill.io/intercom-vs-freshdesk-cost-comparison/",
                "At 10 agents and 1,500 resolutions a month, Intercom is $20,100 and Freshdesk is $10,855 (2026 prices on this page).",
            ),
            (
                "intercom-vs-zendesk-cost-comparison/index.html",
                "https://saasbill.io/intercom-vs-zendesk-cost-comparison/",
                "At 10 agents and 1,500 resolutions a month, Intercom Fin is $0.99 each and Zendesk Suite Team is $1.50 after 5 resolutions per agent (2026).",
            ),
        ]:
            with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
                html = f.read()
            self.assertIn(f'<link rel="canonical" href="{expected_canonical}" />', html)
            self.assertIn('id="seat-slider" min="1" max="50" value="10"', html)
            self.assertIn('id="ai-slider" min="0" max="5000" step="100" value="1500"', html)
            self.assertIn("let currentSpotlightId = 'intercom-fin-ai';", html)
            self.assertIn(expected_lead, html)
            self.assertIn('id="wb-big-amount">$20,100</span>', html)
            self.assertIn('id="wb-best-option"', html)
            self.assertIn('id="wb-calc-details"', html)
            self.assertIn("Show calculation", html)
            self.assertIn('id="full-table-details"', html)
            self.assertIn("Compare all tools in this category", html)
            self.assertIn("Compare all tools &darr;", html)

            pos_inputs = html.find('class="wb-col-controls"')
            pos_answer = html.find('id="wb-result-mount"')
            pos_best = html.find('id="wb-best-option"')
            pos_calc = html.find('id="wb-calc-details"')
            pos_verdict = html.find('id="verdict-card"')
            pos_compare_all = html.find('id="full-table-details"')
            pos_sort = html.find('id="sort-mode"')
            pos_viz = html.find('id="calc-viz-panel"')
            pos_tbody = html.find('id="calc-tbody"')
            self.assertGreater(pos_answer, pos_inputs)
            self.assertGreater(pos_calc, pos_answer)
            self.assertGreater(pos_best, pos_calc)
            self.assertGreater(pos_verdict, pos_best)
            self.assertGreater(pos_compare_all, pos_verdict)
            self.assertGreater(pos_sort, pos_compare_all)
            self.assertGreater(pos_viz, pos_sort)
            self.assertGreater(pos_tbody, pos_viz)
            for bad in ["—", "&mdash;", "SaaSTruth", "Erik", "Bengtsson"]:
                self.assertNotIn(bad, html, f"Forbidden token '{bad}' in {rel}")


    def test_zendesk_and_hubspot_high_intent_calculators(self):
        """Zendesk spotlight pages and the HubSpot onboarding calculator: leads, disclosure, and Year-1 math."""
        zendesk_lead = "10 agents and 1,500 resolutions a month cost $32,700 on Zendesk Suite Team and $10,855 on Freshdesk (2026 prices on this page)."
        zendesk_vs_lead = "Zendesk Support Team and Freshdesk Growth both list $19 per agent per month on annual billing. Five agents cost $1,140 in Year 1 on either plan, before AI add-ons (checked 29 Nov 2026)."
        hubspot_pricing_lead = "Five Sales Hub Professional seats are $6,900: $5,400 plus a $1,500 onboarding fee (HubSpot pricing, Oct 2026)."
        hubspot_root_lead = "Sales Hub Professional is $1,500 and Marketing Hub Enterprise is $7,000 (HubSpot catalog, 2026). Five Sales Pro seats are $6,900 in Year 1."
        zendesk_pages = [
            (
                "zendesk-ai-cost-calculator/index.html",
                "https://saasbill.io/zendesk-ai-cost-calculator/",
                "Zendesk AI cost: $1.50 a resolution – saasbill.io",
                "Zendesk AI is $1.50 a resolution after 5 included",
                zendesk_lead,
            ),
            (
                "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
                "https://saasbill.io/pricing/zendesk-ai-resolution-and-automated-outcome-cost/",
                "Zendesk AI cost: $1.50 a resolution – saasbill.io",
                "Zendesk AI is $1.50 a resolution after 5 included",
                zendesk_lead,
            ),
            (
                "zendesk-vs-freshdesk-cost-comparison/index.html",
                "https://saasbill.io/zendesk-vs-freshdesk-cost-comparison/",
                "Zendesk vs Freshdesk Year-1 cost 2026 – saasbill.io",
                "Zendesk vs Freshdesk Year-1 cost",
                zendesk_vs_lead,
            ),
        ]
        for rel, canonical, title, h1, lead in zendesk_pages:
            with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
                html = f.read()
            self.assertIn(f'<link rel="canonical" href="{canonical}" />', html)
            self.assertIn(f"<title>{title}</title>", html)
            self.assertIn(f"<h1>{h1}</h1>", html)
            self.assertIn(f'<p class="lead">{lead}</p>', html)
            self.assertIn("let currentSpotlightId = 'zendesk-suite-team';", html)
            self.assertIn("function calcToolYear1(t, seats, aiVol, mode)", html)
            self.assertIn('id="wb-big-amount">$32,700</span>', html)
            self.assertIn("Freshdesk Growth + Freddy AI ($10,855/yr)", html)
            self.assertIn("saves $21,845/yr", html)
            self.assertIn('id="wb-calc-details"', html)
            self.assertIn('id="full-table-details"', html)
            self.assertIn("Show calculation", html)
            for bad in ["—", "&mdash;", "SaaSTruth", "Erik Bengtsson", "Erik", "Bengtsson"]:
                self.assertNotIn(bad, html, f"Forbidden token '{bad}' in {rel}")
            tools_m = re.search(r"const TOOLS = (\[.*?\]);\nconst AFFILIATES", html, re.S)
            fn_m = re.search(
                r"(function calcEffectiveSeats\(tool, seats\) \{.*?\n\}\n\nfunction calcToolYear1\(t, seats, aiVol, mode\) \{.*?\n\})\n\nconst VENDOR_CTA_LABELS",
                html,
                re.S,
            )
            self.assertIsNotNone(tools_m, rel)
            self.assertIsNotNone(fn_m, rel)
            runner = "const TOOLS = " + tools_m.group(1) + ";\n" + fn_m.group(1) + """
            const zd = calcToolYear1(TOOLS.find(t => t.id === 'zendesk-suite-team'), 10, 1500, 'annual');
            const fd = calcToolYear1(TOOLS.find(t => t.id === 'freshdesk-support'), 10, 1500, 'annual');
            console.log(JSON.stringify({zd: zd.year1Total, fd: fd.year1Total, saved: zd.year1Total - fd.year1Total}));
            """
            res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
            out = json.loads(res.stdout)
            self.assertEqual(out["zd"], 32700)
            self.assertEqual(out["fd"], 10855)
            self.assertEqual(out["saved"], 21845)
            if rel == "zendesk-vs-freshdesk-cost-comparison/index.html":
                title_text = re.search(r"<title>(.*?)</title>", html).group(1)
                desc_text = re.search(r'<meta name="description" content="(.*?)"', html).group(1)
                self.assertLessEqual(len(title_text), 60, title_text)
                self.assertLessEqual(len(desc_text), 155, desc_text)
                self.assertIn("2026", title_text)
                self.assertIn("Year-1", title_text)
                self.assertIn("Zendesk vs Freshdesk", title_text)
                self.assertIn('id="seat-prices"', html)
                self.assertIn("Zendesk Suite Enterprise + Copilot", html)
                for price in ("$1,140", "$1,500", "$3,300", "$4,140", "$6,900", "$8,940", "$1,380", "$3,960", "$5,340", "$6,420", "$23/agent", "$107/agent"):
                    self.assertIn(price, html, price)
                self.assertIn(">unknown<", html)
                self.assertIn("Accessed 29 Nov 2026.", html)
                self.assertIn("https://www.zendesk.com/pricing/", html)
                self.assertIn("https://www.freshworks.com/freshdesk/pricing/", html)
                for question in (
                    "Which is cheaper, Zendesk or Freshdesk?",
                    "Zendesk vs Freshdesk for small teams?",
                    "Do Zendesk and Freshdesk have a free plan?",
                    "What do Zendesk AI agents and Freshdesk Freddy cost?",
                    "How does Intercom compare with Zendesk and Freshdesk on price?",
                ):
                    self.assertEqual(html.count(question), 2, question)
                self.assertIn('"@type": "FAQPage"', html)
                self.assertIn('href="../intercom-vs-zendesk-cost-comparison/"', html)
                self.assertIn('href="../intercom-vs-freshdesk-cost-comparison/"', html)
                self.assertIn('href="../zendesk-ai-cost-calculator/"', html)
                self.assertIn("/go/zendesk", html)
                self.assertIn("/go/freshdesk", html)
                self.assertIn("Some links are affiliate links. They never change the math.", html)

        for inbound in (
            "zendesk-ai-cost-calculator/index.html",
            "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
            "intercom-vs-zendesk-cost-comparison/index.html",
            "intercom-vs-freshdesk-cost-comparison/index.html",
        ):
            with open(os.path.join(PUBLIC_DIR, inbound), encoding="utf-8") as f:
                inbound_html = f.read()
            self.assertIn("zendesk-vs-freshdesk-cost-comparison/", inbound_html, inbound)
            self.assertIn("Zendesk vs Freshdesk Year-1 comparison", inbound_html, inbound)

        with open(os.path.join(PUBLIC_DIR, "pricing/hubspot-true-cost-and-onboarding-fees/index.html"), encoding="utf-8") as f:
            pricing_html = f.read()
        self.assertIn(f'<p class="lead">{hubspot_pricing_lead}</p>', pricing_html)
        with open(os.path.join(PUBLIC_DIR, "hubspot-onboarding-fee-calculator/index.html"), encoding="utf-8") as f:
            hs_html = f.read()
        self.assertIn('<link rel="canonical" href="https://saasbill.io/hubspot-onboarding-fee-calculator/" />', hs_html)
        self.assertIn("HubSpot onboarding is $1,500 to $7,000.", hs_html)
        self.assertIn(f'<p class="lead">{hubspot_root_lead}</p>', hs_html)
        self.assertIn('id="hs-users"', hs_html)
        self.assertIn('id="hs-contacts"', hs_html)
        self.assertIn('id="hs-tier"', hs_html)
        self.assertIn('id="full-table-details"', hs_html)
        for bad in ["—", "&mdash;", "SaaSTruth", "Erik Bengtsson"]:
            self.assertNotIn(bad, hs_html)


    def test_zoominfo_renewal_notice_calculator(self):
        """ZoomInfo page: 60-day deadline, March 2024 +10% formula, quote-based pricing, no invented list price."""
        rel = "exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html"
        with open(os.path.join(PUBLIC_DIR, rel), encoding="utf-8") as f:
            html = f.read()
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        self.assertLessEqual(len(title), 60, title)
        self.assertTrue(title.endswith("– saasbill.io"), title)
        self.assertIn('href="https://saasbill.io/exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/"', html)
        self.assertIn("Show calculation", html)
        self.assertIn('id="zi-calc-details"', html)
        self.assertIn('id="full-table-details"', html)
        self.assertIn("https://www.zoominfo.com/legal/ltc_03_06_2024", html)
        self.assertIn("https://www.zoominfo.com/legal/ltc", html)
        self.assertIn('href="/go/close"', html)
        self.assertNotIn("refer.close.com", html)
        self.assertIn("Verified source", html)
        self.assertIn("not a ZoomInfo contact database", html)
        self.assertIn("out of date", html)
        self.assertNotIn("Direct vendor link", html)
        self.assertNotIn("Referral link", html)
        for bad in ["—", "&mdash;", "SaaSTruth", "Erik", "Bengtsson"]:
            self.assertNotIn(bad, html, bad)
        lead = re.search(r'<p class="lead">(.*?)</p>', html, re.S).group(1)
        self.assertEqual(lead.count(". "), 1)
        self.assertIn("60", lead)
        self.assertIn("10%", lead)
        self.assertIn("2026", lead)
        fn = re.search(r"(function calcZoomInfoRenewal\(input\) \{.*?\n\})\n\nfunction ziShiftDays", html, re.S)
        shift = re.search(r"(function ziShiftDays\(iso, delta\) \{.*?\n\})\n\nfunction ziFormatLong", html, re.S)
        self.assertIsNotNone(fn)
        self.assertIsNotNone(shift)
        runner = fn.group(1) + "\n" + shift.group(1) + """
        const a = calcZoomInfoRenewal({annual:20000, discountPct:0, initialYears:1, negotiatedPct:0, version:'2024', customUpliftPct:0});
        const b = calcZoomInfoRenewal({annual:20000, discountPct:20, initialYears:3, negotiatedPct:-10, version:'2024', customUpliftPct:0});
        const c = calcZoomInfoRenewal({annual:20000, discountPct:20, initialYears:3, negotiatedPct:0, version:'2025', customUpliftPct:5});
        const step = a.annual * a.extensionYears + a.upliftDollars * a.extensionYears + a.discountDollars * a.extensionYears;
        console.log(JSON.stringify({
          a: a,
          b: b,
          c: c,
          step: step,
          deadline: ziShiftDays('2027-06-30', -60)
        }));
        """
        res = subprocess.run(["node", "-e", runner], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout)
        self.assertEqual(out["a"]["extensionAnnual"], 22000)
        self.assertEqual(out["a"]["extensionTotal"], 22000)
        self.assertEqual(out["a"]["upliftDollars"], 2000)
        self.assertEqual(out["step"], out["a"]["extensionTotal"])
        self.assertEqual(out["b"]["discountDollars"], 5000)
        self.assertEqual(out["b"]["extensionAnnual"], 27000)
        self.assertEqual(out["b"]["extensionYears"], 3)
        self.assertEqual(out["b"]["extensionTotal"], 81000)
        self.assertEqual(out["b"]["negotiatedAnnual"], 18000)
        self.assertEqual(out["c"]["extensionAnnual"], 21000)
        self.assertEqual(out["c"]["extensionYears"], 1)
        self.assertEqual(out["c"]["discountDollars"], 0)
        self.assertEqual(out["deadline"], "2027-05-01")

        with open(os.path.join(PUBLIC_DIR, "index.html"), encoding="utf-8") as f:
            home = f.read()
        self.assertIn("./exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/", home)
        self.assertIn("ZoomInfo 60-Day Auto-Renewal Notice", home)

    def test_three_scenario_suite_and_cloudflare_beacon(self):
        """Zero, normal, and high scenarios for every calculator, plus the Cloudflare beacon."""
        res = subprocess.run(
            ["node", os.path.join(BASE_DIR, "tests", "test_calculator_scenarios.js")],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, (res.stdout or "") + (res.stderr or ""))
        self.assertIn("ok calculator scenarios", res.stdout)

    def test_microsoft_month_to_month_prices_are_published(self):
        rel = "compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html"
        for base in (BASE_DIR, PUBLIC_DIR):
            with open(os.path.join(base, rel), encoding="utf-8") as handle:
                html = handle.read()
            self.assertIn("$8.40 / $16.80 / $26.40, printed on Microsoft's US plan pages", html)
            self.assertIn(
                "Business Basic is $8.40, Business Standard is $16.80, and Business Premium is $26.40 per user per month.",
                html,
            )
            self.assertIn(
                "Microsoft month-to-month prices are the published US prices: $8.40, $16.80, and $26.40.",
                html,
            )
            self.assertIn("https://www.microsoft.com/en-us/microsoft-365/business/microsoft-365-business-basic", html)
            self.assertIn("https://www.microsoft.com/en-us/microsoft-365/business/microsoft-365-business-standard", html)
            self.assertIn("https://www.microsoft.com/en-us/microsoft-365/business/microsoft-365-business-premium", html)
            self.assertIn("Accessed Dec 10, 2026", html)
            for banned in ("partner price guides", "not printed", "modeled at", "—", "&mdash;"):
                self.assertNotIn(banned, html, banned)
        with open(os.path.join(BASE_DIR, "scripts", "build_workspace_m365_hipaa_page.py"), encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("partner price guides", source)
        self.assertNotIn("not printed on Microsoft", source)
        self.assertIn("MS_FLEX = {", source)
        for name in ("llms.txt", "llms-full.txt"):
            with open(os.path.join(BASE_DIR, name), encoding="utf-8") as handle:
                llms = handle.read()
            self.assertNotIn("partner price guides", llms, name)
            self.assertNotIn("not printed on Microsoft", llms, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
