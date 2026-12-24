"""Build the 6 queued calculators + 3 high-intent Answer-First FAQ pages for saasbill.io."""
import json
import os
import re

from layout import DATA_DIR, PUBLIC_DIR, WORKBENCH_JS, render_jotform_cost_pages, render_page, render_pipedrive_close_cost_pages, render_workbench

# Pipedrive row on the Close vs HubSpot page: Premium is the current name of the
# tier that used to be "Professional". Annual price from data/crm_pricing.json.
with open(os.path.join(DATA_DIR, "crm_pricing.json")) as _f:
    _PD_PREMIUM = json.load(_f)["pipedrive"]["plans"]["premium"]
assert _PD_PREMIUM["annual_status"] == "verified"
PD_PREMIUM_LABEL = _PD_PREMIUM["label"]
PD_PREMIUM_ANNUAL = "%g" % _PD_PREMIUM["annual"]
with open(os.path.join(DATA_DIR, "crm_pricing.json")) as _f:
    _HS_STARTER = json.load(_f)["hubspot_sales_hub"]["starter"]
HS_STARTER_FAQ = (
    "No. HubSpot Starter is $%d per seat per month and has no mandatory onboarding fee. "
    "Mandatory onboarding starts on Professional and Enterprise. "
    "A time-limited new-customer offer is $%d per seat per month billed annually, or $%d billed monthly."
) % (_HS_STARTER["annual"], _HS_STARTER["promo_annual"], _HS_STARTER["promo_monthly"])

