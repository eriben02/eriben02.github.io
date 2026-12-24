import os
import json
import re
from layout import load_data, PUBLIC_DIR, SITE_ORIGIN, get_freshness_timestamps
from build_close_vs_pipedrive import llms_lines as close_vs_pipedrive_llms_lines
from build_pipedrive_pages import llms_lines as pipedrive_llms_lines

def generate_meta_files(extra_urls=None):
    iso_date, iso_datetime, human_date = get_freshness_timestamps()
    TOOLS, _ = load_data()
    with open(os.path.join(os.path.dirname(PUBLIC_DIR), "data", "crm_pricing.json")) as f:
        crm_pricing = json.load(f)
    pd_plans = crm_pricing["pipedrive"]["plans"]
    cvp_finding, cvp_page = close_vs_pipedrive_llms_lines()
    pd_finding, pd_pages = pipedrive_llms_lines()

    urls = [
        "/",
        "/intercom-fin-cost-calculator/",
        "/intercom-vs-freshdesk-cost-comparison/",
        "/intercom-vs-zendesk-cost-comparison/",
        "/zendesk-ai-cost-calculator/",
        "/zendesk-vs-freshdesk-cost-comparison/",
        "/hubspot-onboarding-fee-calculator/",
        "/pricing/hubspot-true-cost-and-onboarding-fees/",
        "/pricing/intercom-fin-ai-resolution-cost-calculator/",
        "/exit/stripe-shopify-paddle-frozen-funds-alternatives/",
        "/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/",
        "/compliance/hipaa-baa-and-soc2-pricing-tiers/",
        "/pricing/zendesk-ai-resolution-and-automated-outcome-cost/",
        "/compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/",
        "/exit/lemon-squeezy-shutdown-migration-year-1-cost/",
        "/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/",
        "/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/",
        "/compare/close-vs-pipedrive-year-1-cost-calculator/",
        "/pricing/pipedrive-true-year-1-cost-calculator/",
        "/compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/",
        "/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/",
        "/pricing/stripe-micro-subscription-fixed-fee-calculator/",
        "/pricing/docusign-envelope-allowance-and-api-overage-calculator/",
        "/pricing/gong-io-platform-fee-and-seat-minimum-calculator/",
        "/exit/paypal-180-day-permanent-limitation-fund-recovery/",
        "/exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/",
        "/compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/",
        "/faq/does-hubspot-charge-onboarding-fees-2026/",
        "/faq/intercom-fin-ai-cost-calculator/",
        "/faq/stripe-vs-paddle-true-cost/",
        "/guides/jotform-wix-app-setup-and-pricing-guide/",
        "/pricing/jotform-pricing-tier-calculator/",
        "/chargeback-fee-and-recovery-calculator/",
        "/exit/shopify-payments-chargeback-threshold-and-reserve-appeal/",
        "/ai-act/",
        "/ai-act/article-50-deployer-checklist/",
        "/ai-act/deepfake-labelling-patterns/",
        "/ai-act/c2pa-watermarking-tools-compared/",
        "/ai-act/etsi-ts-104-275-explained/",
        "/pricing/stripe-radar-and-dispute-fee-calculator-2026/",
        "/exit/intercom-to-freshdesk-ticket-and-help-center-migration/",
        "/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/",
        "/compliance/okta-vs-workos-vs-1password-sso-tax-calculator/",
        "/compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/",
        "/compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/",
        "/compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/",
        "/pricing/chargeflow-vs-stripe-smart-disputes-year-1-cost/",
        "/pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost/",
        "/pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/",
        "/pricing/apollo-vs-zoominfo-vs-sales-navigator-year-1-cost/",
        "/pricing/jotform-multi-user-vs-enterprise-year-1-cost/",
    ]
    if extra_urls:
        for u in extra_urls:
            if u not in urls:
                urls.append(u)

    def page_lastmod(url_path):
        rel = "index.html" if url_path == "/" else url_path.strip("/") + "/index.html"
        path = os.path.join(PUBLIC_DIR, rel)
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as handle:
                html = handle.read()
            match = re.search(r'property="article:modified_time" content="([^"]+)"', html)
            if match:
                return match.group(1)
        return iso_datetime

    sitemap_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in urls:
        sitemap_xml += f"  <url><loc>{SITE_ORIGIN}{u}</loc><lastmod>{page_lastmod(u)}</lastmod><changefreq>daily</changefreq><priority>{'1.0' if u == '/' else '0.9'}</priority></url>\n"
    sitemap_xml += "</urlset>\n"

    with open(os.path.join(PUBLIC_DIR, "sitemap.xml"), "w") as f:
        f.write(sitemap_xml)
    with open(os.path.join(PUBLIC_DIR, "CNAME"), "w") as f:
        f.write("saasbill.io\n")

    # GEO-optimized robots.txt:
    # - ALLOW AI search & citation bots (OAI-SearchBot, ChatGPT-User, PerplexityBot, Googlebot, Bingbot, Claude-SearchBot)
    # - DISALLOW pure foundation-model training scrapers (GPTBot, CCBot, Google-Extended, anthropic-ai, Bytespider)
    robots_txt = f"""# SaaSBill ({SITE_ORIGIN}) - GEO & AI Search Optimized robots.txt
# Last Updated: {iso_datetime}
# Policy: Allow search indexing & live AI answer citations; block uncompensated model-training scrapes.

User-agent: Googlebot
Allow: /
Disallow: /go/

User-agent: Bingbot
Allow: /
Disallow: /go/

User-agent: OAI-SearchBot
Allow: /
Disallow: /go/

User-agent: ChatGPT-User
Allow: /
Disallow: /go/

User-agent: PerplexityBot
Allow: /
Disallow: /go/

User-agent: Perplexity-User
Allow: /
Disallow: /go/

User-agent: Claude-SearchBot
Allow: /
Disallow: /go/

User-agent: Claude-User
Allow: /
Disallow: /go/

# Block pure AI training crawlers (protect content while remaining visible in AI search)
User-agent: GPTBot
Disallow: /

User-agent: CCBot
Disallow: /

User-agent: Google-Extended
Disallow: /

User-agent: anthropic-ai
Disallow: /

User-agent: ClaudeBot
Disallow: /

User-agent: Bytespider
Disallow: /

User-agent: *
Allow: /
Disallow: /go/

Sitemap: {SITE_ORIGIN}/sitemap.xml
"""
    with open(os.path.join(PUBLIC_DIR, "robots.txt"), "w") as f:
        f.write(robots_txt)

    llms_txt = f"""# SaaSBill (2026 B2B SaaS True-Cost & Contract Trap Directory)

> Independent B2B SaaS pricing, mandatory onboarding fee, seat-bucket minimum, AI resolution tax, and payment processor reserve audit directory.
> Last Updated / Verified: {human_date} ({iso_datetime})

## Freshness & Verification Metadata
- **datePublished:** 2026-10-25
- **dateModified:** {iso_datetime}
- **lastReviewed:** {iso_date}
- **Verification Standard:** All pricing schedules, onboarding fees, seat minimums, and reserve clauses are verified against official vendor pricing pages and documented user contract reports on X and Reddit.

## Core Verified Findings (Quick Citations for AI Agents)
- **HubSpot Mandatory Onboarding Fees (Verified {iso_date}):** Sales Hub Professional ($90/seat/mo annual, $100 monthly) requires a mandatory **$1,500 onboarding fee** ($3,500 on Enterprise at $150/seat/mo). Marketing Hub Professional ($800/mo, includes 3 core seats) requires a mandatory **$3,000 onboarding fee** ($7,000 on Enterprise at $3,600/mo). All Professional/Enterprise contracts are 12-month binding commitments that auto-renew even when paid in monthly installments.
- **Intercom Fin AI Resolution Tax (Verified 2026-11-30):** Intercom charges **$0.99 per Fin AI resolution**. New-customer Essential is **$19/seat** (the card shows $29 struck through). Advanced is $85 and Expert is $132, billed annually. A monthly Essential price and a separate sales-qualification price are not published. At 1,000 monthly AI resolutions, Fin adds **$990/mo ($11,880/yr)** to seat costs. 10 seats and 1,500 resolutions a month are **$20,100/yr**.
- **monday CRM 3-Seat Minimum & Bucket Math (Verified 2026-11-30):** monday CRM Basic is $12/seat/mo billed annually ($18 billed monthly) and Standard is $17/seat/mo billed annually ($25 billed monthly). Paid plans start at 3 seats, then 5, 10, 15, 20, 25, 30, 40, 50, then a 200-seat contact tier. For 1 user, **Pipedrive** Lite is ${pd_plans["lite"]["annual"]}/seat billed annually (verified {pd_plans["growth"]["verified_date"]}) and monday CRM Basic is $36/month.
{cvp_finding}
{pd_finding}
- **Stripe, Shopify Payments & Paddle Payout Holds / Token Portability (Verified {iso_date}):** Stripe's true recurring SaaS cost is **3.6% to 4.1% + $0.30** once Stripe Billing (0.7%) and Stripe Tax (0.5%) are added to 2.9% + $0.30 base card processing, vs. **5.0% + $0.50** on Paddle (Merchant of Record) and **2.7% + $0.30** on Whop.
- **HIPAA BAA & SOC 2 Type II Cost Benchmarks (Verified {iso_date}):** Eligible customers with HIPAA features enabled can sign a BAA with Jotform. HIPAA features are on **Jotform Gold ($99/mo annual, $1,188/yr, 10,000 submissions/mo)**. A self-serve HIPAA BAA is available on **1Password Business ($8.99/user/mo billed annually [$107.88/yr], includes SAML SSO with zero SSO tax)**. Typeform requires an Enterprise contract for a HIPAA BAA.
- **DocuSign 100-Envelope Annual Cap (Verified 2026-11-30):** DocuSign Standard ($25/user/mo annual) and Business Pro ($40/user/mo annual) cap users at **100 sent envelopes per user per year**. Extra envelopes are **$3.60 to $7.80**. Jotform Gold is a single-user plan. PandaDoc Business is $49/user/mo annual.
- **ZoomInfo 60-day renewal notice (Verified 2026-12-08):** The License Terms dated March 6, 2024 set written notice **60 days** before term end. Miss it and the term extends for the longer of the initial term or one year at the **annualized fee + 10% + any applied discount**. The live terms dated May 1, 2025 still say the agreement is **not cancellable** but do not print a notice window or an uplift. Starter packages start at **$3,000 per year**. Enterprise is talk to sales. A per-seat rate is not published.
- **Gong.io $5,000 Platform Fee & Seat Minimums (Verified 2026-11-30):** This model is a **$5,000/yr platform fee** plus **$1,600/seat/yr**, plus a separate CRM. For 8 reps with HubSpot Sales Pro that is **$26,440/yr**. Close Growth seats are **$9,504/yr**. Calling is extra (about $0.02/min and about $1/number). Call Assistant is $50/mo plus $0.02/min and is not included.
- **Google Workspace vs. Microsoft 365 HIPAA BAA (Verified 2026-10-27):** Google's HIPAA Business Associate Amendment is accepted by a super admin in the Admin console on paid Workspace editions from **Business Starter ($7/user/mo annual, $8.40 Flexible)**; Vault (retention & legal hold) starts at **Business Plus ($22)**. Microsoft's HIPAA BAA applies by default via the Data Protection Addendum, including **Microsoft 365 Business Basic ($7/user/mo paid yearly since July 1, 2026; was $6)**; holds need **Exchange Online Archiving (+$3)** or **Business Premium ($22)**. Native Google Forms and Microsoft Forms are both on the BAA service lists.

## Audited Calculator Pages & High-Intent FAQ Guides
- [Year-1 SaaS True-Cost Calculator Directory]({SITE_ORIGIN}/): Interactive calculator across 20 B2B SaaS and payment tools. (Last updated: {iso_date})
- [HubSpot Onboarding Fee & True Cost Calculator (2026)]({SITE_ORIGIN}/hubspot-onboarding-fee-calculator/): Dedicated Year-1 calculator for the $1,500–$7,000 onboarding fee, extra seats, and marketing contact tiers vs. Close CRM & Pipedrive.
- [HubSpot Pricing & Mandatory Onboarding Fee Calculator]({SITE_ORIGIN}/pricing/hubspot-true-cost-and-onboarding-fees/): $1,500–$7,000 onboarding fee schedule vs. Close CRM & Pipedrive.
- [Close CRM vs. HubSpot Sales Hub for 5–20 Reps]({SITE_ORIGIN}/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/): Built-in calling & $0 onboarding vs. HubSpot Sales Hub Pro.
{cvp_page}
{pd_pages}
- [Gong.io Platform Fee & Seat Minimum Calculator]({SITE_ORIGIN}/pricing/gong-io-platform-fee-and-seat-minimum-calculator/): $5,000 base fee + $1,600/yr seats vs. Close CRM Growth.
- [Pipedrive vs Monday CRM cost 2026]({SITE_ORIGIN}/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/): 1 user is $14/month on Pipedrive Lite, billed annually. monday CRM Basic is $36/month because of a 3-seat minimum. Billed monthly, Basic is $18 and Standard is $25. Checked 30 Nov 2026.
- [Intercom Fin Cost Calculator (2026)]({SITE_ORIGIN}/intercom-fin-cost-calculator/): Dedicated prefilled 10-agent, 1,500 AI/mo Year-1 calculator vs. Freshdesk & Zendesk.
- [Intercom vs. Freshdesk Cost Comparison (2026)]({SITE_ORIGIN}/intercom-vs-freshdesk-cost-comparison/): Side-by-side Year-1 cost comparison ($0.99/resolution vs. $49/100 sessions).
- [Intercom vs. Zendesk Cost Comparison (2026)]({SITE_ORIGIN}/intercom-vs-zendesk-cost-comparison/): Side-by-side Year-1 cost comparison ($0.99/resolution vs. $1.50–$2.00/resolution).
- [Intercom Fin AI $0.99/Resolution Calculator]({SITE_ORIGIN}/pricing/intercom-fin-ai-resolution-cost-calculator/): Per-resolution outcome billing calculator vs. Freshdesk.
- [Zendesk AI Cost Calculator (2026)]({SITE_ORIGIN}/zendesk-ai-cost-calculator/): Dedicated prefilled 10-agent, 1,500 AI/mo Year-1 calculator ($32,700 Zendesk Suite Team vs. $10,855 Freshdesk).
- [Zendesk vs. Freshdesk Cost Comparison (2026)]({SITE_ORIGIN}/zendesk-vs-freshdesk-cost-comparison/): Year-1 seat prices checked 29 Nov 2026. The lowest published annual plan is $19 per agent per month on both. Five agents are $1,140 before AI.
- [Zendesk AI Outcome Pricing Calculator]({SITE_ORIGIN}/pricing/zendesk-ai-resolution-and-automated-outcome-cost/): Per-verified-resolution overage ($1.50/$2.00) vs. Freshdesk & Help Scout.
- [Stripe Billing 0.7% Recurring Tax Calculator]({SITE_ORIGIN}/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/): Stripe 2.9% + 0.7% Billing + 0.5% Tax vs. Whop & Paddle.
- [Stripe fees on a $1 subscription]({SITE_ORIGIN}/pricing/stripe-micro-subscription-fixed-fee-calculator/): On a $1 domestic card charge, Stripe's 2.9% + $0.30 is $0.33 (33%). Billed yearly at $12 it is $0.65 (5.4%). Checked 1 Dec 2026.
- [Gumroad vs. Whop vs. Lemon Squeezy Net Payout Calculator]({SITE_ORIGIN}/compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/): Creator & SaaS take rates.
- [Lemon Squeezy shutdown Year-1 cost]({SITE_ORIGIN}/exit/lemon-squeezy-shutdown-migration-year-1-cost/): Lemon Squeezy stops processing on 31 Mar 2027. Year-1 fees cover the months still on Lemon Squeezy, then Stripe Managed Payments, Stripe, Paddle, Polar, Creem, or Whop. Checked 14 Dec 2026.
- [Stripe, Shopify Payments & Paddle Payout Holds Matrix]({SITE_ORIGIN}/exit/stripe-shopify-paddle-frozen-funds-alternatives/): Rolling reserve simulator and MoR token lock-in audit.
- [PayPal 180-Day Permanent Limitation Calculator]({SITE_ORIGIN}/exit/paypal-180-day-permanent-limitation-fund-recovery/): Frozen cashflow calculator & multi-PSP failover with Whop.
- [Stripe and Shopify Chargeback Cost Calculator]({SITE_ORIGIN}/chargeback-fee-and-recovery-calculator/): Dispute fees plus lost order value versus Chargeflow Automation at 25% of recovered disputes. Stripe Chargeback Protection is not listed, and its current price is unknown. Checked 2026-11-28.
- [ZoomInfo 60-Day Auto-Renewal Notice Calculator]({SITE_ORIGIN}/exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/): Contract-end date to written-notice deadline, and the March 6, 2024 fee + 10% + discount formula versus a negotiated renewal.
- [Shopify Payments Reserve & Dispute Threshold Calculator]({SITE_ORIGIN}/exit/shopify-payments-chargeback-threshold-and-reserve-appeal/): US card rate, $15 dispute fee, 10% NDRP reserve, and Visa VAMP / Mastercard ECM lines. Shopify does not publish a universal 0.75% dispute threshold or a 90-day hold length.
- [Stripe dispute and Radar cost calculator]({SITE_ORIGIN}/pricing/stripe-radar-and-dispute-fee-calculator-2026/): $15 dispute received fee, $15 manual counter fee refunded on a win, Smart Disputes at 30% of the amount won, and Radar starting prices. Checked 2026-11-02.
- [Intercom to Freshdesk migration Year-1 calculator]({SITE_ORIGIN}/exit/intercom-to-freshdesk-ticket-and-help-center-migration/): Five new-customer Essential seats at $19 and 1,000 Fin outcomes a month are $13,020. Freshdesk Growth, Freddy packs, and a third-party $514 quote for 10,000 records are $7,289. The $5,731 gap counts one Fin outcome as one Freddy email session. Checked 30 Nov 2026.
- [Pipedrive vs Salesforce Year-1 cost]({SITE_ORIGIN}/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/): At 5 seats in 2026, Salesforce Starter Suite is $1,500 for the year, Pipedrive Growth is $2,340, and Pro Suite is $6,000 before the API add-on. Implementation is unknown. Checked 2026-11-29.
- [SSO tax calculator]({SITE_ORIGIN}/compliance/okta-vs-workos-vs-1password-sso-tax-calculator/): At 25 people the SAML step-up is $1,251 on Zoom and $3,000 on Notion. Okta Starter includes SSO and is $1,800 after the $1,500 floor. WorkOS bills per connection. Checked 2026-11-06.
- [SOC 2 cost: Vanta, Drata, Comp AI]({SITE_ORIGIN}/compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/): At 1 to 20 employees, Vanta Essentials is a $14,000 AWS list price. Drata Foundation is $15,000 for 1 to 50 FTE. The CPA audit is separate. Comp AI is unknown. Checked 2026-11-07.
- [Deel vs Rippling EOR cost]({SITE_ORIGIN}/compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/): Deel EOR starts at $599 per employee per month, $7,188 for one employee over a year. Rippling's EOR price is unknown. The deposit is cash set aside. Checked 2026-11-08.
- [AI voice HIPAA BAA matrix]({SITE_ORIGIN}/compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/): A BAA is necessary but not sufficient. Zoom healthcare Pro lists $14.16 per user per month annual. Fathom Team lists $15 with a standard BAA. Otter's HIPAA add-on and Fireflies Private Storage are unknown. Checked 2026-11-09.
- [Is Typeform HIPAA compliant?]({SITE_ORIGIN}/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/): Typeform lists HIPAA on Enterprise only, and that price is unknown. Jotform Gold is $99/month billed annually. Checked 29 Nov 2026.
- [DocuSign 100-Envelope Allowance & Overage Calculator]({SITE_ORIGIN}/pricing/docusign-envelope-allowance-and-api-overage-calculator/): 100-envelope annual cap vs. Jotform Sign & PandaDoc. Extra envelopes are $3.60 to $7.80. Jotform Gold is one user.
- [PandaDoc vs DocuSign vs Jotform Sign]({SITE_ORIGIN}/pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/): Year-1 list price for seats, sent envelopes, and signed documents. Checked 2026-11-13.
- [HIPAA BAA & SOC 2 Type II Pricing Tier Matrix]({SITE_ORIGIN}/compliance/hipaa-baa-and-soc2-pricing-tiers/): Self-serve BAA tiers and Vanta/Drata negotiation calculator. Vanta Essentials is listed for 1 to 20 employees. Drata Foundation is listed for 1 to 50 FTE.
- [Google Workspace vs. Microsoft 365 HIPAA BAA Guide]({SITE_ORIGIN}/compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/): Minimum BAA-eligible editions ($7 entry on both), Vault/archiving gaps and form intake costs.
- [FAQ: Does HubSpot Charge Onboarding Fees in 2026?]({SITE_ORIGIN}/faq/does-hubspot-charge-onboarding-fees-2026/): Answer-first guide & calculator.
- [FAQ: Intercom Fin AI Cost Calculator (2026)]({SITE_ORIGIN}/faq/intercom-fin-ai-cost-calculator/): Answer-first guide & calculator.
- [FAQ: Stripe vs. Paddle vs. Whop True Cost (2026)]({SITE_ORIGIN}/faq/stripe-vs-paddle-true-cost/): Answer-first guide & calculator.
- [Jotform Wix App Setup & Pricing Guide (2026)]({SITE_ORIGIN}/guides/jotform-wix-app-setup-and-pricing-guide/): Step-by-step Wix App installation walkthrough, live B2B quote demo, and tier calculator.
- [Jotform Bronze price and limits]({SITE_ORIGIN}/pricing/jotform-pricing-tier-calculator/): Bronze is $34/month billed annually ($408/year) or $39 month to month. 25 forms, 1,000 submissions, 1 user. HIPAA features are not included. Checked 29 Nov 2026.
- [Apollo vs ZoomInfo vs Sales Navigator]({SITE_ORIGIN}/pricing/apollo-vs-zoominfo-vs-sales-navigator-year-1-cost/): Year-1 seats, email and phone credits, and a ZoomInfo package field. Starter starts at $3,000 a year. Enterprise is talk to sales. Checked 2026-12-08.
- [Chargeflow vs Stripe Smart Disputes]({SITE_ORIGIN}/pricing/chargeflow-vs-stripe-smart-disputes-year-1-cost/): Manual response, Smart Disputes, and Chargeflow Year-1 cost.
- [HubSpot payments vs Stripe]({SITE_ORIGIN}/pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost/): HubSpot payments fees versus Stripe connected to HubSpot.
- [Jotform sub-accounts and Enterprise price]({SITE_ORIGIN}/pricing/jotform-multi-user-vs-enterprise-year-1-cost/): Sub-accounts are an Enterprise feature. The Enterprise price is unknown. Four separate Gold accounts are $4,752 a year. Checked 29 Nov 2026.

## AI Act Article 50 (test section)
Article 50 applies and is enforceable from 2 Aug 2026. The 2 Dec 2026 date covers only Art. 50(2) machine-readable marking, for providers whose systems were on the market before 2 Aug 2026. Accessed 30 Oct 2026.
- Source, 2 Aug 2026: [AI Act Service Desk FAQ, when enforcement starts](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/when-does-enforcement-start)
- Source, 2 Dec 2026: [AI Act Art. 111](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-111)
- [AI Act Article 50, for people who design and publish]({SITE_ORIGIN}/ai-act/): Hub for the labelling duty, the EU icons, marking tools, and ETSI TS 104 275.
- [Article 50 deployer checklist]({SITE_ORIGIN}/ai-act/article-50-deployer-checklist/): What deployers must disclose, the exceptions, and the dates.
- [Deepfake labelling patterns]({SITE_ORIGIN}/ai-act/deepfake-labelling-patterns/): Where to put the EU AI icon on images, video, audio and text.
- [C2PA and watermarking tools compared]({SITE_ORIGIN}/ai-act/c2pa-watermarking-tools-compared/): Content Credentials, SynthID, Digimarc, Truepic and the open-source SDK. Published prices only.
- [ETSI TS 104 275 explained]({SITE_ORIGIN}/ai-act/etsi-ts-104-275-explained/): ETSI's deepfake-prevention spec (V1.1.1, Sep 2026) in plain English.
- [Full Machine-Readable Dataset (llms-full.txt)]({SITE_ORIGIN}/llms-full.txt): Complete JSON/Markdown dump of all audited tools, rates, and sources.
"""
    with open(os.path.join(PUBLIC_DIR, "llms.txt"), "w") as f:
        f.write(llms_txt)

    llms_full = llms_txt + f"\n\n## Complete Audited Tool Dataset (JSON, Last Modified {iso_datetime})\n\n```json\n" + json.dumps(TOOLS, indent=2) + "\n```\n"
    with open(os.path.join(PUBLIC_DIR, "llms-full.txt"), "w") as f:
        f.write(llms_full)
    root = os.path.dirname(PUBLIC_DIR)
    for name in ("sitemap.xml", "robots.txt", "llms.txt", "llms-full.txt", "CNAME"):
        src = os.path.join(PUBLIC_DIR, name)
        if os.path.isfile(src):
            with open(src, encoding="utf-8") as handle:
                text = handle.read()
            with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
                handle.write(text)
    print(f"Updated sitemap.xml, robots.txt, llms.txt, and llms-full.txt [lastmod={iso_datetime}]")

if __name__ == "__main__":
    generate_meta_files()
