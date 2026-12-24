import json
import os
from datetime import datetime

from deploy_guard import DeployGuardError, check_html

# Repo root (this file lives in scripts/). Published pages are copied from public/ to the root for GitHub Pages.
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
PUBLIC_DIR = os.path.join(BASE_DIR, "public")
SITE_ORIGIN = "https://saasbill.io"
BASE_PATH = ""

# Exact Cloudflare Web Analytics snippet. Content pages place it immediately
# before </body>. /go/ redirects place the same string in <head> (see
# scripts/build_go_redirects.py) because those pages refresh with delay 0.
CF_WEB_ANALYTICS = (
    "<!-- Cloudflare Web Analytics -->"
    "<script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' "
    "data-cf-beacon='{\"token\": \"94a8dcc3648c4d3a93119f4f7dfc1577\"}'></script>"
    "<!-- End Cloudflare Web Analytics -->"
)

def get_freshness_timestamps():
    now_local = datetime.now().astimezone()
    iso_date = now_local.strftime("%Y-%m-%d")
    iso_datetime = now_local.isoformat(timespec="seconds")
    human_date = now_local.strftime("%b %d, %Y")
    return iso_date, iso_datetime, human_date

def load_data():
    with open(os.path.join(DATA_DIR, "tools.json")) as f:
        tools = json.load(f)
    with open(os.path.join(DATA_DIR, "affiliate_links.json")) as f:
        affiliates = json.load(f)
    return tools, affiliates


# One result line for every calculator. Pages call window.saasbillResultLine
# and window.saasbillApplyWorkbench. Homepage payment math does not call these.
WORKBENCH_JS = r"""
    window.saasbillMoney = function (n) {
      var v = Math.round(Number(n) || 0);
      var sign = v < 0 ? '-' : '';
      return sign + '$' + Math.abs(v).toLocaleString('en-US');
    };
    window.saasbillResultLine = function (hidden, sticker) {
      var h = Math.round(Number(hidden) || 0);
      var s = Math.round(Number(sticker) || 0);
      if (h <= 0) return 'Matches advertised price ($0 hidden fees).';
      var pct = s > 0 ? Math.round((h / s) * 100) : 0;
      return '+' + window.saasbillMoney(h) + ' (+' + pct + '%) above advertised price.';
    };
    window.saasbillApplyWorkbench = function (opts) {
      opts = opts || {};
      var sticker = Math.max(0, Math.round(Number(opts.sticker) || 0));
      var seats = Math.max(0, Math.round(Number(opts.seats) || 0));
      var hidden = Math.max(0, Math.round(Number(opts.hidden) || 0));
      var total = Math.round(Number(opts.total));
      if (!isFinite(total)) total = sticker + seats + hidden;
      var parts = Math.max(1, sticker + seats + hidden);
      function node(id) { return document.getElementById(id); }
      function setText(id, value) {
        var el = node(id);
        if (el) el.textContent = value;
      }
      function setFlex(id, amount) {
        var el = node(id);
        if (!el) return;
        var share = amount <= 0 ? 8 : (amount / parts) * 100;
        el.style.flex = share + ' 1 0px';
      }
      setText('shell-product', opts.product || '');
      if (opts.unknownPrice) {
        var unknownLabel = opts.unknownLabel || 'unknown';
        setText('shell-big', unknownLabel);
        setText('shell-quote', 'True Year-1 cost');
        setText('shell-sub', opts.unknownNote || 'Price is unknown.');
        setText('shell-amt-base', unknownLabel);
        setText('shell-amt-seats', unknownLabel);
        setText('shell-amt-hidden', unknownLabel);
        setText('shell-title-base', 'Sticker Price');
        setText('shell-title-seats', opts.seatsTitle || 'Other sticker fees');
        setText('shell-title-hidden', 'Cost above list price');
        setText('shell-sub-base', opts.baseLabel || 'Advertised price');
        setText('shell-sub-seats', opts.seatsLabel || 'Included in the sticker');
        setText('shell-sub-hidden', opts.hiddenLabel || 'Fees above the advertised price');
        var mathUnknown = node('shell-math');
        if (mathUnknown && opts.mathHtml) mathUnknown.innerHTML = opts.mathHtml;
        var bestUnknown = node('shell-best');
        if (bestUnknown && opts.bestHtml) bestUnknown.innerHTML = opts.bestHtml;
        var ctaUnknown = node('shell-cta');
        if (ctaUnknown && opts.ctaHref) {
          ctaUnknown.href = opts.ctaHref;
          var unknownCtaLabel = opts.ctaLabel || 'See pricing';
          ctaUnknown.textContent = /→\s*$/.test(unknownCtaLabel) ? unknownCtaLabel : unknownCtaLabel + ' \u2192';
          if (opts.ctaVendor) ctaUnknown.setAttribute('data-vendor', opts.ctaVendor);
        }
        setText('shell-sticker', unknownLabel);
        setText('shell-gap', unknownLabel);
        if (opts.product) setText('shell-sticker-note', opts.product);
        var perUnknown = node('shell-per');
        if (perUnknown && opts.perLabel) perUnknown.textContent = opts.perLabel;
        return;
      }
      setText('shell-big', window.saasbillMoney(total));
      setText('shell-quote', 'True Year-1 cost');
      setText('shell-sub', window.saasbillResultLine(hidden, sticker + seats));
      setText('shell-amt-base', window.saasbillMoney(sticker));
      setText('shell-amt-seats', window.saasbillMoney(seats));
      setText('shell-amt-hidden', window.saasbillMoney(hidden));
      setText('shell-title-base', 'Sticker Price');
      setText('shell-title-seats', opts.seatsTitle || 'Other sticker fees');
      setText('shell-title-hidden', 'Cost above list price');
      setText('shell-sub-base', opts.baseLabel || 'Advertised price');
      setText('shell-sub-seats', opts.seatsLabel || 'Included in the sticker');
      setText('shell-sub-hidden', opts.hiddenLabel || 'Fees above the advertised price');
      setFlex('shell-row-base', sticker);
      setFlex('shell-row-seats', seats);
      setFlex('shell-row-hidden', hidden);
      var seatsRow = node('shell-row-seats');
      if (seatsRow) seatsRow.style.display = seats <= 0 ? 'none' : '';
      var math = node('shell-math');
      if (math && opts.mathHtml) math.innerHTML = opts.mathHtml;
      var best = node('shell-best');
      if (best && opts.bestHtml) best.innerHTML = opts.bestHtml;
      var cta = node('shell-cta');
      if (cta && opts.ctaHref) {
        cta.href = opts.ctaHref;
        var label = opts.ctaLabel || 'See pricing';
        cta.textContent = /→\s*$/.test(label) ? label : label + ' \u2192';
        if (opts.ctaVendor) cta.setAttribute('data-vendor', opts.ctaVendor);
      }
      setText('shell-sticker', window.saasbillMoney(sticker + seats));
      setText('shell-gap', hidden > 0 ? '+' + window.saasbillMoney(hidden) : '$0');
      if (opts.product) setText('shell-sticker-note', opts.product);
      var per = node('shell-per');
      if (per && opts.perLabel) per.textContent = opts.perLabel;
    };
"""