PAGES = [
    {
        "rel": "compare/typeform-vs-jotform-response-limit-and-hipaa-cost/index.html",
        "slug": "/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/",
        "title": "Is Typeform HIPAA compliant? – saasbill.io",
        "desc": "Typeform HIPAA compliance is listed on Enterprise only, and that price is unknown. Jotform HIPAA pricing is Gold at $99 a month billed annually. Checked 29 Nov 2026.",
        "summary_id": "tf-summary",
        "h1": "Is Typeform HIPAA compliant?",
        "lead": "Typeform lists HIPAA on Enterprise only, and that price is unknown. Jotform Gold lists HIPAA features at $99 a month billed annually ($1,188 a year).",
        "modified": "2026-11-29T00:00:00+00:00",
        "published": "2026-10-30",
        "hero_extra": """  <p class="src-cluster"><a class="src-link" href="https://www.typeform.com/pricing/" target="_blank" rel="noopener">Typeform pricing</a> <span class="src-date">Accessed 29 Nov 2026.</span> <a class="src-link" href="https://www.jotform.com/hipaa/pricing/" target="_blank" rel="noopener">Jotform HIPAA pricing</a> <span class="src-date">Accessed 29 Nov 2026.</span></p>
  <div class="cta-stack">
    <a class="btn-cta" href="/go/jotform" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="jotform" data-cta-location="hero">See Jotform HIPAA pricing &rarr;</a>
  </div>
  <p class="summary-caveat">To check the current plan on the vendor page.</p>
  <p class="summary-caveat"><a class="footer-disclosure" href="../../index.html#methodology">Some links are affiliate links. They never change the math.</a></p>
""",
        "summary_html": """<div class="summary-card result-card card-lowest"><div class="summary-label">Jotform Gold, HIPAA list price</div><div class="summary-metric">$1,188 / yr</div><div class="summary-scenario">2,500 responses a month, HIPAA on. Typeform Enterprise price is unknown.</div></div>""",
        "shell_replacements": [
            ('id="shell-product">Year-1 total<', 'id="shell-product">Jotform Gold<'),
            ('id="shell-big">$0<', 'id="shell-big">$1,188<'),
            ('id="shell-amt-base">$0<', 'id="shell-amt-base">$1,188<'),
            ('id="shell-amt-hidden">$0<', 'id="shell-amt-hidden">unknown<'),
            ('id="shell-sub">Matches advertised price ($0 hidden fees).</p>', 'id="shell-sub">Typeform Enterprise price is unknown.</p>'),
            ('id="shell-sticker">$0<', 'id="shell-sticker">$1,188<'),
            ('id="shell-gap">$0<', 'id="shell-gap">unknown<'),
            ('id="shell-cta" class="btn-cta wb-primary-cta" href="/go/jotform" data-track="vendor-cta" data-vendor="jotform" data-cta-location="workbench">See Jotform HIPAA pricing &rarr;</a>',
             'id="shell-cta" class="btn-cta wb-primary-cta" href="/go/jotform" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="jotform" data-cta-location="workbench">See Jotform HIPAA pricing &rarr;</a>'),
        ],
        "ctrl_label": "Monthly Form Submissions",
        "ctrl_min": 100, "ctrl_max": 10000, "ctrl_step": 100, "ctrl_val": 2500, "ctrl_unit": "responses/mo",
        "opt_label": "Compliance Tier",
        "opt1_val": "hipaa", "opt1_text": "HIPAA BAA Required (Healthcare / Regulated)",
        "opt2_val": "standard", "opt2_text": "Standard Business Forms (No HIPAA BAA)",
        "winner_name": "Jotform Gold",
        "winner_url": "/go/jotform",
        "winner_cta": "See Jotform HIPAA pricing",
        "winner_vendor": "jotform",
        "extra_html": """
<section>
  <h2>Who should pick which</h2>
  <ul class="key-list">
    <li>You need a published HIPAA list price: Jotform Gold. Starter, Bronze, and Silver do not list HIPAA features.</li>
    <li>You want Typeform and a BAA: that is Enterprise. The price is not on the pricing page.</li>
    <li>You do not need HIPAA and you collect about 10,000 responses a month: Typeform Business is $91 a month billed annually ($1,092 a year), which is lower than Gold.</li>
  </ul>
</section>
<p class="summary-interpretation"><a href="../../pricing/jotform-pricing-tier-calculator/" data-track="internal-audit">Jotform Bronze price and limits</a> &middot; <a href="../../pricing/jotform-multi-user-vs-enterprise-year-1-cost/" data-track="internal-audit">Jotform sub-accounts and Enterprise price</a></p>
""" + render_jotform_cost_pages("/compare/typeform-vs-jotform-response-limit-and-hipaa-cost/"),
        "js_logic": r"""
        const vol = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = vol.toLocaleString('en-US') + ' responses/mo';
        let jfName = 'Jotform Bronze';
        let jfMo = 34;
        if (mode === 'hipaa' || vol > 2500) { jfName = 'Jotform Gold'; jfMo = 99; }
        else if (vol <= 100) { jfName = 'Jotform Starter'; jfMo = 0; }
        else if (vol <= 1000) { jfName = 'Jotform Bronze'; jfMo = 34; }
        else { jfName = 'Jotform Silver'; jfMo = 39; }
        const jfYr = jfMo * 12;
        const jfHref = '/go/jotform';
        const jfCta = mode === 'hipaa' ? 'See Jotform HIPAA pricing' : 'See Jotform pricing';
        let tfName = 'Typeform Business';
        let tfMo = 91;
        let tfKnown = true;
        if (mode === 'hipaa' || vol > 10000) { tfName = 'Typeform Enterprise'; tfKnown = false; }
        else if (vol <= 10) { tfName = 'Typeform Free'; tfMo = 0; }
        else if (vol <= 100) { tfName = 'Typeform Basic'; tfMo = 28; }
        else if (vol <= 1000) { tfName = 'Typeform Plus'; tfMo = 56; }
        else { tfName = 'Typeform Business'; tfMo = 91; }
        const tfYr = tfKnown ? tfMo * 12 : null;
        const tfLower = tfKnown && tfYr < jfYr;
        const rows = [
          {name: jfName, plan: jfMo === 0 ? 'Free' : '$' + jfMo + '/mo annual', base: '$' + jfYr.toLocaleString('en-US') + '/yr', hidden: mode === 'hipaa' ? 'HIPAA features on Gold' : 'List price for this submission tier', total: '$' + jfYr.toLocaleString('en-US') + '/yr', url: jfHref, cta: jfCta, vendor: 'jotform', status: 'Verified', src: 'https://www.jotform.com/pricing/'},
          {name: tfName, plan: tfKnown ? (tfMo === 0 ? 'Free' : '$' + tfMo + '/mo annual') : 'Custom', base: tfKnown ? '$' + tfYr.toLocaleString('en-US') + '/yr' : 'unknown', hidden: mode === 'hipaa' ? 'HIPAA is listed on Enterprise only' : 'Response cap for this plan', total: tfKnown ? '$' + tfYr.toLocaleString('en-US') + '/yr' : 'unknown', url: 'https://www.typeform.com/pricing/', cta: 'See Typeform pricing', vendor: 'typeform', status: tfKnown ? 'Verified' : 'Unknown', src: 'https://www.typeform.com/pricing/'}
        ];
        const lowerLine = !tfKnown
          ? 'Typeform Enterprise price is unknown, so this page does not call a lower HIPAA cost.'
          : (tfLower
            ? 'Typeform is lower on this comparison (' + rows[1].total + '). Jotform is still listed below.'
            : 'Jotform is lower or equal on this comparison.');
        customSummaryHtml = '<div class="summary-card result-card card-lowest"><div class="summary-label">Lowest Year-1 cost</div><div class="summary-metric">' + (tfLower ? rows[1].total : rows[0].total) + '</div><div class="summary-scenario">' + (tfLower ? tfName : jfName) + ' &middot; ' + document.getElementById('p-slider-val').textContent + '</div><div class="summary-breakdown">' + lowerLine + '</div><div class="summary-actions"><a class="btn-cta" href="' + jfHref + '" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="jotform" data-cta-location="summary-card">' + jfCta + ' &rarr;</a></div></div>';
        if (tfLower) rows.reverse();
        """,
        "faqs": [
            ("Is Typeform HIPAA compliant?", "Typeform's pricing page lists Ensure HIPAA Compliance as Enterprise only. The Enterprise price is not published. Accessed 29 Nov 2026."),
            ("What is Jotform HIPAA pricing?", "Jotform lists HIPAA features on Gold at $99 a month billed annually ($1,188 a year) and on Enterprise at a custom price. Starter, Bronze, and Silver do not list HIPAA features. Accessed 29 Nov 2026."),
            ("Does Typeform Plus include HIPAA?", "No. Plus includes 1,000 responses a month at $56 a month billed annually. The pricing comparison marks HIPAA as Enterprise only. Accessed 29 Nov 2026."),
            ("What does Typeform Business cost without HIPAA?", "Business is $91 a month billed annually ($1,092 a year) and includes 10,000 responses a month. Accessed 29 Nov 2026."),
        ]
    },
    {
        "rel": "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
        "slug": "/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/",
        "title": "Close vs HubSpot cost for 5-20 reps – saasbill.io",
        "desc": "For 8 reps, HubSpot Sales Pro is $10,140 in Year 1. Close Essentials is $3,360, with $0 onboarding.",
        "summary_id": "ch-summary",
        "h1": "Close CRM vs. HubSpot Sales Hub for 5&ndash;20 Reps (2026): True Year-1 Cost",
        "lead": "For 8 reps, HubSpot Sales Pro is $10,140 in Year 1 and Close Essentials is $3,360 (close.com/pricing, 25 Nov 2026).",
        "hero_extra": """  <div class="cta-stack">
    <a class="btn-cta" href="/go/close" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="close-crm" data-cta-location="hero">View Close pricing &rarr;</a>
  </div>
""",
        "extra_html": render_pipedrive_close_cost_pages("/compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/"),
        "ctrl_label": "Sales Reps (Seats)",
        "ctrl_min": 1, "ctrl_max": 25, "ctrl_step": 1, "ctrl_val": 8, "ctrl_unit": "sales reps",
        "opt_label": "Close CRM Tier Comparison",
        "opt1_val": "essentials", "opt1_text": "Close Essentials ($35/seat/mo) vs. HubSpot Sales Pro",
        "opt2_val": "growth", "opt2_text": "Close Growth ($99/seat/mo · AI & Sequences) vs. HubSpot Sales Pro",
        "winner_name": "Close CRM ($0 Mandatory Onboarding)",
        "winner_url": "/go/close",
        "winner_cta": "View Close pricing",
        "winner_vendor": "close-crm",
        "after_summary_html": '<p class="summary-interpretation"><a href="../close-vs-pipedrive-year-1-cost-calculator/" data-track="internal-audit">Comparing Close with Pipedrive instead? Include calling costs &rarr;</a></p>',
        "js_logic": """
        const vol = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = vol + ' sales reps';
        const closeRate = mode === 'essentials' ? 35 : 99;
        const closeYr = vol * closeRate * 12;
        const hsSeatsYr = vol * 90 * 12;
        const hsYr = hsSeatsYr + 1500;
        const pipeYr = vol * __PD_PREMIUM_ANNUAL__ * 12;
        const saved = Math.max(0, hsYr - closeYr);
        const rows = [
          {name: mode === 'essentials' ? 'Close CRM (Essentials)' : 'Close CRM (Growth)', plan: '$' + closeRate + '/seat/mo annual', base: '$' + closeYr.toLocaleString('en-US') + '/yr', hidden: '$0 mandatory onboarding', total: '$' + closeYr.toLocaleString('en-US') + '/yr', url: '/go/close', cta: 'View Close pricing', vendor: 'close-crm', status: 'Verified', src: 'https://www.close.com/pricing'},
          {name: 'Pipedrive CRM (__PD_PREMIUM_LABEL__)', plan: '$__PD_PREMIUM_ANNUAL__/seat/mo annual', base: '$' + pipeYr.toLocaleString('en-US') + '/yr', hidden: '$0 onboarding (add-ons extra)', total: '$' + pipeYr.toLocaleString('en-US') + '/yr', url: 'https://www.pipedrive.com/en/pricing', cta: 'View Pipedrive pricing', vendor: 'pipedrive-crm', status: 'Verified', src: 'https://www.pipedrive.com/en/pricing'},
          {name: 'HubSpot Sales Hub Professional', plan: '$90/seat/mo annual', base: '$' + hsSeatsYr.toLocaleString('en-US') + '/yr', hidden: '+$1,500 mandatory onboarding fee', total: '$' + hsYr.toLocaleString('en-US') + '/yr', url: 'https://www.hubspot.com/pricing/sales', cta: 'View HubSpot pricing', vendor: 'hubspot-sales-pro', status: 'Last verified 25 Oct 2026', src: 'https://www.hubspot.com/pricing/sales'}
        ];
        var lowestRow = rows.slice().sort(function (a, b) {
          var na = Number(String(a.total).replace(/[^0-9.]/g, '')) || 0;
          var nb = Number(String(b.total).replace(/[^0-9.]/g, '')) || 0;
          return na - nb;
        })[0];
        """,
        "faqs": [
            ("Does Close CRM charge an onboarding or implementation fee?", "No. Close CRM charges no mandatory onboarding on Essentials ($35/seat/mo annual), Growth ($99/seat/mo annual), or Scale ($139/seat/mo annual). Calling is extra: about $0.02 a minute and about $1 a number. Call Assistant is $50 a month plus $0.02 a minute."),
            ("What is HubSpot Sales Hub Professional's mandatory onboarding fee in 2026?", "HubSpot Sales Hub Professional requires a mandatory one-time $1,500 onboarding fee ($3,500 on Sales Hub Enterprise) in addition to $90/seat/month billed annually.")
        ]
    },
    {
        "rel": "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        "slug": "/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/",
        "title": "Stripe Billing 0.7% fee calculator – saasbill.io",
        "desc": "Stripe Billing adds 0.7% and Stripe Tax adds 0.5%, on top of 2.9% + $0.30. Whop's card rate is 2.7% + $0.30.",
        "summary_id": "sb-summary",
        "h1": "Stripe Billing 0.7% Recurring Revenue Tax &amp; Chargeback Cost Calculator (2026)",
        "lead": "Stripe Billing adds 0.7% and Stripe Tax adds 0.5% on top of 2.9% + $0.30. Whop's card rate is 2.7% + $0.30, and Whop Billing adds 0.5% on recurring volume. Both sides include a $15 dispute fee on every dispute. Checked 30 Nov 2026.",
        "ctrl_label": "Monthly Recurring Revenue (MRR)",
        "ctrl_min": 5000, "ctrl_max": 150000, "ctrl_step": 5000, "ctrl_val": 40000, "ctrl_unit": "MRR ($/mo)",
        "opt_label": "Automated Tax & Invoicing Stack",
        "opt1_val": "full", "opt1_text": "Include Stripe Billing (+0.7%) & Automated Tax (+0.5%)",
        "opt2_val": "billing_only", "opt2_text": "Stripe Billing (+0.7%) Only · No Automated Tax",
        "winner_name": "Whop Payments (2.7% + 30¢ Base Processing)",
        "winner_url": "/go/whop",
        "winner_cta": "View Whop Payments pricing",
        "winner_vendor": "whop-payments",
        "extra_html": '<p class="summary-interpretation"><a href="/pricing/stripe-micro-subscription-fixed-fee-calculator/" data-track="internal-audit">Stripe fees on a $1 subscription</a></p>',
        "extra_controls": """
    <div class="control-group">
      <label for="sb-dispute-rate">Subscription dispute / chargeback rate: <span class="val-pill" id="sb-dispute-val">0.50%</span></label>
      <input type="range" id="sb-dispute-rate" min="0.0" max="2.0" step="0.05" value="0.50" data-track="calculator-control" data-control="dispute-rate" />
    </div>
""",
        "extra_listener_ids": ["sb-dispute-rate"],
        "extra_script": """
function calcStripeDisputes(mrr, txCount, disputePct) {
  const disputes = Math.round(txCount * 12 * (disputePct / 100));
  const aov = txCount > 0 ? mrr / txCount : 50;
  const disputed = Math.round(disputes * aov);
  const fees = disputes * 15;
  const counter = disputes * 15;
  const drain = disputed + fees + counter;
  const recovered = Math.round(disputed * 0.65);
  const successFee = Math.round(recovered * 0.25);
  const net = recovered - successFee;
  return { disputes: disputes, disputed: disputed, fees: fees, counter: counter, drain: drain, recovered: recovered, successFee: successFee, net: net };
}
""",
        "js_logic": """
        const mrr = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        const disputePct = parseFloat(document.getElementById('sb-dispute-rate').value);
        document.getElementById('p-slider-val').textContent = '$' + mrr.toLocaleString('en-US') + '/mo MRR';
        document.getElementById('sb-dispute-val').textContent = disputePct.toFixed(2) + '%';
        const txCount = Math.round(mrr / 50);
        const cb = calcStripeDisputes(mrr, txCount, disputePct);
        const stripeBaseYr = Math.round((mrr * 0.029 + txCount * 0.30) * 12);
        const stripeHiddenRate = mode === 'full' ? (0.007 + 0.005) : 0.007;
        const stripeHiddenYr = Math.round(mrr * stripeHiddenRate * 12);
        const stripeYr = stripeBaseYr + stripeHiddenYr + cb.drain;
        const whopBaseYr = Math.round((mrr * 0.027 + txCount * 0.30) * 12);
        const whopBillingYr = Math.round(mrr * 0.005 * 12);
        const whopHiddenYr = whopBillingYr + cb.drain;
        const whopYr = whopBaseYr + whopHiddenYr;
        const paddleYr = Math.round((mrr * 0.05 + txCount * 0.50) * 12);
        const saved = Math.max(0, stripeYr - whopYr);
        const rows = [
          {name: 'Whop Payments', plan: '2.7% + $0.30 per card charge', base: '$' + whopBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + whopBillingYr.toLocaleString('en-US') + '/yr Whop Billing (0.5%) + $' + cb.drain.toLocaleString('en-US') + '/yr disputes ($15 fee on every dispute; disputed sales counted in full)', total: '$' + whopYr.toLocaleString('en-US') + '/yr', url: '/go/whop', cta: 'View Whop Payments pricing', vendor: 'whop-payments', status: 'Verified', src: 'https://whop.com/sell'},
          {name: 'Stripe (Cards + Billing + Tax)', plan: '2.9% + $0.30 base card rate', base: '$' + stripeBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + stripeHiddenYr.toLocaleString('en-US') + '/yr (0.7% Billing' + (mode === 'full' ? ' + 0.5% Tax' : '') + ') + $' + cb.drain.toLocaleString('en-US') + '/yr chargeback drain', total: '$' + stripeYr.toLocaleString('en-US') + '/yr', url: 'https://stripe.com/pricing', cta: 'View Stripe pricing', vendor: 'stripe-payments', status: 'Verified', src: 'https://stripe.com/pricing'},
          {name: 'Paddle (Merchant of Record)', plan: '5.0% + $0.50 all-in MoR', base: '$' + paddleYr.toLocaleString('en-US') + '/yr', hidden: 'Global tax incl. (non-portable card vault)', total: '$' + paddleYr.toLocaleString('en-US') + '/yr', url: 'https://www.paddle.com/pricing', cta: 'View Paddle pricing', vendor: 'paddle-mor', status: 'Verified', src: 'https://www.paddle.com/pricing'},
          {name: 'Chargeflow (Automated Dispute Recovery)', plan: '25% of recovered disputes ($0/mo fixed)', base: '$0/yr base fee', hidden: 'Pay-on-performance add-on for Stripe/Shopify on disputed volume ($0 fee on unrecovered disputes). The 65% win rate is our planning assumption, not a Chargeflow figure. Adjust it to yours.', total: 'Saves $' + cb.net.toLocaleString('en-US') + '/yr net', url: 'https://www.chargeflow.io/', cta: 'View Chargeflow pricing', vendor: 'chargeflow', status: 'Verified', src: 'https://www.chargeflow.io/pricing', ctaLocation: 'table-row'}
        ];
        const sbMathText = 'Charges/mo = MRR / $50 = ' + txCount.toLocaleString('en-US') + '. Disputes/yr = ' + txCount.toLocaleString('en-US') + ' x 12 x ' + disputePct.toFixed(2) + '% = ' + cb.disputes.toLocaleString('en-US') + '. Disputed MRR = ' + cb.disputes.toLocaleString('en-US') + ' x $' + (txCount ? Math.round(mrr / txCount) : 50) + ' = $' + cb.disputed.toLocaleString('en-US') + '. Stripe dispute fees = ' + cb.disputes.toLocaleString('en-US') + ' x $15 = $' + cb.fees.toLocaleString('en-US') + '. Counter fee / manual prep = ' + cb.disputes.toLocaleString('en-US') + ' x $15 = $' + cb.counter.toLocaleString('en-US') + '. Annual chargeback and dispute drain = $' + cb.drain.toLocaleString('en-US') + '. Stripe Year-1 true cost adds that drain on top of card, Billing, and Tax fees ($' + stripeHiddenYr.toLocaleString('en-US') + '/yr). Paddle processing on this volume is $' + paddleYr.toLocaleString('en-US') + '/yr before disputes.';
        customSummaryHtml = '<div class="summary-card result-card card-lowest"><div class="summary-label">Lowest Year-1 cost: Whop Payments</div><div class="summary-metric">$' + whopYr.toLocaleString('en-US') + ' / yr</div><div class="summary-scenario">Based on $' + mrr.toLocaleString('en-US') + '/mo MRR</div><div class="summary-breakdown">' + rows[0].plan + '. ' + rows[0].hidden + '.</div><div class="summary-actions"><a class="btn-cta" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="summary-card">View Whop Payments pricing &rarr;</a></div></div>'
          + '<div class="summary-card result-card card-highest"><div class="summary-label">Stripe / Paddle hidden cost breakdown</div><div class="summary-metric">$' + stripeYr.toLocaleString('en-US') + ' / yr</div><div class="summary-scenario">Based on $' + mrr.toLocaleString('en-US') + '/mo MRR and a ' + disputePct.toFixed(2) + '% dispute rate</div><div class="summary-breakdown">Stripe card + Billing + Tax $' + (stripeBaseYr + stripeHiddenYr).toLocaleString('en-US') + '/yr, plus $' + cb.drain.toLocaleString('en-US') + '/yr chargeback drain. Paddle processing $' + paddleYr.toLocaleString('en-US') + '/yr.</div><p class="summary-caveat">The dispute drain is disputed MRR plus a $15 dispute fee and a $15 counter fee on every dispute.</p><details class="math-drawer"><summary>Show calculation</summary><div class="math-drawer-body">' + sbMathText + '</div></details></div>'
          + '<div class="summary-card result-card card-lowest"><div class="summary-label">Dispute recovery: Chargeflow pay-on-performance</div><div class="summary-metric">$' + cb.net.toLocaleString('en-US') + ' net / yr</div><div class="summary-scenario">25% success fee, $0/mo fixed</div><div class="summary-breakdown">Gross recovered $' + cb.recovered.toLocaleString('en-US') + ' minus a $' + cb.successFee.toLocaleString('en-US') + ' success fee.</div><details class="math-drawer"><summary>Show calculation</summary><div class="math-drawer-body">65% of $' + cb.disputed.toLocaleString('en-US') + ' = $' + cb.recovered.toLocaleString('en-US') + '. Success fee 25% = $' + cb.successFee.toLocaleString('en-US') + '. Net recovered = $' + cb.net.toLocaleString('en-US') + '. </div></details><div class="summary-actions"><a id="sb-cf-cta" class="btn-secondary" href="https://www.chargeflow.io/" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="chargeflow" data-cta-location="summary-card">Recover $' + cb.net.toLocaleString('en-US') + '/yr net with Chargeflow &rarr;</a><a class="summary-audit-link" href="../../chargeback-fee-and-recovery-calculator/">Open the full chargeback calculator &rarr;</a></div></div>';
        """,
        "faqs": [
            ("How much does Stripe Billing charge for recurring subscriptions in 2026?", "Stripe Billing pay-as-you-go charges 0.7% of recurring subscription volume on top of standard 2.9% + $0.30 card processing fees. Adding Stripe Tax adds another 0.5% per transaction."),
            ("Does Whop charge a recurring billing fee?", "Yes. Whop Billing is 0.5% of recurring volume, separate from the 2.7% + $0.30 card rate. Disputes are $15 each. A reserve amount is not published. Whop can hold reserves for up to 180 days.")
        ]
    },
    {
        "rel": "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
        "slug": "/pricing/docusign-envelope-allowance-and-api-overage-calculator/",
        "title": "DocuSign 100-envelope cap cost – saasbill.io",
        "desc": "DocuSign Standard is $25/user/month and caps each user at 100 envelopes a year, then $3.60 to $7.80.",
        "summary_id": "ds-summary",
        "h1": "DocuSign 100-Envelope Cap Calculator (2026): True Year-1 Cost vs. Jotform Sign &amp; PandaDoc",
        "lead": "DocuSign Standard is $25/user/month and Business Pro is $40, both billed annually, with 100 sent envelopes a user each year. Extra envelopes are $3.60 to $7.80, DocuSign's own range. Jotform Gold is a single-user plan. Checked 30 Nov 2026.",
        "ctrl_label": "Monthly Envelopes Sent (Total Team)",
        "ctrl_min": 20, "ctrl_max": 400, "ctrl_step": 20, "ctrl_val": 120, "ctrl_unit": "envelopes/mo",
        "opt_label": "Team Size & Compliance",
        "opt1_val": "5_users", "opt1_text": "5 Team Senders (500 DocuSign Envelopes/Yr Included)",
        "opt2_val": "2_users", "opt2_text": "2 Team Senders (200 DocuSign Envelopes/Yr Included)",
        "winner_name": "Jotform Sign / Gold (Flat Team Pricing)",
        "winner_url": "/go/jotform",
        "winner_cta": "View Jotform HIPAA pricing",
        "winner_vendor": "jotform-hipaa",
        "js_logic": """
        const envMo = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = envMo + ' envelopes/mo (' + (envMo * 12).toLocaleString('en-US') + '/yr)';
        const users = mode === '5_users' ? 5 : 2;
        const envYr = envMo * 12;
        const dsIncluded = users * 100;
        const dsOverageCount = Math.max(0, envYr - dsIncluded);
        const dsBaseYr = users * 40 * 12;
        const dsLowYr = Math.round(dsOverageCount * 5.80);
        const dsHighYr = Math.round(dsOverageCount * 7.80);
        const dsHiddenYr = dsLowYr;
        const dsYr = dsBaseYr + dsLowYr;
        const dsRange = dsOverageCount > 0 ? ('$' + (dsBaseYr + dsLowYr).toLocaleString('en-US') + ' to $' + (dsBaseYr + dsHighYr).toLocaleString('en-US') + '/yr') : ('$' + dsBaseYr.toLocaleString('en-US') + '/yr');
        const jfYr = 99 * 12;
        const pdYr = users * 49 * 12;
        const rows = [
          {name: 'Jotform Sign (Gold, 1 user)', plan: '$99/mo flat annual, single user', base: '$' + jfYr.toLocaleString('en-US') + '/yr', hidden: 'Gold is one user. It is not ' + users + ' senders.', total: '$' + jfYr.toLocaleString('en-US') + '/yr', url: '/go/jotform', cta: 'View Jotform HIPAA pricing', vendor: 'jotform-hipaa', status: 'Verified', src: 'https://www.jotform.com/hipaa/pricing/'},
          {name: 'PandaDoc (Business)', plan: '$49/seat/mo annual (' + users + ' seats)', base: '$' + pdYr.toLocaleString('en-US') + '/yr', hidden: '$0 envelope cap on manual sends', total: '$' + pdYr.toLocaleString('en-US') + '/yr', url: 'https://www.pandadoc.com/pricing/', cta: 'View PandaDoc pricing', vendor: 'pandadoc', status: 'Verified', src: 'https://www.pandadoc.com/pricing/'},
          {name: 'DocuSign (Business Pro)', plan: '$40/user/mo annual (' + users + ' users)', base: '$' + dsBaseYr.toLocaleString('en-US') + '/yr', hidden: dsOverageCount > 0 ? (dsOverageCount + ' extra envelopes at $5.80 to $7.80 ($' + dsLowYr.toLocaleString('en-US') + ' to $' + dsHighYr.toLocaleString('en-US') + ')') : 'Within the ' + dsIncluded + ' envelope allowance', total: dsRange, url: 'https://www.docusign.com/products-and-pricing', cta: 'View DocuSign pricing', vendor: 'docusign', status: 'Verified', src: 'https://www.docusign.com/products-and-pricing'}
        ];
        const validLowest = [];
        if (users === 1) validLowest.push({row: rows[0], n: jfYr});
        validLowest.push({row: rows[1], n: pdYr});
        validLowest.push({row: rows[2], n: dsYr});
        validLowest.sort(function (a, b) { return a.n - b.n; });
        var lowestRow = validLowest[0].row;
        const saved = Math.max(0, dsYr - validLowest[0].n);
        """,
        "faqs": [
            ("How many envelopes are included in DocuSign Standard and Business Pro in 2026?", "Both DocuSign Standard ($25/user/mo annual) and Business Pro ($40/user/mo annual) include an annual allowance of 100 sent envelopes per user per year (about 8 envelopes per month)."),
            ("Which alternatives avoid per-envelope overage fees?", "PandaDoc Business is $49/seat/month billed annually and does not use DocuSign's 100-envelope cap. Jotform Gold is $99/month billed annually and is a single-user plan, so it is not a 5-sender equivalent.")
        ]
    },
    {
        "rel": "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html",
        "slug": "/pricing/gong-io-platform-fee-and-seat-minimum-calculator/",
        "title": "Gong platform fee: $5,000 a year – saasbill.io",
        "desc": "This model uses a $5,000 platform fee plus $1,600 a seat, plus a CRM. Close Growth is $99/user/month and includes calling.",
        "summary_id": "gong-summary",
        "h1": "Gong.io Platform Fee &amp; Seat Calculator (2026): True Year-1 Cost vs. Close CRM",
        "lead": "This model uses a $5,000 Gong platform fee plus $1,600 a seat. Close Growth is $99/user/month. Calling is extra, about $0.02 a minute and about $1 a number. Call Assistant is $50 a month plus $0.02 a minute. Checked 30 Nov 2026.",
        "ctrl_label": "Sales Reps (Recorded Seats)",
        "ctrl_min": 3, "ctrl_max": 25, "ctrl_step": 1, "ctrl_val": 8, "ctrl_unit": "sales reps",
        "opt_label": "Include Separate CRM License for Gong?",
        "opt1_val": "with_crm", "opt1_text": "Yes: Include Separate CRM ($90/seat/mo HubSpot Sales Pro)",
        "opt2_val": "gong_only", "opt2_text": "No: Calculate Gong.io Standalone Contract Only",
        "winner_name": "Close CRM Growth (CRM + Calling + AI Transcripts)",
        "winner_url": "/go/close",
        "winner_cta": "View Close pricing",
        "winner_vendor": "close-crm",
        "js_logic": """
        const reps = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = reps + ' sales reps';
        const gongSeatsYr = reps * 1600;
        const crmExtraYr = mode === 'with_crm' ? (reps * 90 * 12) : 0;
        const gongHiddenYr = 5000 + crmExtraYr;
        const gongYr = gongSeatsYr + gongHiddenYr;
        const closeYr = reps * 99 * 12;
        const saved = Math.max(0, gongYr - closeYr);
        const rows = [
          {name: 'Close CRM (Growth)', plan: '$99/seat/mo annual', base: '$' + closeYr.toLocaleString('en-US') + '/yr', hidden: 'Seats only. Calls are about $0.02/min and numbers about $1. Call Assistant is $50/mo plus $0.02/min and is not included.', total: '$' + closeYr.toLocaleString('en-US') + '/yr', url: '/go/close', cta: 'View Close pricing', vendor: 'close-crm', status: 'Verified', src: 'https://www.close.com/pricing'},
          {name: 'Gong.io (Enterprise Revenue Intelligence)', plan: '~$1,600/user/yr benchmark', base: '$' + gongSeatsYr.toLocaleString('en-US') + '/yr', hidden: '+$5,000 platform fee' + (crmExtraYr > 0 ? ' + $' + crmExtraYr.toLocaleString('en-US') + ' CRM' : ''), total: '$' + gongYr.toLocaleString('en-US') + '/yr', url: 'https://www.gong.io/pricing/', cta: 'View Gong pricing', vendor: 'gong-io', status: 'Estimated (Benchmark)', src: 'https://www.gong.io/pricing/'}
        ];
        """,
        "faqs": [
            ("How much is Gong.io's base platform fee in 2026?", "Procurement benchmarks show Gong.io typically charges a $5,000/year mandatory base platform fee plus $1,360 to $1,600 per recorded user per year on annual contracts."),
            ("Does Close Growth include call recording and AI summaries?", "No. Close Growth is $99/user/month billed annually and includes the CRM. Calls are about $0.02 a minute and numbers start at about $1 a month. Call Assistant, which covers recording and AI summaries, is $50 a month plus $0.02 a minute. Checked 30 Nov 2026.")
        ]
    },
    {
        "rel": "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html",
        "slug": "/exit/paypal-180-day-permanent-limitation-fund-recovery/",
        "title": "PayPal 180-day hold, what it costs – saasbill.io",
        "desc": "A PayPal permanent limitation can lock the balance for up to 180 days. Commercial checkout is 3.49% + $0.49.",
        "summary_id": "pp-summary",
        "h1": "PayPal 180-Day Hold &amp; Reserve Cost Calculator (2026)",
        "lead": "Under the 2026 PayPal US User Agreement, a permanent account limitation locks 100% of your held balance for up to 180 days on top of 3.49% + $0.49 commercial transaction fees and $15&ndash;$30 dispute fees, whereas routing checkouts through Whop (2.7% + $0.30 base) distributes volume across redundant payment processors (sources: PayPal User Agreement &amp; Whop pricing, verified Oct 2026).",
        "ctrl_label": "Monthly Checkout Volume (GMV)",
        "ctrl_min": 5000, "ctrl_max": 100000, "ctrl_step": 5000, "ctrl_val": 30000, "ctrl_unit": "GMV ($/mo)",
        "opt_label": "PayPal Reserve / Hold Scenario",
        "opt1_val": "hold_30", "opt1_text": "30% Rolling Reserve / Frozen Monthly Balance",
        "opt2_val": "hold_100", "opt2_text": "100% Monthly Balance Frozen (180-Day Limitation)",
        "winner_name": "Whop Payments (Multi-Processor Failover)",
        "winner_url": "/go/whop",
        "winner_cta": "View Whop Payments pricing",
        "winner_vendor": "whop-payments",
        "js_logic": """
        const gmv = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = '$' + gmv.toLocaleString('en-US') + '/mo GMV';
        const tx = Math.round(gmv / 60);
        const ppFeeYr = Math.round((gmv * 0.0349 + tx * 0.49) * 12);
        const ppHeld = Math.round(gmv * (mode === 'hold_100' ? 1.0 : 0.30));
        const disputes = Math.round(tx * 12 * 0.0065);
        const aov = tx > 0 ? gmv / tx : 60;
        const disputed = Math.round(disputes * aov);
        const unrecovered = Math.round(disputed * 0.80);
        const disputeFees = disputes * 15;
        const disputeYr = unrecovered + disputeFees;
        const whopCardYr = Math.round((gmv * 0.027 + tx * 0.30) * 12);
        const whopBillingYr = Math.round(gmv * 0.005 * 12);
        const whopYr = whopCardYr + whopBillingYr + disputeYr;
        const ppYr = ppFeeYr + disputeYr;
        const saved = Math.max(0, ppYr - whopYr);
        const rows = [
          {name: 'Whop Payments', plan: '2.7% + $0.30, plus 0.5% Whop Billing', base: '$' + whopCardYr.toLocaleString('en-US') + '/yr card fees', hidden: '+$' + whopBillingYr.toLocaleString('en-US') + '/yr Whop Billing + $' + disputeYr.toLocaleString('en-US') + '/yr disputes ($15 on every dispute; 80% of disputed sales unrecovered). Reserve amount is not published. Whop can hold funds for up to 180 days.', total: '$' + whopYr.toLocaleString('en-US') + '/yr', url: '/go/whop', cta: 'View Whop Payments pricing', vendor: 'whop-payments', status: 'Verified', src: 'https://whop.com/sell', excludeHiddenFromCost: false},
          {name: 'Chargeflow (Automated Dispute Recovery)', plan: '25% of the amount recovered', base: 'No monthly platform fee', hidden: 'Responds after a dispute is filed. A won dispute still counts toward the dispute rate.', total: '25% of recovered', url: 'https://www.chargeflow.io/pricing', cta: 'View Chargeflow pricing', vendor: 'chargeflow', status: 'Verified', src: 'https://www.chargeflow.io/pricing'},
          {name: 'PayPal Commercial Checkout', plan: '3.49% + $0.49 per transaction', base: '$' + ppFeeYr.toLocaleString('en-US') + '/yr fees', hidden: '+$' + disputeYr.toLocaleString('en-US') + '/yr disputes ($15 fee on every dispute; 80% of disputed sales unrecovered, a 20% win-rate assumption, at 0.65%)', total: '$' + ppYr.toLocaleString('en-US') + '/yr', heldDisplay: '$' + ppHeld.toLocaleString('en-US'), url: 'https://www.paypal.com/us/business/paypal-business-fees', cta: 'View PayPal fees', vendor: 'paypal', status: 'Verified', src: 'https://www.paypal.com/us/business/paypal-business-fees'}
        ];
        """,
        "faqs": [
            ("Why does PayPal hold funds for 180 days on a permanent limitation?", "Roughly 180 days matches the maximum card-network chargeback window (Visa and Mastercard allow cardholders up to 120–180 days to file a dispute). PayPal holds the balance as collateral until the chargeback liability window expires."),
            ("What is PayPal's High Volume Dispute Fee in 2026?", "PayPal charges a $15 Standard Dispute Fee, which doubles to a $30 High Volume Dispute Fee if your dispute rate reaches 1.5% or higher with more than 100 transactions in the prior three full months.")
        ]
    },
    # === 3 NEW HIGH-INTENT ANSWER-FIRST FAQ LANDING PAGES ===
    {
        "rel": "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
        "slug": "/faq/does-hubspot-charge-onboarding-fees-2026/",
        "title": "Does HubSpot charge an onboarding fee? – saasbill.io",
        "desc": "Yes. Sales Hub Professional adds $1,500. Pro and Enterprise onboarding runs from $1,500 to $7,000.",
        "summary_id": "faq-hs-summary",
        "h1": "Does HubSpot Charge Onboarding Fees in 2026? (Exact Fee Schedule &amp; Waivers)",
        "lead": "Yes. HubSpot charges a mandatory $1,500 onboarding fee for Sales Hub Professional ($3,500 for Enterprise) and a mandatory $3,000 onboarding fee for Marketing Hub Professional ($7,000 for Enterprise) in 2026 (source: HubSpot official pricing &amp; product catalog, verified Oct 2026).",
        "ctrl_label": "Sales / Marketing Team Seats",
        "ctrl_min": 1, "ctrl_max": 20, "ctrl_step": 1, "ctrl_val": 5, "ctrl_unit": "seats",
        "opt_label": "HubSpot Hub Edition",
        "opt1_val": "sales_pro", "opt1_text": "Sales Hub Professional ($90/seat/mo + $1,500 Onboarding)",
        "opt2_val": "marketing_pro", "opt2_text": "Marketing Hub Professional ($800/mo base + $3,000 Onboarding)",
        "winner_name": "Close CRM ($0 Mandatory Onboarding Fee)",
        "winner_url": "/go/close",
        "winner_cta": "View Close pricing",
        "winner_vendor": "close-crm",
        "js_logic": """
        const seats = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = seats + ' seats';
        const hsBaseYr = mode === 'sales_pro' ? (seats * 90 * 12) : ((800 + Math.max(0, seats - 3) * 45) * 12);
        const hsOnboard = mode === 'sales_pro' ? 1500 : 3000;
        const hsYr = hsBaseYr + hsOnboard;
        const closeYr = seats * 35 * 12;
        const saved = Math.max(0, hsYr - closeYr);
        const rows = [
          {name: 'Close CRM (Essentials)', plan: '$35/seat/mo annual', base: '$' + closeYr.toLocaleString('en-US') + '/yr', hidden: '$0 mandatory onboarding fee', total: '$' + closeYr.toLocaleString('en-US') + '/yr', url: '/go/close', cta: 'View Close pricing', vendor: 'close-crm', status: 'Verified', src: 'https://www.close.com/pricing'},
          {name: mode === 'sales_pro' ? 'HubSpot Sales Hub Pro' : 'HubSpot Marketing Hub Pro', plan: mode === 'sales_pro' ? '$90/seat/mo annual' : '$800/mo (3 seats) + $45/extra seat', base: '$' + hsBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + hsOnboard.toLocaleString('en-US') + ' mandatory onboarding fee', total: '$' + hsYr.toLocaleString('en-US') + '/yr', url: 'https://www.hubspot.com/pricing', cta: 'View HubSpot pricing', vendor: 'hubspot-sales-pro', status: 'Last verified 25 Oct 2026', src: 'https://www.hubspot.com/pricing'}
        ];
        """,
        "faqs": [
            ("Can you waive HubSpot's $1,500 or $3,000 onboarding fee in 2026?", "HubSpot waives its direct onboarding fee only if you sign up through an accredited HubSpot Solutions Partner agency (who bills their own retainer) or negotiate a multi-hub annual contract at quarter-end."),
            ("Do HubSpot Starter plans charge an onboarding fee?", HS_STARTER_FAQ),
        ],
        "published": "2026-11-30",
        "modified": "2026-12-08T12:00:00+00:00",
    },
    {
        "rel": "faq/intercom-fin-ai-cost-calculator/index.html",
        "slug": "/faq/intercom-fin-ai-cost-calculator/",
        "title": "Intercom Fin cost per resolution – saasbill.io",
        "desc": "Fin is $0.99 per resolved conversation. New-customer Essential is $19 a seat.",
        "summary_id": "faq-ic-summary",
        "h1": "Intercom Fin AI Cost Calculator (2026): True Year-1 Price at $0.99/Resolution",
        "lead": "Intercom Fin is $0.99 per resolved conversation. New-customer Essential is $19 a seat. The Essential card shows $29 struck through. 1,000 monthly resolutions add $990 a month ($11,880 a year) to the seat bill (source: intercom.com/pricing, checked 30 Nov 2026).",
        "ctrl_label": "Monthly AI-Resolved Tickets",
        "ctrl_min": 100, "ctrl_max": 3000, "ctrl_step": 100, "ctrl_val": 1000, "ctrl_unit": "AI resolutions/mo",
        "opt_label": "Support Team Agent Seats",
        "opt1_val": "5_essential", "opt1_text": "5 Agents on Intercom Essential ($19/seat for new customers)",
        "opt2_val": "5_advanced", "opt2_text": "5 Agents on Intercom Advanced ($85/seat/mo annual)",
        "winner_name": "Freshdesk (Predictable AI Session Packs)",
        "winner_url": "https://www.freshworks.com/freshdesk/pricing/",
        "winner_cta": "View Freshdesk pricing",
        "winner_vendor": "freshdesk-support",
        "js_logic": """
        const aiVol = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        document.getElementById('p-slider-val').textContent = aiVol.toLocaleString('en-US') + ' AI resolutions/mo';
        const seatRate = mode === '5_essential' ? 19 : 85;
        const icBaseYr = 5 * seatRate * 12;
        const icAiYr = Math.round(aiVol * 0.99 * 12);
        const icYr = icBaseYr + icAiYr;
        const hsBaseYr = 5 * 45 * 12;
        const hsAiYr = Math.round(aiVol * 0.75 * 12);
        const hsYr = hsBaseYr + hsAiYr;
        const fdBaseYr = 5 * 19 * 12;
        const fdPacksYr = Math.max(0, Math.ceil((aiVol * 12 - 500) / 100)) * 49;
        const fdYr = fdBaseYr + fdPacksYr;
        const saved = Math.max(0, icYr - fdYr);
        const rows = [
          {name: 'Freshdesk Growth + Freddy AI', plan: '$19/agent/mo annual (5 agents)', base: '$' + fdBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + fdPacksYr.toLocaleString('en-US') + '/yr ($49 per 100 AI sessions)', total: '$' + fdYr.toLocaleString('en-US') + '/yr', url: 'https://www.freshworks.com/freshdesk/pricing/', cta: 'View Freshdesk pricing', vendor: 'freshdesk-support', status: 'Verified', src: 'https://www.freshworks.com/freshdesk/pricing/'},
          {name: 'Help Scout Plus + AI Answers', plan: '$45/user/mo annual (5 users)', base: '$' + hsBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + hsAiYr.toLocaleString('en-US') + '/yr ($0.75/resolution · hard cap available)', total: '$' + hsYr.toLocaleString('en-US') + '/yr', url: 'https://www.helpscout.com/pricing/', cta: 'View Help Scout pricing', vendor: 'help-scout-plus', status: 'Verified', src: 'https://www.helpscout.com/pricing/'},
          {name: 'Intercom + Fin AI ($0.99/res)', plan: '$' + seatRate + '/seat/mo annual (5 seats)', base: '$' + icBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + icAiYr.toLocaleString('en-US') + '/yr ($0.99 per AI resolution)', total: '$' + icYr.toLocaleString('en-US') + '/yr', url: 'https://www.intercom.com/pricing', cta: 'View Intercom pricing', vendor: 'intercom-fin-ai', status: 'Verified', src: 'https://www.intercom.com/pricing'}
        ];
        """,
        "faqs": [
            ("What counts as a billable $0.99 Fin AI resolution in Intercom?", "Intercom bills $0.99 whenever a customer confirms Fin's answer solved their question or exits the conversation without requesting a human agent within the session window."),
            ("How does Help Scout's AI resolution pricing compare with Intercom Fin?", "Help Scout charges $0.75 per AI resolution (24% less than Intercom's $0.99) and lets admins set a hard monthly spending limit so AI costs never exceed budget.")
        ]
    },
    {
        "rel": "faq/stripe-vs-paddle-true-cost/index.html",
        "slug": "/faq/stripe-vs-paddle-true-cost/",
        "title": "Stripe vs Paddle vs Whop fees – saasbill.io",
        "desc": "Stripe Billing adds 0.7% and Tax adds 0.5% on 2.9% + $0.30. Paddle is 5% + $0.50. Whop is 2.7% + $0.30.",
        "summary_id": "faq-sp-summary",
        "h1": "Stripe vs. Paddle vs. Whop True Cost &amp; Chargeback Calculator (2026)",
        "lead": "Stripe Billing adds 0.7% and Stripe Tax adds 0.5% on 2.9% + $0.30. Paddle is 5% + $0.50 all-in, with no separate FX spread. Whop is 2.7% + $0.30 plus 0.5% Whop Billing. Dispute fees apply on every dispute (source: stripe.com/pricing, paddle.com/pricing, and whop.com/pricing, checked 30 Nov 2026).",
        "ctrl_label": "Monthly SaaS Revenue (GMV)",
        "ctrl_min": 5000, "ctrl_max": 150000, "ctrl_step": 5000, "ctrl_val": 50000, "ctrl_unit": "GMV ($/mo)",
        "opt_label": "International Card Share",
        "opt1_val": "domestic", "opt1_text": "Mostly Domestic Cards (0% International FX)",
        "opt2_val": "intl_40", "opt2_text": "40% International Cards (+1.5% Intl + 1% FX on Stripe/Whop)",
        "winner_name": "Whop Payments (Lowest Recurring Take Rate)",
        "winner_url": "/go/whop",
        "winner_cta": "View Whop Payments pricing",
        "winner_vendor": "whop-payments",
        "extra_html": '<p class="summary-interpretation"><a href="/pricing/stripe-micro-subscription-fixed-fee-calculator/" data-track="internal-audit">Stripe fees on a $1 subscription</a></p>',
        "extra_controls": """
    <div class="control-group">
      <label for="sp-dispute-rate">Dispute / chargeback rate: <span class="val-pill" id="sp-dispute-val">0.50%</span></label>
      <input type="range" id="sp-dispute-rate" min="0.0" max="2.0" step="0.05" value="0.50" data-track="calculator-control" data-control="dispute-rate" />
    </div>
""",
        "extra_listener_ids": ["sp-dispute-rate"],
        "extra_script": """
function calcProcessorDisputes(gmv, tx, disputePct, fee) {
  const disputes = Math.round(tx * 12 * (disputePct / 100));
  const aov = tx > 0 ? gmv / tx : 50;
  const disputed = Math.round(disputes * aov);
  const unrecovered = Math.round(disputed * 0.80);
  const fees = disputes * fee;
  const drain = unrecovered + fees;
  const recovered = Math.round(disputed * 0.65);
  const successFee = Math.round(recovered * 0.25);
  const net = recovered - successFee;
  return { disputes: disputes, disputed: disputed, unrecovered: unrecovered, fees: fees, drain: drain, recovered: recovered, successFee: successFee, net: net };
}
""",
        "js_logic": """
        const gmv = parseInt(document.getElementById('p-slider').value, 10);
        const mode = document.getElementById('p-select').value;
        const disputePct = parseFloat(document.getElementById('sp-dispute-rate').value);
        document.getElementById('p-slider-val').textContent = '$' + gmv.toLocaleString('en-US') + '/mo GMV';
        document.getElementById('sp-dispute-val').textContent = disputePct.toFixed(2) + '%';
        const tx = Math.round(gmv / 50);
        const intlMult = mode === 'intl_40' ? (0.40 * 0.025) : 0;
        const stripeCb = calcProcessorDisputes(gmv, tx, disputePct, 15);
        const paddleCb = calcProcessorDisputes(gmv, tx, disputePct, 20);
        const whopBaseYr = Math.round((gmv * 0.027 + tx * 0.30) * 12);
        const whopBillingYr = Math.round(gmv * 0.005 * 12);
        const whopIntlYr = Math.round(gmv * intlMult * 12);
        const whopCb = calcProcessorDisputes(gmv, tx, disputePct, 15);
        const whopHiddenYr = whopBillingYr + whopIntlYr + whopCb.drain;
        const whopYr = whopBaseYr + whopHiddenYr;
        const stripeBaseYr = Math.round((gmv * 0.029 + tx * 0.30) * 12);
        const stripeHiddenYr = Math.round(gmv * (0.007 + 0.005 + intlMult) * 12);
        const stripeYr = stripeBaseYr + stripeHiddenYr + stripeCb.drain;
        const paddleYr = Math.round((gmv * 0.05 + tx * 0.50) * 12) + paddleCb.drain;
        const saved = Math.max(0, paddleYr - whopYr);
        const rows = [
          {name: 'Whop Payments', plan: '2.7% + $0.30 base domestic rate', base: '$' + whopBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + whopBillingYr.toLocaleString('en-US') + '/yr Whop Billing (0.5%)' + (whopIntlYr > 0 ? ' + $' + whopIntlYr.toLocaleString('en-US') + '/yr international' : '') + ' + $' + whopCb.drain.toLocaleString('en-US') + '/yr disputes ($15 fee on every dispute; 80% of disputed sales unrecovered). Reserve amount is not published.', total: '$' + whopYr.toLocaleString('en-US') + '/yr', url: '/go/whop', cta: 'View Whop Payments pricing', vendor: 'whop-payments', status: 'Verified', src: 'https://whop.com/sell'},
          {name: 'Stripe (Cards + Billing + Tax)', plan: '2.9% + $0.30 base card rate', base: '$' + stripeBaseYr.toLocaleString('en-US') + '/yr', hidden: '+$' + stripeHiddenYr.toLocaleString('en-US') + '/yr billing/tax + $' + stripeCb.drain.toLocaleString('en-US') + '/yr chargebacks ($15/dispute + 80% unrecovered sales)', total: '$' + stripeYr.toLocaleString('en-US') + '/yr', url: 'https://stripe.com/pricing', cta: 'View Stripe pricing', vendor: 'stripe-payments', status: 'Verified', src: 'https://stripe.com/pricing'},
          {name: 'Paddle (Merchant of Record)', plan: '5.0% + $0.50 all-in MoR rate', base: '$' + Math.round((gmv * 0.05 + tx * 0.50) * 12).toLocaleString('en-US') + '/yr', hidden: 'Global VAT handled + $' + paddleCb.drain.toLocaleString('en-US') + '/yr chargebacks ($20/dispute + 80% unrecovered sales)', total: '$' + paddleYr.toLocaleString('en-US') + '/yr', url: 'https://www.paddle.com/pricing', cta: 'View Paddle pricing', vendor: 'paddle-mor', status: 'Verified', src: 'https://www.paddle.com/pricing'},
          {name: 'Chargeflow (Automated Dispute Recovery)', plan: '25% of recovered disputes ($0/mo fixed)', base: '$0/yr base fee', hidden: 'Pay-on-performance add-on for Stripe/Shopify on disputed volume ($0 fee on unrecovered disputes). The 65% win rate is our planning assumption, not a Chargeflow figure. Adjust it to yours.', total: 'Saves $' + stripeCb.net.toLocaleString('en-US') + '/yr net', url: 'https://www.chargeflow.io/', cta: 'View Chargeflow pricing', vendor: 'chargeflow', status: 'Verified', src: 'https://www.chargeflow.io/pricing', ctaLocation: 'table-row'}
        ];
        const spMathText = 'Charges/mo = GMV / $50 = ' + tx.toLocaleString('en-US') + '. Disputes/yr = ' + tx.toLocaleString('en-US') + ' x 12 x ' + disputePct.toFixed(2) + '% = ' + stripeCb.disputes.toLocaleString('en-US') + '. Disputed sales = $' + stripeCb.disputed.toLocaleString('en-US') + '. Unrecovered at a 20% manual win rate (80%) = $' + stripeCb.unrecovered.toLocaleString('en-US') + '. Stripe dispute fees = ' + stripeCb.disputes.toLocaleString('en-US') + ' x $15 = $' + stripeCb.fees.toLocaleString('en-US') + '. Stripe annual chargeback line = $' + stripeCb.drain.toLocaleString('en-US') + '. Paddle dispute fees = ' + paddleCb.disputes.toLocaleString('en-US') + ' x $20 = $' + paddleCb.fees.toLocaleString('en-US') + '. Paddle annual chargeback line = $' + paddleCb.drain.toLocaleString('en-US') + '.';
        customSummaryHtml = '<div class="summary-card result-card card-lowest"><div class="summary-label">Lowest Year-1 cost: Whop Payments</div><div class="summary-metric">$' + whopYr.toLocaleString('en-US') + ' / yr</div><div class="summary-scenario">Based on $' + gmv.toLocaleString('en-US') + '/mo GMV</div><div class="summary-breakdown">' + rows[0].hidden + '.</div><div class="summary-actions"><a class="btn-cta" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="summary-card">View Whop Payments pricing &rarr;</a></div></div>'
          + '<div class="summary-card result-card card-highest"><div class="summary-label">Stripe / Paddle hidden cost breakdown</div><div class="summary-metric">$' + stripeYr.toLocaleString('en-US') + ' / yr Stripe</div><div class="summary-scenario">Based on $' + gmv.toLocaleString('en-US') + '/mo GMV and a ' + disputePct.toFixed(2) + '% dispute rate</div><div class="summary-breakdown">Stripe chargeback line $' + stripeCb.drain.toLocaleString('en-US') + '/yr ($15/dispute + 80% unrecovered). Paddle chargeback line $' + paddleCb.drain.toLocaleString('en-US') + '/yr ($20/dispute + 80% unrecovered). Paddle all-in $' + paddleYr.toLocaleString('en-US') + '/yr.</div><p class="summary-caveat">Dispute fees sit on top of the processing rate, and 80% of disputed sales stay lost at a 20% manual win rate.</p><details class="math-drawer"><summary>Show calculation</summary><div class="math-drawer-body">' + spMathText + '</div></details></div>'
          + '<div class="summary-card result-card card-lowest"><div class="summary-label">Dispute recovery: Chargeflow pay-on-performance</div><div class="summary-metric">$' + stripeCb.net.toLocaleString('en-US') + ' net / yr</div><div class="summary-scenario">25% success fee, $0/mo fixed</div><div class="summary-breakdown">Gross recovered $' + stripeCb.recovered.toLocaleString('en-US') + ' minus a $' + stripeCb.successFee.toLocaleString('en-US') + ' success fee.</div><details class="math-drawer"><summary>Show calculation</summary><div class="math-drawer-body">65% of $' + stripeCb.disputed.toLocaleString('en-US') + ' = $' + stripeCb.recovered.toLocaleString('en-US') + '. Success fee 25% = $' + stripeCb.successFee.toLocaleString('en-US') + '. Net recovered = $' + stripeCb.net.toLocaleString('en-US') + '. </div></details><div class="summary-actions"><a id="sp-cf-cta" class="btn-secondary" href="https://www.chargeflow.io/" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="chargeflow" data-cta-location="summary-card">Recover $' + stripeCb.net.toLocaleString('en-US') + '/yr net with Chargeflow &rarr;</a><a class="summary-audit-link" href="../../chargeback-fee-and-recovery-calculator/">Open the full chargeback calculator &rarr;</a></div></div>';
        """,
        "faqs": [
            ("When is Paddle cheaper than Stripe in 2026?", "Paddle's 5% + $0.50 all-in Merchant of Record rate covers global VAT remittance and compliance liability, which can save accounting overhead for micro-SaaS teams selling globally, though Stripe (3.6%–4.1% + $0.30) and Whop (2.7% + $0.30) leave higher net revenue."),
            ("Can you export subscriber card tokens from Paddle to Stripe or Whop?", "Paddle owns the merchant-of-record relationship, so migrating off Paddle requires support-assisted token migration and freezes if an account is terminated for risk.")
        ]
    }
]