def render_workbench(controls_html, controls_title="Your numbers", chart_title="Year-1 cost", cta_href="#comparison", cta_label="See pricing", cta_vendor="saasbill"):
    """Shared tactile editorial workbench: recessed controls, stacked bar, raised result column, summary cards."""
    # Hash links stay on this site. vendor_cta_click is for vendor and affiliate clicks only.
    if str(cta_href).startswith("#"):
        cta_attrs = ""
    else:
        cta_attrs = ' data-track="vendor-cta" data-vendor="%s" data-cta-location="workbench"' % cta_vendor
    return f"""
<div class="unified-inspector-tray">
<section class="calc-box editorial-workbench" aria-label="True cost calculator">
  <div class="workbench-grid">
    <div class="wb-col-controls">
      <div class="wb-col-title">{controls_title}</div>
      <div class="wb-controls-stack">
        {controls_html}
      </div>
    </div>
    <div class="wb-col-chart">
      <div class="wb-col-title">{chart_title}</div>
      <div class="wb-vbar-container" aria-live="polite">
        <div class="wb-vbar-row" id="shell-row-base" style="flex: 40 1 0px;">
          <div class="wb-vbar-block block-base"><span class="wb-block-amount" id="shell-amt-base">$0</span></div>
          <div class="wb-callout-item"><div class="wb-leader-line"></div><div class="wb-callout-text"><strong id="shell-title-base">Sticker Price</strong><span id="shell-sub-base">Advertised price</span></div></div>
        </div>
        <div class="wb-vbar-row" id="shell-row-seats" style="flex: 8 1 0px;">
          <div class="wb-vbar-block block-seats"><span class="wb-block-amount" id="shell-amt-seats">$0</span></div>
          <div class="wb-callout-item"><div class="wb-leader-line"></div><div class="wb-callout-text"><strong id="shell-title-seats">Other sticker fees</strong><span id="shell-sub-seats">Included in the sticker</span></div></div>
        </div>
        <div class="wb-vbar-row" id="shell-row-hidden" style="flex: 52 1 0px;">
          <div class="wb-vbar-block block-hidden"><span class="wb-block-amount" id="shell-amt-hidden">$0</span></div>
          <div class="wb-callout-item"><div class="wb-leader-line"></div><div class="wb-callout-text"><strong id="shell-title-hidden">Cost above list price</strong><span id="shell-sub-hidden">Fees above the advertised price</span></div></div>
        </div>
      </div>
    </div>
    <div class="wb-result-col" id="shell-result">
      <div class="wb-selected-product" id="shell-product">Year-1 total</div>
      <div class="wb-big-total"><span id="shell-big">$0</span> <span class="wb-per-year" id="shell-per">/ year</span></div>
      <details class="math-drawer" id="shell-calc">
        <summary>Show calculation</summary>
        <div class="math-drawer-body" id="shell-math"></div>
      </details>
      <p class="wb-budget-quote" id="shell-quote">True Year-1 cost</p>
      <p class="wb-budget-subnote" id="shell-sub">Matches advertised price ($0 hidden fees).</p>
      <div class="wb-best-option" id="shell-best"></div>
      <div class="cta-stack">
        <a id="shell-cta" class="btn-cta wb-primary-cta" href="{cta_href}"{cta_attrs}>{cta_label} &rarr;</a>
      </div>
    </div>
  </div>
</section>
</div>
<section class="verdict-section" aria-label="Sticker price and hidden cost gap">
  <div class="summary-strip" id="shell-summary">
    <div class="summary-card result-card">
      <div class="summary-label">Sticker Price</div>
      <div class="summary-metric" id="shell-sticker">$0</div>
      <div class="summary-scenario" id="shell-sticker-note">Advertised price</div>
    </div>
    <div class="summary-card result-card card-hidden">
      <div class="summary-label">Cost above list price</div>
      <div class="summary-metric" id="shell-gap">$0</div>
      <div class="summary-scenario">Above the advertised price</div>
    </div>
  </div>
</section>
"""

def _match_tag(html, start, open_token, close_token):
    """Return the index just after the element that starts at `start`."""
    depth = 0
    i = start
    open_len = len(open_token)
    close_len = len(close_token)
    while i < len(html):
        next_open = html.find(open_token, i)
        next_close = html.find(close_token, i)
        if next_close < 0:
            raise ValueError("unclosed " + open_token)
        if next_open != -1 and next_open < next_close:
            depth += 1
            i = next_open + open_len
        else:
            depth -= 1
            i = next_close + close_len
            if depth == 0:
                return i
    raise ValueError("unclosed " + open_token)


_SHELL_RESULT = """
    <div class="wb-result-col" id="shell-result">
      <div class="wb-selected-product" id="shell-product">Year-1 total</div>
      <div class="wb-big-total"><span id="shell-big">$0</span> <span class="wb-per-year" id="shell-per">/ year</span></div>
      <details class="math-drawer" id="shell-calc">
        <summary>Show calculation</summary>
        <div class="math-drawer-body" id="shell-math"></div>
      </details>
      <p class="wb-budget-quote" id="shell-quote">True Year-1 cost</p>
      <p class="wb-budget-subnote" id="shell-sub">Matches advertised price ($0 hidden fees).</p>
      <div class="wb-best-option" id="shell-best"></div>
      <div class="cta-stack">
        <a id="shell-cta" class="btn-cta wb-primary-cta" href="#comparison" data-track="vendor-cta" data-vendor="saasbill" data-cta-location="workbench">See pricing &rarr;</a>
      </div>
    </div>
"""

_SHELL_SUMMARY = """
<section class="verdict-section" aria-label="Sticker price and hidden cost gap">
  <div class="summary-strip" id="shell-summary">
    <div class="summary-card result-card">
      <div class="summary-label">Sticker Price</div>
      <div class="summary-metric" id="shell-sticker">$0</div>
      <div class="summary-scenario" id="shell-sticker-note">Advertised price</div>
    </div>
    <div class="summary-card result-card card-hidden">
      <div class="summary-label">Cost above list price</div>
      <div class="summary-metric" id="shell-gap">$0</div>
      <div class="summary-scenario">Above the advertised price</div>
    </div>
  </div>
</section>
"""


def wrap_calculator_shell(html, controls_title="Your numbers", chart_title="Year-1 cost", extra_cta_html=""):
    """Put a legacy calc-box on the shared workbench. Pages that already use it are left in place, aside from the wrapping hero."""
    html = html.replace(
        '<section class="hero">',
        '<section class="hero editorial-hero editorial-hero-wrap">',
        1,
    )
    if 'id="shell-result"' in html or "editorial-workbench" in html:
        return html
    search_from = 0
    while True:
        start = html.find('<section class="calc-box', search_from)
        if start < 0:
            return html
        tag_end = html.find(">", start)
        section_end = _match_tag(html, start, "<section", "</section>")
        inner = html[tag_end + 1:section_end - len("</section>")]
        if 'type="range"' not in inner and "type='range'" not in inner:
            search_from = section_end
            continue
        grid = inner.find('<div class="calc-grid')
        if grid < 0:
            search_from = section_end
            continue
        grid_end = _match_tag(inner, grid, "<div", "</div>")
        controls = inner[grid:grid_end]
        rest = inner[:grid] + inner[grid_end:]
        open_tag = html[start:tag_end + 1].replace(
            'class="calc-box',
            'class="calc-box editorial-workbench',
            1,
        )
        result = _SHELL_RESULT
        if extra_cta_html:
            result = result.replace(
                "See pricing &rarr;</a>\n      </div>",
                "See pricing &rarr;</a>\n        " + extra_cta_html + "\n      </div>",
                1,
            )
        wrapped = (
            '<div class="unified-inspector-tray">\n'
            + open_tag
            + '\n<div class="workbench-grid workbench-grid-wide">\n'
            + '<div class="wb-col-controls"><div class="wb-col-title">'
            + controls_title
            + '</div><div class="wb-controls-stack">\n'
            + controls
            + '\n</div></div>\n'
            + '<div class="wb-col-chart"><div class="wb-col-title">'
            + chart_title
            + '</div>\n'
            + rest
            + '\n</div>\n'
            + result
            + '\n</div>\n</section>\n</div>\n'
            + _SHELL_SUMMARY
        )
        html = html[:start] + wrapped + html[section_end:]
        return html
    return html


AI_ACT_LINKS = [
    ("ai-act/index.html", "AI Act Article 50", "Who must label AI content, the two dates, and where to start."),
    ("ai-act/article-50-deployer-checklist/index.html", "Article 50 deployer checklist", "What you must disclose, the exceptions, and the dates."),
    ("ai-act/deepfake-labelling-patterns/index.html", "Deepfake labelling patterns", "Where to put the EU AI icon on images, video, audio and text."),
    ("ai-act/c2pa-watermarking-tools-compared/index.html", "C2PA and watermarking tools", "What each marking tool does. Published prices only."),
    ("ai-act/etsi-ts-104-275-explained/index.html", "ETSI TS 104 275 explained", "The deepfake-prevention spec for AI developers, in plain English."),
]


# Every sitemap URL except the homepage, in the order shown on the homepage.
CRAWL_DIRECTORY = [
    ("CRM &amp; Sales", [
        ("pricing/hubspot-true-cost-and-onboarding-fees/index.html", "What HubSpot costs in Year 1"),
        ("hubspot-onboarding-fee-calculator/index.html", "HubSpot onboarding fee calculator"),
        ("faq/does-hubspot-charge-onboarding-fees-2026/index.html", "Does HubSpot charge onboarding fees in 2026?"),
        ("compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html", "Close CRM vs HubSpot Sales Hub for 5 to 20 reps"),
        ("compare/close-vs-pipedrive-year-1-cost-calculator/index.html", "Close vs Pipedrive Year-1 cost"),
        ("pricing/pipedrive-true-year-1-cost-calculator/index.html", "Pipedrive true Year-1 cost"),
        ("compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/index.html", "Pipedrive vs HubSpot Sales Hub Year-1 cost"),
        ("compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/index.html", "Pipedrive vs Salesforce Year-1 cost"),
        ("pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html", "Gong platform fee and seat calculator"),
        ("exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html", "ZoomInfo 60-day auto-renewal notice"),
        ("pricing/apollo-vs-zoominfo-vs-sales-navigator-year-1-cost/index.html", "Apollo vs ZoomInfo vs Sales Navigator"),
        ("compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html", "monday CRM seat minimums"),
    ]),
    ("Helpdesk &amp; AI Support", [
        ("intercom-fin-cost-calculator/index.html", "Intercom Fin AI cost calculator"),
        ("intercom-vs-freshdesk-cost-comparison/index.html", "Intercom vs Freshdesk cost comparison"),
        ("intercom-vs-zendesk-cost-comparison/index.html", "Intercom vs Zendesk cost comparison"),
        ("exit/intercom-to-freshdesk-ticket-and-help-center-migration/index.html", "Migrate off Intercom without losing ticket history"),
        ("zendesk-ai-cost-calculator/index.html", "Zendesk AI cost calculator"),
        ("zendesk-vs-freshdesk-cost-comparison/index.html", "Zendesk vs Freshdesk cost comparison"),
        ("pricing/intercom-fin-ai-resolution-cost-calculator/index.html", "Intercom Fin cost per AI resolution"),
        ("pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html", "Zendesk automated resolution cost"),
        ("faq/intercom-fin-ai-cost-calculator/index.html", "How much does Intercom Fin cost per resolution?"),
    ]),
    ("Payment Processors", [
        ("pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html", "Stripe Billing 0.7% recurring revenue tax"),
        ("pricing/stripe-micro-subscription-fixed-fee-calculator/index.html", "Stripe fees on a $1 subscription"),
        ("pricing/stripe-uk-vs-square-card-fees-year-1-calculator/index.html", "Stripe UK vs Square Year-1 card fees"),
        ("faq/stripe-vs-paddle-true-cost/index.html", "Stripe vs Paddle vs Whop true cost"),
        ("compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html", "Gumroad vs Whop vs Lemon Squeezy take rate"),
        ("exit/lemon-squeezy-shutdown-migration-year-1-cost/index.html", "Lemon Squeezy shutdown Year-1 cost"),
        ("exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html", "Stripe, Shopify and Paddle frozen funds"),
        ("chargeback-fee-and-recovery-calculator/index.html", "Stripe, Shopify and Paddle chargeback cost"),
        ("pricing/chargeflow-vs-stripe-smart-disputes-year-1-cost/index.html", "Chargeflow vs Stripe Smart Disputes"),
        ("pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost/index.html", "HubSpot payments vs Stripe"),
        ("exit/shopify-payments-chargeback-threshold-and-reserve-appeal/index.html", "Shopify Payments reserve and dispute threshold"),
        ("pricing/stripe-radar-and-dispute-fee-calculator-2026/index.html", "Stripe dispute and Radar cost"),
        ("exit/paypal-180-day-permanent-limitation-fund-recovery/index.html", "PayPal 180-day hold and reserve cost"),
    ]),
    ("Compliance, HIPAA &amp; SOC 2", [
        ("compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html", "Typeform vs Jotform response caps and HIPAA"),
        ("guides/jotform-wix-app-setup-and-pricing-guide/index.html", "Jotform on Wix setup and pricing"),
        ("pricing/jotform-pricing-tier-calculator/index.html", "Jotform pricing tier calculator"),
        ("pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html", "DocuSign envelope allowance calculator"),
        ("pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/index.html", "PandaDoc vs DocuSign vs Jotform Sign"),
        ("pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html", "Jotform team Year-1 cost"),
        ("compliance/hipaa-baa-and-soc2-pricing-tiers/index.html", "HIPAA BAA and SOC 2 pricing tiers"),
        ("compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html", "Google Workspace vs Microsoft 365 HIPAA BAA"),
        ("compliance/okta-vs-workos-vs-1password-sso-tax-calculator/index.html", "SSO tax calculator"),
        ("compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/index.html", "SOC 2 cost: Vanta, Drata, Comp AI"),
        ("compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/index.html", "Deel vs Rippling EOR cost"),
        ("compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/index.html", "AI voice HIPAA BAA matrix"),
    ]),
    ("AI Act", [
        ("ai-act/index.html", "AI Act Article 50"),
        ("ai-act/article-50-deployer-checklist/index.html", "Article 50 deployer checklist"),
        ("ai-act/deepfake-labelling-patterns/index.html", "Deepfake labelling patterns"),
        ("ai-act/c2pa-watermarking-tools-compared/index.html", "C2PA and watermarking tools"),
        ("ai-act/etsi-ts-104-275-explained/index.html", "ETSI TS 104 275 explained"),
    ]),
]