def existing_modified(rel):
    path = os.path.join(PUBLIC_DIR, rel)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        html = handle.read()
    match = re.search(r'property="article:modified_time" content="([^"]+)"', html)
    return match.group(1) if match else None


def build_all():
    for p in PAGES:
        listener_ids = ["p-slider", "p-select"] + p.get("extra_listener_ids", [])
        listener_js = ", ".join("'" + i + "'" for i in listener_ids)
        controls = f"""
        <div class="wb-control-item">
          <label class="wb-control-label" for="p-slider">{p["ctrl_label"]}</label>
          <div class="wb-slider-row wb-slider-row-wide">
            <input type="range" id="p-slider" min="{p["ctrl_min"]}" max="{p["ctrl_max"]}" step="{p["ctrl_step"]}" value="{p["ctrl_val"]}" aria-label="{p["ctrl_label"]}" data-track="calculator-control" data-control="primary-slider" />
            <span class="wb-slider-val" id="p-slider-val">{p["ctrl_val"]} {p["ctrl_unit"]}</span>
          </div>
        </div>
        <div class="wb-control-item">
          <div class="control-group">
            <label for="p-select">{p["opt_label"]}</label>
            <select id="p-select" data-track="calculator-control" data-control="primary-select">
              <option value="{p["opt1_val"]}" selected>{p["opt1_text"]}</option>
              <option value="{p["opt2_val"]}">{p["opt2_text"]}</option>
            </select>
          </div>
        </div>
        {p.get("extra_controls", "")}
"""
        shell = render_workbench(
            controls,
            cta_href=p["winner_url"],
            cta_label=p["winner_cta"],
            cta_vendor=p["winner_vendor"],
        )
        for old, new in p.get("shell_replacements", []):
            if old not in shell:
                raise SystemExit("missing shell text on %s: %s" % (p["rel"], old))
            shell = shell.replace(old, new, 1)
        hero_extra = p.get("hero_extra", "")
        summary_html = p.get("summary_html", "")
        body = f"""
<section class="hero editorial-hero editorial-hero-wrap">
  <h1>{p["h1"]}</h1>
  <p class="lead">{p["lead"]}</p>
{hero_extra}</section>
{shell}
<section aria-label="Comparison">
  <div class="summary-strip" id="{p["summary_id"]}">{summary_html}</div>
  {p.get("after_summary_html", "")}
  {p.get("extra_html", "")}
  <div class="table-wrap editorial-gap-table mobile-cards">
    <table>
      <thead>
        <tr>
          <th>Platform</th>
          <th>Advertised Plan</th>
          <th>Base Cost</th>
          <th>Hidden Cost Highlight</th>
          <th>True Year-1 Cost</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody id="p-tbody"></tbody>
    </table>
  </div>
</section>

<script>
{p.get("extra_script", "")}
{WORKBENCH_JS}
function runPageCalc() {{
  var customSummaryHtml;
  {p["js_logic"].replace("__PD_PREMIUM_ANNUAL__", PD_PREMIUM_ANNUAL).replace("__PD_PREMIUM_LABEL__", PD_PREMIUM_LABEL)}
  var lowestPick = (typeof lowestRow !== 'undefined' && lowestRow) ? lowestRow : rows[0];
  document.getElementById('{p["summary_id"]}').innerHTML = (typeof customSummaryHtml === 'string' && customSummaryHtml) ? customSummaryHtml : `
    <div class="summary-card result-card card-lowest">
      <div class="summary-label">Lowest modeled cost</div>
      <div class="summary-metric">${{lowestPick.total}}</div>
      <div class="summary-scenario"><strong>${{lowestPick.name}}</strong> &middot; Based on ${{document.getElementById('p-slider-val').textContent}}</div>
      <div class="summary-actions">
        <a href="${{lowestPick.url}}" target="_blank" rel="noopener" class="btn-cta" data-track="vendor-cta" data-vendor="${{lowestPick.vendor}}" data-cta-location="subpage-summary">${{lowestPick.cta}} &rarr;</a>
      </div>
    </div>
  `;
  document.getElementById('p-tbody').innerHTML = rows.map(r => `
    <tr>
      <td data-label="Platform"><strong>${{r.name}}</strong><br><span class="status-pill status-verified">${{r.status}}</span> &middot; <a href="${{r.src}}" target="_blank" rel="noopener" class="source-link">Verified source</a></td>
      <td data-label="Advertised Plan">${{r.plan}}</td>
      <td data-label="Base Cost">${{r.base}}</td>
      <td data-label="Hidden Cost Highlight"><span style="color:var(--warn); font-weight:600;">Hidden Cost Highlight:</span> ${{r.hidden}}${{r.heldDisplay ? '<div>Cash held for 180 days: ' + r.heldDisplay + '. This is not part of the Year-1 cost.</div>' : ''}}</td>
      <td data-label="True Year-1 Cost"><strong>${{r.total}}</strong></td>
      <td data-label="Action"><a href="${{r.url}}" target="_blank" rel="noopener" class="btn-secondary" data-track="vendor-cta" data-vendor="${{r.vendor}}" data-cta-location="${{r.ctaLocation || 'subpage-table'}}">${{r.cta}} &rarr;</a></td>
    </tr>
  `).join('');
  (function () {{
    function firstMoney(s) {{
      var m = String(s || '').replace(/,/g, '').match(/\\$([0-9]+(?:\\.[0-9]+)?)/);
      return m ? Number(m[1]) : 0;
    }}
    function rowGap(r) {{
      var sticker = firstMoney(r.base);
      var total = firstMoney(r.total);
      return Math.max(Math.max(0, total - sticker), firstMoney(r.hidden));
    }}
    var pool = rows.filter(function (r) {{ return !/^saves/i.test(String(r.total || '')); }});
    var h1el = document.querySelector('h1');
    var h1 = h1el ? (h1el.textContent || '') : '';
    var named = pool.filter(function (r) {{
      return String(r.name || '').split(/[^A-Za-z0-9]+/).some(function (w) {{
        return w.length > 3 && h1.indexOf(w) !== -1;
      }});
    }});
    var candidates = named.length ? named : pool;
    var focus = candidates[0] || rows[0];
    var bestGap = -1;
    var bestTotal = -1;
    candidates.forEach(function (r) {{
      var g = rowGap(r);
      var t = firstMoney(r.total);
      if (g > bestGap || (g === bestGap && t > bestTotal)) {{
        bestGap = g;
        bestTotal = t;
        focus = r;
      }}
    }});
    var unknownFocus = !/\\$[0-9]/.test(String(focus.total || '')) && /unknown|not published|custom/i.test(String(focus.total || '') + ' ' + String(focus.plan || ''));
    var sticker = firstMoney(focus.base);
    var total = firstMoney(focus.total);
    var hidden = Math.max(Math.max(0, total - sticker), firstMoney(focus.hidden));
    var shown = Math.max(total, sticker + hidden);
    var math = '<div class="calc-math-list">' + rows.map(function (r) {{
      return '<div class="calc-math-row"><span class="calc-math-label"><strong>' + r.name + '</strong><span class="calc-math-formula">' + r.plan + ' · ' + r.hidden + '</span></span><span class="calc-math-val">' + r.total + '</span></div>';
    }}).join('') + '</div>';
    if (typeof window.saasbillApplyWorkbench === 'function') {{
      window.saasbillApplyWorkbench({{
        product: focus.name,
        sticker: sticker,
        hidden: hidden,
        total: shown,
        unknownPrice: unknownFocus,
        unknownLabel: 'unknown',
        unknownNote: String(focus.name || 'This plan') + ' price is unknown.',
        baseLabel: String(focus.plan || ''),
        hiddenLabel: String(focus.hidden || '').replace(/<[^>]+>/g, ''),
        mathHtml: math,
        bestHtml: '<strong>Lowest Year-1 cost:</strong> ' + lowestPick.name + ' at ' + lowestPick.total + '.',
        ctaHref: lowestPick.url,
        ctaLabel: lowestPick.cta,
        ctaVendor: lowestPick.vendor
      }});
    }}
  }})();
  if (typeof window.trackSaaSBillEvent === 'function') window.trackSaaSBillEvent('result_rendered', {{ page: '{p["slug"]}' }});
}}
[{listener_js}].forEach(id => {{
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener('input', runPageCalc);
  el.addEventListener('change', runPageCalc);
}});
runPageCalc();
</script>
"""
        touched = {
            "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
            "pricing/docusign-envelope-allowance-and-api-overage-calculator/index.html",
            "pricing/gong-io-platform-fee-and-seat-minimum-calculator/index.html",
            "exit/paypal-180-day-permanent-limitation-fund-recovery/index.html",
            "faq/intercom-fin-ai-cost-calculator/index.html",
            "faq/stripe-vs-paddle-true-cost/index.html",
            "compare/close-crm-vs-hubspot-sales-hub-5-to-20-reps/index.html",
            "faq/does-hubspot-charge-onboarding-fees-2026/index.html",
        }
        render_page(
            p["rel"],
            p["title"],
            p["desc"],
            p["slug"],
            body,
            faqs=p["faqs"],
            published_date=p.get("published"),
            modified_datetime=p.get("modified") or ("2026-11-30T00:00:00+00:00" if p["rel"] in touched else existing_modified(p["rel"])),
        )


if __name__ == "__main__":
    build_all()