def render_site_directory(prefix):
    blocks = []
    for category, items in CRAWL_DIRECTORY:
        links = []
        for rel, label in items:
            href = prefix + rel.replace("index.html", "")
            links.append(f'<li><a href="{href}">{label}</a></li>')
        blocks.append(
            f"<h3>{category}</h3>\n      <ul class=\"key-list\">\n        "
            + "\n        ".join(links)
            + "\n      </ul>"
        )
    body = "\n      ".join(blocks)
    return f"""
    <section id="site-directory" class="editorial-below-section" aria-labelledby="site-directory-heading">
      <h2 id="site-directory-heading">Every calculator and guide</h2>
      <p class="gap-subhead">Each calculator and guide on this site, grouped by topic.</p>
      {body}
    </section>
    """


def render_related_links(rel_path, prefix):
    if rel_path == "index.html":
        return render_site_directory(prefix)
    if rel_path.startswith("ai-act/"):
        cards = []
        for target_rel, label, summary in AI_ACT_LINKS:
            if target_rel == rel_path:
                continue
            href = prefix + target_rel.replace("index.html", "")
            cards.append(
                """
        <div class="card" style="padding:14px 16px;">
          <h3 style="margin:0 0 6px; font-size:0.98rem;"><a href="%s" data-track="internal-audit">%s &rarr;</a></h3>
          <p style="margin:0; font-size:0.84rem; color:var(--muted);">%s</p>
        </div>"""
                % (href, label, summary)
            )
        return """
    <section aria-labelledby="related-ai-act-heading" style="margin-top:36px; padding-top:24px; border-top:1px solid var(--border);">
      <h2 id="related-ai-act-heading" style="font-size:1.2rem; margin-top:0;">Related AI Act guides</h2>
      <div class="related-calc-grid">
        %s
      </div>
    </section>
    """ % "".join(cards)
    all_links = [
        ("index.html", "Year-1 SaaS True-Cost Directory", "Compare 20+ B2B tools across CRM, Helpdesk AI, Payments, and Compliance."),
        ("pricing/hubspot-true-cost-and-onboarding-fees/index.html", "HubSpot True Cost &amp; Onboarding", "What HubSpot costs in Year 1 once mandatory onboarding is included."),
        ("compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html", "Close CRM vs. HubSpot Sales Hub", "True Year-1 cost for 5 to 20 reps, including HubSpot onboarding."),
        ("compare/close-vs-pipedrive-year-1-cost-calculator/index.html", "Close vs. Pipedrive Year-1 Cost (Calling Included)", "Seats, call minutes, and the dialer Pipedrive needs, for your team."),
        ("compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/index.html", "Pipedrive vs Salesforce Year-1 cost", "Starter, Pro, Growth, and Premium annual list prices. Implementation stays unknown."),
        ("pricing/pipedrive-true-year-1-cost-calculator/index.html", "Pipedrive True Year-1 Cost", "Annual seats and add-ons. Unpublished price bases stay a floor, not $0."),
        ("compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/index.html", "Pipedrive vs. HubSpot Sales Hub Year-1 Cost", "Same seats, Pipedrive add-ons, and HubSpot onboarding."),
        ("pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html", "Gong.io $5,000 Platform Fee &amp; Seat Calculator", "Platform fee plus per-seat licenses versus Close CRM."),
        ("compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html", "monday CRM 3/5/10-Seat Bucket Calculator", "Where fixed seat buckets cost more than one seat at a time."),
        ("intercom-fin-cost-calculator/index.html", "Intercom Fin AI Cost Calculator", "Year-1 price at $0.99 per resolution versus Freshdesk and Zendesk."),
        ("intercom-vs-freshdesk-cost-comparison/index.html", "Intercom vs. Freshdesk Cost Comparison", "Real Year-1 price and AI fees for the same team."),
        ("exit/intercom-to-freshdesk-ticket-and-help-center-migration/index.html", "Intercom to Freshdesk migration Year-1", "Fin outcomes versus Freddy sessions, plus a one-time record migration quote."),
        ("intercom-vs-zendesk-cost-comparison/index.html", "Intercom vs. Zendesk Cost Comparison", "Real Year-1 price and per-resolution overage."),
        ("pricing/intercom-fin-ai-resolution-cost-calculator/index.html", "Intercom Fin cost per AI resolution", "Year-1 price at $0.99 per AI resolution."),
        ("zendesk-ai-cost-calculator/index.html", "Zendesk AI Cost Calculator", "Suite seats plus the per-resolution add-on versus Freshdesk and Intercom."),
        ("zendesk-vs-freshdesk-cost-comparison/index.html", "Zendesk vs. Freshdesk Cost Comparison", "Year-1 seat prices for every published plan, plus AI usage."),
        ("hubspot-onboarding-fee-calculator/index.html", "HubSpot Onboarding Fee Calculator", "Mandatory setup from $1,500 to $7,000 plus the Year-1 license."),
        ("pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html", "Zendesk automated resolution cost", "Year-1 total with the seat add-on and the per-resolution cost."),
        ("pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html", "Stripe Billing 0.7% Fee, Tax &amp; Chargeback Calculator", "Recurring revenue tax, Stripe Tax, and subscription chargebacks versus Whop and Paddle."),
        ("pricing/stripe-micro-subscription-fixed-fee-calculator/index.html", "Stripe fees on a $1 subscription", "Fixed card fee on a $1 to $10 monthly plan, versus yearly billing and ACH."),
        ("pricing/stripe-uk-vs-square-card-fees-year-1-calculator/index.html", "Stripe UK vs Square Year-1 card fees", "Year-1 Stripe UK and Square UK card fees for online and in-person sales."),
        ("compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html", "Gumroad vs. Whop vs. Lemon Squeezy Take-Rate &amp; Chargeback Calculator", "10%, 2.7%, and 5% take rates plus dispute fees."),
        ("exit/lemon-squeezy-shutdown-migration-year-1-cost/index.html", "Lemon Squeezy shutdown Year-1 cost", "Fees through 31 Mar 2027, then Stripe Managed Payments, Paddle, Polar, Creem, or Whop."),
        ("exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html", "Stripe, Shopify &amp; Paddle Frozen Funds &amp; Reserve Calculator", "25% rolling reserves, payout holds, and the chargeback rate that triggers a freeze."),
        ("chargeback-fee-and-recovery-calculator/index.html", "Stripe, Shopify &amp; Paddle Chargeback Cost Calculator", "Dispute fees, manual prep, and automated recovery."),
        ("exit/paypal-180-day-permanent-limitation-fund-recovery/index.html", "PayPal 180-Day Hold &amp; Reserve Cost Calculator", "Held cashflow, dispute fees, and a failover rail."),
        ("exit/shopify-payments-chargeback-threshold-and-reserve-appeal/index.html", "Shopify Payments Reserve &amp; Dispute Threshold Calculator", "US card rate, $15 dispute fee, and the published reserve and network thresholds."),
        ("pricing/stripe-radar-and-dispute-fee-calculator-2026/index.html", "Stripe dispute and Radar cost", "Dispute fees, lost order value, Smart Disputes, and Radar starting prices."),
        ("exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html", "ZoomInfo 60-Day Auto-Renewal Notice", "The 60-day window and what the extension costs."),
        ("pricing/apollo-vs-zoominfo-vs-sales-navigator-year-1-cost/index.html", "Apollo vs ZoomInfo vs Sales Navigator", "Year-1 seats, email and phone credits, and ZoomInfo package pricing."),
        ("compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html", "Typeform vs. Jotform Response &amp; HIPAA Calculator", "Response caps and which plan can sign a HIPAA BAA."),
        ("guides/jotform-wix-app-setup-and-pricing-guide/index.html", "Jotform Wix App Setup &amp; Pricing Guide", "How to embed a B2B quote form on Wix, plus tier pricing."),
        ("pricing/jotform-pricing-tier-calculator/index.html", "Jotform 2026 Pricing Tier Calculator", "Starter, Bronze, Silver, and Gold Year-1 cost."),
        ("pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html", "DocuSign 100-Envelope Cap &amp; Overage Calculator", "The 100-envelope allowance versus Jotform Sign and PandaDoc."),
        ("pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/index.html", "PandaDoc vs DocuSign vs Jotform Sign", "Year-1 list price for seats, sent envelopes, and signed documents."),
        ("pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html", "Jotform team Year-1 cost", "Separate single-user plans versus an Enterprise quote."),
        ("compliance/hipaa-baa-and-soc2-pricing-tiers/index.html", "HIPAA BAA &amp; SOC 2 Pricing Tiers", "Which plan can sign a BAA, and what the CPA audit adds."),
        ("compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html", "Google Workspace vs. Microsoft 365 HIPAA BAA", "Minimum editions that sign a BAA, plus form intake rules."),
        ("compliance/okta-vs-workos-vs-1password-sso-tax-calculator/index.html", "SSO tax calculator", "What apps charge to turn on SAML, plus Okta, WorkOS, and 1Password as separate bills."),
        ("compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/index.html", "SOC 2 cost calculator", "AWS list prices for Vanta and Drata, plus the separate CPA auditor fee."),
        ("compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/index.html", "Deel vs Rippling EOR cost", "Deel's starting EOR fee, the refundable deposit, and Rippling's unpublished price."),
        ("compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/index.html", "AI voice HIPAA BAA matrix", "Which plan lists a BAA, and which Year-1 prices are still unknown."),
        ("faq/does-hubspot-charge-onboarding-fees-2026/index.html", "Does HubSpot Charge Onboarding Fees in 2026?", "The fee schedule, waivers, and $0-onboarding alternatives."),
        ("faq/intercom-fin-ai-cost-calculator/index.html", "How much does Intercom Fin cost per resolution?", "What $0.99 per resolution adds on top of the seat price."),
        ("faq/stripe-vs-paddle-true-cost/index.html", "Stripe vs. Paddle vs. Whop True Cost &amp; Chargeback Calculator", "Processing, billing, tax, and dispute cost side by side."),
        ("pricing/chargeflow-vs-stripe-smart-disputes-year-1-cost/index.html", "Chargeflow vs Stripe Smart Disputes", "Compare a manual response, Smart Disputes, and Chargeflow."),
        ("pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost/index.html", "HubSpot payments vs connecting Stripe", "HubSpot payments fees versus Stripe connected to HubSpot."),
    ]
    by_rel = {rel: (label, summary) for rel, label, summary in all_links}
    chargeback_rel = "chargeback-fee-and-recovery-calculator/index.html"
    payment_rels = {
        chargeback_rel,
        "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
        "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        "faq/stripe-vs-paddle-true-cost/index.html",
        "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
        "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html",
        "exit/shopify-payments-chargeback-threshold-and-reserve-appeal/index.html",
        "pricing/stripe-radar-and-dispute-fee-calculator-2026/index.html",
    }
    shopify_reserve_rel = "exit/shopify-payments-chargeback-threshold-and-reserve-appeal/index.html"
    radar_rel = "pricing/stripe-radar-and-dispute-fee-calculator-2026/index.html"
    smart_rel = "pricing/chargeflow-vs-stripe-smart-disputes-year-1-cost/index.html"
    hub_rel = "pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost/index.html"
    sign_rel = "pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/index.html"
    apollo_rel = "pricing/apollo-vs-zoominfo-vs-sales-navigator-year-1-cost/index.html"
    jotform_team_rel = "pricing/jotform-multi-user-vs-enterprise-year-1-cost/index.html"
    jotform_tier_rel = "pricing/jotform-pricing-tier-calculator/index.html"
    # CRM pages show each other first. The Close vs Pipedrive page leads with
    # the seat-bucket and Close vs HubSpot pages, then HubSpot and Gong.
    close_pipedrive_rel = "compare/close-vs-pipedrive-year-1-cost-calculator/index.html"
    pipedrive_year1_rel = "pricing/pipedrive-true-year-1-cost-calculator/index.html"
    pipedrive_hubspot_rel = "compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/index.html"
    salesforce_rel = "compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/index.html"
    crm_order = [
        close_pipedrive_rel,
        pipedrive_year1_rel,
        pipedrive_hubspot_rel,
        "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
        "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
        "pricing/hubspot-true-cost-and-onboarding-fees/index.html",
        "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html",
        "hubspot-onboarding-fee-calculator/index.html",
        "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
        salesforce_rel,
    ]
    pipedrive_cluster = [
        close_pipedrive_rel,
        "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
        salesforce_rel,
    ]
    # Salesforce keeps the three Pipedrive siblings from the search pre-render, in that order.
    if rel_path == salesforce_rel:
        preferred = [
            pipedrive_hubspot_rel,
            close_pipedrive_rel,
            pipedrive_year1_rel,
        ]
    elif rel_path in pipedrive_cluster:
        preferred = [rel for rel in pipedrive_cluster if rel != rel_path] + [
            rel for rel in crm_order if rel != rel_path and rel not in pipedrive_cluster
        ]
    elif rel_path in crm_order:
        preferred = [rel for rel in crm_order if rel != rel_path]
    elif rel_path == chargeback_rel:
        preferred = [
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            smart_rel,
        ]
    elif rel_path == shopify_reserve_rel:
        preferred = [
            chargeback_rel,
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            smart_rel,
        ]
    elif rel_path == "compliance/okta-vs-workos-vs-1password-sso-tax-calculator/index.html":
        preferred = [
            "compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/index.html",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
            "compliance/google-workspace-vs-microsoft-365-hipaa-baa-tiers/index.html",
        ]
    elif rel_path == "compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/index.html":
        preferred = [
            "compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/index.html",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
            "compliance/okta-vs-workos-vs-1password-sso-tax-calculator/index.html",
        ]
    elif rel_path == "compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/index.html":
        preferred = [
            "compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/index.html",
            "compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/index.html",
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
        ]
    elif rel_path == "compliance/ai-voice-and-transcription-hipaa-baa-matrix-2026/index.html":
        preferred = [
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
            "compliance/vanta-vs-drata-vs-comp-ai-soc2-negotiation-benchmarks/index.html",
            "compare/deel-vs-rippling-eor-hidden-fx-and-offboarding-fees/index.html",
        ]
    elif rel_path == smart_rel:
        preferred = [
            chargeback_rel,
            radar_rel,
            shopify_reserve_rel,
            hub_rel,
        ]
    elif rel_path == hub_rel:
        preferred = [
            radar_rel,
            smart_rel,
            chargeback_rel,
        ]
    elif rel_path == sign_rel:
        preferred = [
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
            "pricing/jotform-pricing-tier-calculator/index.html",
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
        ]
    elif rel_path == apollo_rel:
        preferred = [
            "exit/zoominfo-60-day-auto-renewal-notice-and-cancellation/index.html",
            "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
            "compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/index.html",
        ]
    elif rel_path == jotform_team_rel:
        preferred = [
            "pricing/jotform-pricing-tier-calculator/index.html",
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
            sign_rel,
            "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
        ]
    elif rel_path == jotform_tier_rel:
        preferred = [
            "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
            sign_rel,
            "guides/jotform-wix-app-setup-and-pricing-guide/index.html",
        ]
    elif rel_path == "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html":
        preferred = [
            jotform_tier_rel,
            jotform_team_rel,
            sign_rel,
        ]
    elif rel_path == "pricing/stripe-uk-vs-square-card-fees-year-1-calculator/index.html":
        preferred = [
            "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "pricing/hubspot-payments-vs-stripe-platform-fee-year-1-cost/index.html",
        ]
    elif rel_path == "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html":
        preferred = [
            "faq/stripe-vs-paddle-true-cost/index.html",
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        ]
    elif rel_path == "exit/lemon-squeezy-shutdown-migration-year-1-cost/index.html":
        preferred = [
            "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        ]
    elif rel_path == radar_rel:
        preferred = [
            chargeback_rel,
            shopify_reserve_rel,
            "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
            smart_rel,
        ]
    elif rel_path in payment_rels:
        preferred = [chargeback_rel] + [rel for rel, _, _ in all_links if rel in payment_rels and rel != chargeback_rel and rel != shopify_reserve_rel]
    elif rel_path in {
        "intercom-fin-cost-calculator/index.html",
        "pricing/intercom-fin-ai-resolution-cost-calculator/index.html",
        "faq/intercom-fin-ai-cost-calculator/index.html",
        "intercom-vs-freshdesk-cost-comparison/index.html",
        "intercom-vs-zendesk-cost-comparison/index.html",
        "zendesk-ai-cost-calculator/index.html",
        "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
        "zendesk-vs-freshdesk-cost-comparison/index.html",
        "exit/intercom-to-freshdesk-ticket-and-help-center-migration/index.html",
    }:
        helpdesk_order = [
            "intercom-fin-cost-calculator/index.html",
            "zendesk-ai-cost-calculator/index.html",
            "intercom-vs-freshdesk-cost-comparison/index.html",
            "intercom-vs-zendesk-cost-comparison/index.html",
            "zendesk-vs-freshdesk-cost-comparison/index.html",
        ]
        helpdesk_same = {
            "intercom-fin-cost-calculator/index.html": {
                "intercom-fin-cost-calculator/index.html",
                "pricing/intercom-fin-ai-resolution-cost-calculator/index.html",
                "faq/intercom-fin-ai-cost-calculator/index.html",
            },
            "zendesk-ai-cost-calculator/index.html": {
                "zendesk-ai-cost-calculator/index.html",
                "pricing/zendesk-ai-resolution-and-automated-outcome-cost/index.html",
            },
        }
        skip = {rel_path}
        for group in helpdesk_same.values():
            if rel_path in group:
                skip = set(group)
        preferred = [rel for rel in helpdesk_order if rel not in skip]
    else:
        preferred = [rel for rel, _, _ in all_links]
    cards = []
    for target_rel in preferred:
        if target_rel == rel_path or target_rel not in by_rel:
            continue
        label, summary = by_rel[target_rel]
        href = prefix + target_rel.replace("index.html", "")
        cards.append(f"""
        <div class="card" style="padding:14px 16px;">
          <h3 style="margin:0 0 6px; font-size:0.98rem;"><a href="{href}" data-track="internal-audit">{label} &rarr;</a></h3>
          <p style="margin:0; font-size:0.84rem; color:var(--muted);">{summary}</p>
        </div>""")
        card_limit = 4 if (smart_rel in preferred or rel_path == jotform_team_rel) else 3
        if len(cards) >= card_limit:
            break
    directory_links = [
        f'<a href="{prefix}index.html#site-directory" data-track="internal-audit">Every calculator and guide &rarr;</a>'
    ]
    for target_rel, label, _ in all_links:
        href = prefix + target_rel.replace("index.html", "")
        directory_links.append(f'<a href="{href}" data-track="internal-audit">{label} &rarr;</a>')
    return f"""
    <section aria-labelledby="related-calculators-heading" style="margin-top:36px; padding-top:24px; border-top:1px solid var(--border);">
      <h2 id="related-calculators-heading" style="font-size:1.2rem; margin-top:0;">Related calculators</h2>
      <div class="related-calc-grid">
        {''.join(cards)}
      </div>
      <details class="footer-directory-details">
        <summary>Browse all calculators and guides</summary>
        <div class="footer-directory-links">
          {''.join(directory_links)}
        </div>
      </details>
    </section>
    """

# Pricing-context pages send the cluster button to /go/jotform-pricing.
# HIPAA and Gold pages send it to /go/jotform. Same split as the existing
# calculator buttons: Gold, and a result while HIPAA is selected, stay on
# /go/jotform.
JOTFORM_COST_PAGES = (
    ("/pricing/jotform-pricing-tier-calculator/", "Jotform pricing tiers calculator", "/go/jotform-pricing"),
    ("/pricing/jotform-multi-user-vs-enterprise-year-1-cost/", "Jotform Enterprise vs multi-user Year-1 cost", "/go/jotform"),
    ("/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/", "Typeform vs Jotform HIPAA cost", "/go/jotform"),
    ("/pricing/pandadoc-vs-docusign-vs-jotform-sign-year-1-cost/", "PandaDoc vs DocuSign vs Jotform Sign", "/go/jotform-pricing"),
    ("/guides/jotform-wix-app-setup-and-pricing-guide/", "Jotform Wix app pricing", "/go/jotform-pricing"),
)


def render_jotform_cost_pages(canonical_path):
    """The other four Jotform cost pages, plus one neutral partner button."""
    current = canonical_path if str(canonical_path).endswith("/") else canonical_path + "/"
    go = None
    items = []
    for href, anchor, partner in JOTFORM_COST_PAGES:
        if href == current:
            go = partner
            continue
        items.append('<li><a href="%s" data-track="internal-audit">%s</a></li>' % (href, anchor))
    if go is None or len(items) != 4:
        raise ValueError("Jotform cluster is missing " + str(canonical_path))
    return """
<section id="related-jotform-cost-pages" aria-labelledby="related-jotform-cost-pages-heading">
  <h2 id="related-jotform-cost-pages-heading">Related Jotform cost pages</h2>
  <ul class="key-list">
    %s
  </ul>
  <div class="cta-stack">
    <a class="btn-cta" href="%s" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="jotform" data-cta-location="related-jotform">See Jotform pricing &rarr;</a>
  </div>
</section>
""" % ("\n    ".join(items), go)


# One partner button per page. The label stays the existing vendor CTA.
PIPEDRIVE_CLOSE_COST_PAGES = (
    ("/compare/pipedrive-vs-salesforce-starter-and-pro-suite-cost/", "Pipedrive vs Salesforce Year-1 cost", "/go/pipedrive", "See Pipedrive pricing", "pipedrive"),
    ("/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/", "monday CRM vs Pipedrive seat minimums", "/go/pipedrive", "See Pipedrive pricing", "pipedrive"),
    ("/compare/close-vs-pipedrive-year-1-cost-calculator/", "Close vs Pipedrive Year-1 cost with calling", "/go/close", "View Close pricing", "close-crm"),
    ("/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/", "Close CRM vs HubSpot Sales Hub for 5 to 20 reps", "/go/close", "View Close pricing", "close-crm"),
    ("/compare/pipedrive-vs-hubspot-sales-hub-year-1-cost/", "Pipedrive vs HubSpot Sales Hub Year-1 cost", "/go/pipedrive", "See Pipedrive pricing", "pipedrive"),
)

# Confirmed on Lemon Squeezy's 16 Nov 2026 announcement:
# https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy
# The migration docs list the same dates:
# https://docs.lemonsqueezy.com/migration
LEMON_SQUEEZY_WINDDOWN_NOTE = (
    '<p class="src-cluster">Lemon Squeezy closed new store sign-ups on 16 Nov 2026 and stops processing payments on 31 Mar 2027. '
    '<a class="src-link" href="https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy" target="_blank" rel="noopener">Lemon Squeezy announcement</a> '
    '<span class="src-date">Accessed 2 Dec 2026.</span></p>'
)


def render_pipedrive_close_cost_pages(canonical_path):
    """The other four Pipedrive and Close cost pages, plus one partner button."""
    current = canonical_path if str(canonical_path).endswith("/") else canonical_path + "/"
    go = None
    label = None
    vendor = None
    items = []
    for href, anchor, partner, button, data_vendor in PIPEDRIVE_CLOSE_COST_PAGES:
        if href == current:
            go = partner
            label = button
            vendor = data_vendor
            continue
        items.append('<li><a href="%s" data-track="internal-audit">%s</a></li>' % (href, anchor))
    if go is None or label is None or len(items) != 4:
        raise ValueError("Pipedrive and Close cluster is missing " + str(canonical_path))
    return """
<section id="related-pipedrive-close-cost-pages" aria-labelledby="related-pipedrive-close-cost-pages-heading">
  <h2 id="related-pipedrive-close-cost-pages-heading">Related Pipedrive and Close cost pages</h2>
  <ul class="key-list">
    %s
  </ul>
  <div class="cta-stack">
    <a class="btn-cta" href="%s" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="%s" data-cta-location="related-pipedrive-close">%s &rarr;</a>
  </div>
</section>
""" % ("\n    ".join(items), go, vendor, label)


def render_page(rel_path, title, description, canonical_path, body_html, faqs=None, extra_schema=None, published_date=None, show_affiliate_note=True, modified_datetime=None):
    iso_date, iso_datetime, human_date = get_freshness_timestamps()
    if modified_datetime:
        iso_datetime = modified_datetime
        iso_date = modified_datetime[:10]
        human_date = datetime.fromisoformat(modified_datetime).strftime("%b %d, %Y")
    pub_date = published_date or iso_date
    full_title = title if ("saasbill" in title.lower()) else f"{title} – saasbill.io"

    faq_html = ""
    graph = [
        {
            "@type": "TechArticle",
            "@id": f"{SITE_ORIGIN}{canonical_path}#article",
            "headline": full_title,
            "description": description,
            "datePublished": pub_date,
            "dateModified": iso_datetime,
            "author": {
                "@type": "Organization",
                "name": "SaaSBill Editorial",
                "url": f"{SITE_ORIGIN}/"
            },
            "publisher": {
                "@type": "Organization",
                "name": "SaaSBill",
                "url": f"{SITE_ORIGIN}/"
            },
            "mainEntityOfPage": {
                "@type": "WebPage",
                "@id": f"{SITE_ORIGIN}{canonical_path}"
            }
        },
        {
            "@type": "WebPage",
            "@id": f"{SITE_ORIGIN}{canonical_path}",
            "url": f"{SITE_ORIGIN}{canonical_path}",
            "name": full_title,
            "description": description,
            "inLanguage": "en-US",
            "datePublished": pub_date,
            "dateModified": iso_datetime,
            "lastReviewed": iso_date,
            "reviewedBy": {
                "@type": "Organization",
                "name": "SaaSBill Editorial"
            }
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "SaaSBill",
                    "item": f"{SITE_ORIGIN}/"
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": title,
                    "item": f"{SITE_ORIGIN}{canonical_path}"
                }
            ]
        }
    ]

    if extra_schema:
        extra_copy = dict(extra_schema)
        extra_copy["dateModified"] = iso_datetime
        extra_copy.setdefault("datePublished", pub_date)
        extra_copy.setdefault("temporalCoverage", "2026")
        graph.append(extra_copy)

    if faqs:
        faq_entities = []
        faq_items_html = []
        for q, a in faqs:
            faq_entities.append({
                "@type": "Question",
                "name": q,
                "dateCreated": pub_date,
                "dateModified": iso_datetime,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": a,
                    "dateCreated": pub_date,
                    "dateModified": iso_datetime
                }
            })
            faq_items_html.append(f"""
            <div class="faq-item" itemscope itemprop="mainEntity" itemtype="https://schema.org/Question">
              <h3 itemprop="name">{q}</h3>
              <div itemscope itemprop="acceptedAnswer" itemtype="https://schema.org/Answer">
                <p itemprop="text">{a}</p>
              </div>
            </div>
            """)
        graph.append({
            "@type": "FAQPage",
            "@id": f"{SITE_ORIGIN}{canonical_path}#faq",
            "datePublished": pub_date,
            "dateModified": iso_datetime,
            "mainEntity": faq_entities
        })
        faq_html = f"""
        <section aria-labelledby="faq-heading">
          <h2 id="faq-heading">Common questions</h2>
          <div class="faq-list">
            {''.join(faq_items_html)}
          </div>
        </section>
        """

    schema_obj = {
        "@context": "https://schema.org",
        "@graph": graph
    }
    schema_block = f'<script type="application/ld+json">{json.dumps(schema_obj)}</script>'

    depth = len([p for p in rel_path.split("/") if p]) - 1
    prefix = "../" * depth if depth > 0 else "./"
    related_html = render_related_links(rel_path, prefix)

    byline_bar = f'<span class="byline-bar">Updated <time datetime="{iso_date}" itemprop="dateModified">{human_date}</time></span>'
    if show_affiliate_note:
        affiliate_note = f'<a class="footer-disclosure" href="{prefix}index.html#methodology">Some links are affiliate links. They never change the math.</a> &middot; '
    else:
        affiliate_note = ""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="google-site-verification" content="W7-m7km1_5pZZUG38dpallcgdGss6_Vl2qo5pjVoMdA" />
  <!-- Bing Webmaster Tools verification: paste <meta name="msvalidate.01" content="YOUR_BING_CODE" /> here or use 1-click Google Search Console import (see BING_WEBMASTER_VERIFICATION.md) -->
  <title>{full_title}</title>
  <meta name="description" content="{description}" />
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large" />
  <meta property="og:site_name" content="SaaSBill" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{full_title}" />
  <meta property="og:description" content="{description}" />
  <meta property="og:url" content="{SITE_ORIGIN}{canonical_path}" />
  <meta property="og:updated_time" content="{iso_datetime}" />
  <meta property="article:published_time" content="{pub_date}T00:00:00+01:00" />
  <meta property="article:modified_time" content="{iso_datetime}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{full_title}" />
  <meta name="twitter:description" content="{description}" />
  <meta name="last-modified" content="{iso_datetime}" />
  <meta name="dcterms.modified" content="{iso_datetime}" />
  <meta name="dcterms.issued" content="{pub_date}" />
  <link rel="canonical" href="{SITE_ORIGIN}{canonical_path}" />
  <link rel="icon" href="/favicon.ico" />
  <link rel="stylesheet" href="{prefix}assets/styles.css?v=20261030c" />
  <link rel="alternate" type="text/plain" href="{SITE_ORIGIN}/llms.txt" title="SaaSBill LLMs.txt Summary" />
  <script>
    window.__saasbillEvents = window.__saasbillEvents || [];
    window.trackSaaSBillEvent = function(eventName, props) {{
      var p = props || {{}};
      var entry = {{ event: eventName, ts: Date.now() }};
      for (var k in p) {{
        if (Object.prototype.hasOwnProperty.call(p, k)) entry[k] = p[k];
      }}
      window.__saasbillEvents.push(entry);
    }};
    window.trackEvent = window.trackSaaSBillEvent;
  </script>
  {schema_block}
</head>
<body>
  <header class="site-header">
    <div class="container nav-inner">
      <div class="brand-wrap">
        <a href="{prefix}index.html" class="brand">SaaSBill<span>.io</span></a>
        <span class="brand-tagline">Year-1 software cost &amp; contract calculators</span>
      </div>
      <nav class="nav-links" aria-label="Primary Navigation">
        <a href="{prefix}index.html#all-calculators">Audits &amp; Guides</a>
        <a href="{prefix}ai-act/">AI Act</a>
        <a href="{prefix}index.html#methodology">Methodology</a>
        {byline_bar}
      </nav>
    </div>
  </header>
  <main class="container">
    <article itemscope itemtype="https://schema.org/TechArticle">
      <meta itemprop="datePublished" content="{pub_date}" />
      <meta itemprop="dateModified" content="{iso_datetime}" />
      {body_html}
      {faq_html}
      {related_html}
    </article>
  </main>
  <footer class="site-footer">
    <div class="container">
      <p><strong>SaaSBill</strong> &middot; Year-1 cost &amp; contract calculators for B2B software.</p>
      <p class="footer-note">{affiliate_note}Updated <time datetime="{iso_date}">{human_date}</time> &middot; Inquiries: <a href="mailto:info@saasbill.io">info@saasbill.io</a></p>
    </div>
  </footer>
  <script>
  /* Local event dispatcher for: calculator_interaction, category_select, result_rendered, vendor_cta_click */
  window.__saasbillEvents = window.__saasbillEvents || [];
  try {{
    var p = (window.location && window.location.pathname ? window.location.pathname : '').toLowerCase();
    if (p && p !== '/' && p !== '/index.html') {{
      var ctxCat = '';
      var ctxTool = '';
      if (p.indexOf('zoominfo') !== -1) {{
        ctxCat = 'CRM & Sales';
        ctxTool = 'close-crm';
      }} else if (p.indexOf('stripe') !== -1 || p.indexOf('paddle') !== -1 || p.indexOf('whop') !== -1 || p.indexOf('gumroad') !== -1 || p.indexOf('paypal') !== -1) {{
        ctxCat = 'Payment Processors & MoR';
        ctxTool = p.indexOf('paddle') !== -1 ? 'paddle-mor' : (p.indexOf('whop') !== -1 ? 'whop-payments' : 'stripe-payments');
      }} else if (p.indexOf('hubspot') !== -1 || p.indexOf('close-crm') !== -1 || p.indexOf('pipedrive') !== -1 || p.indexOf('monday-crm') !== -1 || p.indexOf('gong') !== -1) {{
        ctxCat = 'CRM & Sales';
        ctxTool = p.indexOf('monday') !== -1 ? 'monday-crm' : (p.indexOf('close') !== -1 ? 'close-crm' : (p.indexOf('pipedrive') !== -1 ? 'pipedrive-crm' : 'hubspot-sales-pro'));
      }} else if (p.indexOf('hipaa') !== -1 || p.indexOf('soc2') !== -1 || p.indexOf('docusign') !== -1 || p.indexOf('typeform') !== -1 || p.indexOf('jotform') !== -1) {{
        ctxCat = 'Compliance, HIPAA & SOC 2';
        ctxTool = (p.indexOf('typeform') !== -1 || p.indexOf('jotform') !== -1) ? 'jotform-hipaa' : 'vanta-soc2';
      }} else if (p.indexOf('intercom') !== -1 || p.indexOf('zendesk') !== -1 || p.indexOf('freshdesk') !== -1) {{
        ctxCat = 'Helpdesk & AI Support';
        ctxTool = p.indexOf('intercom') !== -1 ? 'intercom-fin-ai' : (p.indexOf('freshdesk') !== -1 ? 'freshdesk-support' : 'zendesk-suite-team');
      }}
      if (ctxCat && window.sessionStorage) {{
        sessionStorage.setItem('saasbill_last_cat', ctxCat);
        if (ctxTool) sessionStorage.setItem('saasbill_last_tool', ctxTool);
      }}
    }}
  }} catch (err) {{}}
  document.addEventListener('click', function(e) {{
    var cta = e.target.closest('[data-track="vendor-cta"], [data-track="vendor_cta_click"]');
    if (cta) {{
      var vendor = cta.getAttribute('data-vendor') || '';
      var location = cta.getAttribute('data-cta-location') || 'subpage-result';
      var href = cta.getAttribute('href') || '';
      if (typeof window.trackSaaSBillEvent === 'function') {{
        window.trackSaaSBillEvent('vendor_cta_click', {{ vendor: vendor, location: location, href: href }});
      }}
      return;
    }}
    var catBtn = e.target.closest('[data-track="category-select"], [data-track="category_select"]');
    if (catBtn) {{
      var cat = catBtn.getAttribute('data-cat') || '';
      if (typeof window.trackSaaSBillEvent === 'function') {{
        window.trackSaaSBillEvent('category_select', {{ category: cat }});
      }}
    }}
  }});
  var _lastCalcTrackKey = '';
  var _lastCalcTrackTs = 0;
  function handleCalcControlEvent(e) {{
    var ctrl = e.target.closest('[data-track="calculator-control"], [data-track="calculator_interaction"], input[type="range"], select');
    if (ctrl) {{
      var control = ctrl.getAttribute('data-control') || ctrl.id || '';
      var val = String(ctrl.value);
      var now = Date.now();
      var key = control + ':' + val;
      if (key === _lastCalcTrackKey && (now - _lastCalcTrackTs) < 150) return;
      _lastCalcTrackKey = key;
      _lastCalcTrackTs = now;
      if (typeof window.trackSaaSBillEvent === 'function') {{
        window.trackSaaSBillEvent('calculator_interaction', {{ control: control, value: val }});
        if (ctrl.id === 'cat-filter') {{
          window.trackSaaSBillEvent('category_select', {{ category: val }});
        }}
      }}
    }}
  }}
  document.addEventListener('input', handleCalcControlEvent);
  document.addEventListener('change', handleCalcControlEvent);
  </script>
  <script src="{prefix}assets/app.js?v=20261030a"></script>
  {CF_WEB_ANALYTICS}
</body>
</html>"""
    html = html.replace(
        "window.trackEvent = window.trackSaaSBillEvent;",
        "window.trackEvent = window.trackSaaSBillEvent;\n" + WORKBENCH_JS,
        1,
    )
    # GitHub Pages serves the repo root of main. This write goes to public/
    # and is copied to that root. Refuse a placeholder before either copy exists.
    try:
        check_html(html, rel_path, homepage=(rel_path == "index.html"))
    except DeployGuardError as exc:
        raise SystemExit("Refusing to write %s: %s" % (rel_path, exc)) from exc
    full_path = os.path.join(PUBLIC_DIR, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w") as f:
        f.write(html)
    root_path = os.path.join(BASE_DIR, rel_path)
    if os.path.abspath(root_path) != os.path.abspath(full_path):
        os.makedirs(os.path.dirname(root_path), exist_ok=True)
        with open(root_path, "w") as f:
            f.write(html)
    print(f"Wrote {full_path} [dateModified={iso_datetime}]")
