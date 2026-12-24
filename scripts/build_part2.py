import os
import json
from layout import render_page, load_data, PUBLIC_DIR, SITE_ORIGIN, render_pipedrive_close_cost_pages, wrap_calculator_shell

TOOLS, AFFILIATES = load_data()

# ---------------------------------------------------------
# Page 3: Stripe, Shopify Payments & Paddle Payout Holds
# ---------------------------------------------------------
p3_body = """
<section class="hero">
  <h1>Stripe froze your funds?</h1>
  <p class="lead">On $50,000 a month, a 25% rolling reserve plus a 15% capital repayment holds $20,000 before expenses (25% is $12,500 and 15% is $7,500).</p>
  <div class="geo-direct-answer">
    <p><strong>The short version:</strong> That reserve in these examples runs 90 to 180 days, and a payout hold runs 120 to 180 days. With Stripe you can export card tokens. With Paddle (5% + $0.50) you cannot. Whop's card rate is 2.7% + $0.30.</p>
  </div>
</section>

<section class="calc-box">
  <h2 style="margin-top:0;">Simulate a rolling reserve &amp; capital loan cashflow squeeze</h2>
  <p style="color:var(--muted); margin-bottom:20px; font-size:0.95rem;">The sliders start at $50,000 a month, a 25% reserve, and a 15% capital repayment.</p>
  <div class="calc-grid">
    <div class="control-group">
      <label for="gm-rev">Monthly gross processing volume: $<span class="val-pill" id="gm-rev-val">50,000</span></label>
      <input class="wb-range" type="range" id="gm-rev" min="5000" max="500000" step="5000" value="50000" />
    </div>
    <div class="control-group">
      <label for="gm-res">Processor rolling reserve: <span class="val-pill" id="gm-res-val">25</span>%</label>
      <input class="wb-range" type="range" id="gm-res" min="0" max="50" step="5" value="25" />
    </div>
    <div class="control-group">
      <label for="gm-cap">Capital loan repayment deduction: <span class="val-pill" id="gm-cap-val">15</span>%</label>
      <input class="wb-range" type="range" id="gm-cap" min="0" max="30" step="1" value="15" />
    </div>
    <div class="control-group">
      <label for="res-dispute-rate">Dispute / chargeback rate: <span class="val-pill" id="res-dispute-rate-val">0.65</span>%</label>
      <input class="wb-range" type="range" id="res-dispute-rate" min="0.1" max="2.0" step="0.05" value="0.65" data-track="calculator-control" data-control="dispute-rate" />
    </div>
  </div>
  <div id="hold-summary" class="summary-strip" aria-live="polite" hidden></div>
  <div id="reserve-output" class="summary-strip" style="display:none;"></div>
  <div id="res-output" aria-live="polite"></div>
  <p class="summary-interpretation"><strong>How to read this comparison:</strong> Payment processors do not have a single fixed-price &ldquo;winner&rdquo;. Your actual take rate and cashflow exposure depend on monthly volume, average order value, international card mix, and whether you require a Merchant of Record for global VAT/sales tax.</p>
</section>

<section>
  <h2>Token portability &amp; reserve comparison: Processor vs. Merchant of Record</h2>
  <p class="section-tldr">A Merchant of Record keeps the card vault. Whop can route across processors, and it can also hold reserves for up to 180 days. Chargeflow responds to disputes after they are filed.</p>
  <div class="table-wrap mobile-cards">
    <table>
      <caption>Fees at $50,000 a month and 1,000 charges, 30% international cards. Dispute cost is a fee on every dispute plus 80% of disputed sales (a 20% win-rate assumption) at a 0.65% dispute rate. Checked 30 Nov 2026.</caption>
      <thead>
        <tr>
          <th>Provider</th>
          <th>Estimated Monthly Processing Fees ($50k/mo Ex.)</th>
          <th>Potential Funds Temporarily Held (25% Reserve Scenario)</th>
          <th>Who Owns Subscriber Card Tokens?</th>
          <th>Official Pricing</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td data-label="Provider">
            <strong>Stripe</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://stripe.com/pricing" target="_blank" rel="noopener">Stripe pricing &amp; reserves &nearr;</a></div>
          </td>
          <td data-label="Est. Monthly Processing Fees" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$2,683 / mo<div style="font-size:0.8rem; color:var(--muted); font-family:var(--sans);">$1,750 list (2.9% + $0.30) + $350 Billing + $225 international cards + $358 disputes</div></td>
          <td data-label="Potential Funds Temporarily Held"><strong>$12,500 / mo temporarily held</strong><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">If 25% rolling reserve triggers (held 90&ndash;180 days, not a fee)</div></td>
          <td data-label="Token Ownership"><span class="badge badge-low">Merchant owns tokens</span><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">PGP-encrypted card token export available unless terminated for fraud</div></td>
          <td data-label="Official Pricing"><div class="cta-stack"><a class="btn-secondary" href="https://stripe.com/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="stripe-payments" data-cta-location="table-row">View Stripe pricing &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Provider">
            <strong>Paddle (Merchant of Record)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://www.paddle.com/pricing" target="_blank" rel="noopener">Paddle pricing &amp; terms &nearr;</a></div>
          </td>
          <td data-label="Est. Monthly Processing Fees" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$3,390 / mo<div style="font-size:0.8rem; color:var(--muted); font-family:var(--sans);">$3,000 all-in (5% + $0.50). No separate FX spread. + $390 disputes ($20 fee on every dispute)</div></td>
          <td data-label="Potential Funds Temporarily Held"><strong>$12,500 / mo temporarily held</strong><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">If 25% payout hold triggers on risk review (not a fee)</div></td>
          <td data-label="Token Ownership"><span class="badge badge-high">Locked by Paddle</span><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">Paddle is seller of record; tokens cannot be exported if terminated</div></td>
          <td data-label="Official Pricing"><div class="cta-stack"><a class="btn-secondary" href="https://www.paddle.com/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="paddle-mor" data-cta-location="table-row">View Paddle pricing &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Provider">
            <strong>Lemon Squeezy (MoR by Stripe)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://www.lemonsqueezy.com/pricing" target="_blank" rel="noopener">Lemon Squeezy pricing &nearr;</a></div>
          </td>
          <td data-label="Est. Monthly Processing Fees" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$3,833 / mo<div style="font-size:0.8rem; color:var(--muted); font-family:var(--sans);">$3,000 list (5% + $0.50) + $250 subscription + $225 international + $358 disputes</div></td>
          <td data-label="Potential Funds Temporarily Held"><strong>$12,500 / mo temporarily held</strong><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">If 25% reserve triggers under underlying Stripe risk rules (not a fee)</div></td>
          <td data-label="Token Ownership"><span class="badge badge-medium">MoR vault (Stripe-backed)</span></td>
          <td data-label="Official Pricing"><div class="cta-stack"><a class="btn-secondary" href="https://www.lemonsqueezy.com/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="lemon-squeezy" data-cta-location="table-row">View Lemon Squeezy pricing &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Provider">
            <strong>Whop Payments &amp; Orchestration</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Source: <a href="https://whop.com/sell" target="_blank" rel="noopener">Whop Payments &nearr;</a></div>
          </td>
          <td data-label="Est. Monthly Processing Fees" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$2,483 / mo<div style="font-size:0.8rem; color:var(--muted); font-family:var(--sans);">$1,650 list (2.7% + $0.30) + $250 Whop Billing (0.5%) + $225 international + $358 disputes. Optional 0.8% orchestration ($400) is not included.</div></td>
          <td data-label="Potential Funds Temporarily Held"><strong>Not published</strong><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">Whop can hold reserves for up to 180 days. This row does not treat that as $0.</div></td>
          <td data-label="Token Ownership"><span class="badge badge-low">White-glove migration</span><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">Supports switching from Paddle, Lemon Squeezy, Shopify &amp; Gumroad</div></td>
          <td data-label="Official Pricing"><div class="cta-stack"><a class="btn-secondary" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="table-row">View Whop Payments pricing &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Provider">
            <strong>Chargeflow (Dispute Shield)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://www.chargeflow.io/pricing" target="_blank" rel="noopener">Chargeflow pricing &nearr;</a></div>
          </td>
          <td data-label="Est. Monthly Processing Fees" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$634 / yr<div style="font-size:0.8rem; color:var(--muted); font-family:var(--sans);">25% of $2,535 recovered. No monthly platform fee. Recovered is 65% of $3,900 disputed, a planning assumption.</div></td>
          <td data-label="Potential Funds Temporarily Held"><strong>Does not set the reserve</strong><div style="font-size:0.8rem; color:var(--muted); margin-top:4px;">Chargeflow fights disputes after they are filed. A won dispute still counts toward the dispute rate.</div></td>
          <td data-label="Token Ownership"><span class="badge badge-low">Plugs into Stripe / Shopify</span></td>
          <td data-label="Official Pricing"><div class="cta-stack"><a class="btn-secondary" href="https://www.chargeflow.io/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="chargeflow" data-cta-location="table-row">View Chargeflow pricing &rarr;</a></div></td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>What contract terms &amp; reserve docs say when an account is frozen</h2>
  <div class="evidence-box">
    <strong>Why a Merchant of Record termination locks card tokens</strong>
    <p style="margin-top:6px;">With a Merchant of Record (Paddle or Lemon Squeezy), the MoR is the legal seller of record. Their entity appears on the customer’s bank statement, holds the tax registrations, and owns the payment vault, which means card tokens cannot be exported to your own Stripe account if the MoR terminates your agreement.</p>
    <cite>Source: <a href="https://www.paddle.com/legal/terms" target="_blank" rel="noopener">Paddle Legal Terms &amp; Merchant of Record Structure</a></cite>
  </div>
  <div class="evidence-box">
    <strong>Stripe rolling reserves &amp; card-network dispute thresholds</strong>
    <p style="margin-top:6px;">Stripe can apply a rolling reserve or a fixed reserve. Stripe does not publish a dispute-rate number that triggers a reserve. 0.75% is a commonly cited monitoring level for excessive dispute activity, the same line named on the Radar page. Won disputes still count.</p>
    <cite>Source: <a href="https://docs.stripe.com/reserves" target="_blank" rel="noopener">Stripe Documentation &ndash; How Rolling and Fixed Reserves Work</a></cite>
  </div>
</section>

<script>
function calcReserveDisputes(rev, disputePct) {
  const disputesYr = Math.round((rev / 100) * (disputePct / 100) * 12);
  const disputed = disputesYr * 100;
  const fees = disputesYr * 15;
  const prep = disputesYr * 30;
  const drain = disputed + fees + prep;
  const recovered = Math.round(disputed * 0.65);
  const successFee = Math.round(recovered * 0.25);
  const netRecovered = recovered - successFee;
  return { disputesYr: disputesYr, disputed: disputed, fees: fees, prep: prep, drain: drain, recovered: recovered, successFee: successFee, netRecovered: netRecovered };
}
function updateReserveSim() {
  const rev = parseInt(document.getElementById('gm-rev').value, 10);
  const resPct = parseInt(document.getElementById('gm-res').value, 10);
  const capPct = parseInt(document.getElementById('gm-cap').value, 10);
  const disputePct = parseFloat(document.getElementById('res-dispute-rate').value);
  document.getElementById('gm-rev-val').textContent = rev.toLocaleString();
  document.getElementById('gm-res-val').textContent = resPct;
  document.getElementById('gm-cap-val').textContent = capPct;
  document.getElementById('res-dispute-rate-val').textContent = disputePct.toFixed(2);
  const cb = calcReserveDisputes(rev, disputePct);
  const reserveAt25 = Math.round(rev * 0.25);
  const procFee = Math.round(rev * 0.029);
  const frozenMo = Math.round(rev * (resPct / 100));
  const loanDed = Math.round(rev * (capPct / 100));
  const tempHeld = frozenMo + loanDed;
  const netCash = Math.max(0, rev - procFee - tempHeld);
  const frozen90Days = frozenMo * 3;
  const heldPct = rev > 0 ? Math.round((tempHeld / rev) * 100) : 0;
  const scenarioLine = `Based on $${rev.toLocaleString()}/mo gross volume, ${resPct}% rolling reserve, ${capPct}% capital loan deduction, ${disputePct.toFixed(2)}% dispute rate`;
  const trigger = disputePct >= 0.75
    ? 'This ' + disputePct.toFixed(2) + '% dispute rate is at or above 0.75%, a commonly cited monitoring level. Stripe does not publish a reserve trigger. A 25% rolling reserve on this volume is $' + reserveAt25.toLocaleString() + '/mo.'
    : 'This ' + disputePct.toFixed(2) + '% dispute rate is under 0.75%, a commonly cited monitoring level. Stripe does not publish a reserve trigger.';
  const cardsHtml = `
    <div class="summary-card result-card card-highest">
      <div class="summary-label">Processor reserve and dispute drain</div>
      <div class="summary-metric">$${frozenMo.toLocaleString()} / mo held</div>
      <div class="summary-scenario">${scenarioLine}</div>
      <div class="summary-breakdown">$${frozenMo.toLocaleString()}/mo in a ${resPct}% reserve, plus $${cb.drain.toLocaleString()}/yr dispute drain (${cb.disputesYr.toLocaleString()} disputes: $${cb.disputed.toLocaleString()} disputed + $${cb.fees.toLocaleString()} fees + $${cb.prep.toLocaleString()} prep).</div>
      <p class="summary-caveat">The reserve withholds ${heldPct}% of gross payouts ($${tempHeld.toLocaleString()}/mo including the capital deduction) and is a cash hold, not a fee. ${trigger}</p>
      <details class="math-drawer">
        <summary>Show calculation</summary>
        <div class="math-drawer-body">Reserve = ${resPct}% x $${rev.toLocaleString()} = $${frozenMo.toLocaleString()}/mo. Capital deduction = ${capPct}% x $${rev.toLocaleString()} = $${loanDed.toLocaleString()}/mo. Orders/mo = volume / $100. Disputes/yr = orders/mo x ${disputePct.toFixed(2)}% x 12 = ${cb.disputesYr.toLocaleString()}. Disputed sales $${cb.disputed.toLocaleString()} + fees $${cb.fees.toLocaleString()} + prep $${cb.prep.toLocaleString()} = $${cb.drain.toLocaleString()}/yr.</div>
      </details>
    </div>
    <div class="summary-card result-card card-lowest best-card">
      <div class="summary-label">Chargeflow + Whop failover stack</div>
      <div class="summary-metric">$${netCash.toLocaleString()} / mo net</div>
      <div class="summary-scenario">${scenarioLine}</div>
      <div class="summary-breakdown">$${rev.toLocaleString()} gross minus $${procFee.toLocaleString()} processing (2.9%) minus $${tempHeld.toLocaleString()} temporarily held = $${netCash.toLocaleString()} net. Chargeflow keeps $${cb.netRecovered.toLocaleString()}/yr after a 25% success fee.</div>
      <details class="math-drawer">
        <summary>Show calculation</summary>
        <div class="math-drawer-body">Net payout = $${rev.toLocaleString()} - $${procFee.toLocaleString()} - $${frozenMo.toLocaleString()} reserve - $${loanDed.toLocaleString()} capital = $${netCash.toLocaleString()}/mo. Chargeflow: 65% of $${cb.disputed.toLocaleString()} = $${cb.recovered.toLocaleString()} recovered, minus 25% ($${cb.successFee.toLocaleString()}) = $${cb.netRecovered.toLocaleString()} net. $0 monthly fee. The 65% win rate is our planning assumption, not a Chargeflow figure. Adjust it to yours. Whop is the multi-processor failover if one rail freezes.</div>
      </details>
      <div class="summary-actions">
        <a class="btn-cta" href="https://www.chargeflow.io/" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="chargeflow" data-cta-location="summary-card">Review Chargeflow on $${cb.netRecovered.toLocaleString()}/yr net recovered &rarr;</a>
        <a class="btn-secondary" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="summary-card">View Whop Payments pricing &rarr;</a>
        <a class="summary-audit-link" href="../../chargeback-fee-and-recovery-calculator/">Open the full chargeback calculator &rarr;</a>
      </div>
    </div>
    <div class="summary-card result-card card-trap">
      <div class="summary-label">Paddle MoR token lock-in</div>
      <div class="summary-metric">Tokens stay with Paddle</div>
      <div class="summary-scenario">Based on Paddle as merchant of record versus Stripe token export</div>
      <div class="summary-breakdown">Stripe can export PGP-encrypted card tokens. Paddle is the seller of record, so the vault cannot move with you if the account is closed.</div>
      <details class="math-drawer">
        <summary>Show calculation</summary>
        <div class="math-drawer-body">At $50,000/mo and 1,000 charges the comparison table uses $2,683/mo in Stripe fees with portable tokens, and $3,390/mo in Paddle fees with a non-exportable vault. Paddle's 5% + $0.50 price has no separate FX line. A reserve or termination on the MoR does not hand the card tokens back. Stripe's export is unavailable if the account is terminated for fraud.</div>
      </details>
      <div class="summary-actions">
        <a class="btn-secondary" href="https://www.paddle.com/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="paddle-mor" data-cta-location="summary-card">View Paddle pricing &rarr;</a>
      </div>
    </div>
  `;
  const holdEl = document.getElementById('hold-summary');
  if (holdEl) holdEl.innerHTML = '';
  const resEl = document.getElementById('reserve-output');
  if (resEl) resEl.innerHTML = '';
  const out = document.getElementById('res-output');
  if (out) out.innerHTML = '<div class="summary-strip">' + cardsHtml + '</div>';
  if (typeof window.saasbillApplyWorkbench === 'function') {
    window.saasbillApplyWorkbench({
      product: 'Processing plus dispute drain',
      sticker: procFee * 12,
      hidden: cb.drain,
      total: procFee * 12 + cb.drain,
      baseLabel: '2.9% card processing over 12 months',
      hiddenLabel: 'Dispute fees, lost sales, and evidence prep',
      bestHtml: '<strong>Cash hold:</strong> $' + tempHeld.toLocaleString() + '/mo is withheld. It is not a fee.',
      ctaHref: 'https://www.chargeflow.io/',
      ctaLabel: 'View Chargeflow pricing',
      ctaVendor: 'chargeflow'
    });
  }
  if (typeof window.trackSaaSBillEvent === 'function') window.trackSaaSBillEvent('result_rendered', { page: 'reserve-simulator', rev: rev, resPct: resPct, disputePct: disputePct });
}
['gm-rev', 'gm-res', 'gm-cap', 'res-dispute-rate'].forEach(id => document.getElementById(id).addEventListener('input', updateReserveSim));
updateReserveSim();
</script>
"""

p3_faqs = [
    ("How long can Stripe, PayPal, or Shopify Payments hold funds after an account freeze?", "Stripe, PayPal, and Shopify Payments typically hold funds for 120 to 180 days following an account termination or permanent limitation to cover potential customer chargeback windows, or impose a 25% rolling reserve for 90 to 180 days."),
    ("Can you export subscriber credit card tokens if Paddle terminates your account?", "No. Because Paddle operates as a Merchant of Record (MoR), Paddle is the legal seller of record and owns the card vault. If Paddle terminates your account following a risk review, you cannot re-tokenize or export subscriber cards, and every customer must manually re-enter their payment details on your new processor."),
    ("What dispute rate makes Stripe place a reserve?", "Stripe does not publish one. 0.75% is a commonly cited monitoring level for excessive dispute activity. Chargeflow fights disputes after they are filed, and a won dispute still counts toward the rate. Whop's card rate is 2.7% + $0.30, Whop Billing adds 0.5% on recurring volume, and Whop can hold reserves for up to 180 days.")
]

render_page(
    "exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html",
    "Stripe froze your funds? 25% holds – saasbill.io",
    "On $50,000 a month, a 25% reserve plus a 15% capital repayment holds $20,000. Example holds run 90 to 180 days.",
    "/exit/stripe-shopify-paddle-frozen-funds-alternatives/",
    wrap_calculator_shell(p3_body),
    faqs=p3_faqs
)

# ---------------------------------------------------------
# Page 4: Monday CRM vs Pipedrive vs HubSpot (3-Seat Minimum Math)
# ---------------------------------------------------------
# Pipedrive prices come from data/crm_pricing.json (annual billing, verified
# on pipedrive.com/en/pricing). Tokens like __PD_GROWTH__ are filled below.
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "crm_pricing.json")) as _f:
    _PD = json.load(_f)["pipedrive"]
PD_LITE = _PD["plans"]["lite"]["annual"]
PD_GROWTH = _PD["plans"]["growth"]["annual"]
PD_LITE_LABEL = _PD["plans"]["lite"]["label"]
PD_VERIFIED = _PD["plans"]["growth"]["verified_date"]
_pd_month, _pd_day, _pd_year = __import__("datetime").date.fromisoformat(PD_VERIFIED).strftime("%b %d %Y").split()
PD_VERIFIED_HUMAN = "%s %d, %s" % (_pd_month, int(_pd_day), _pd_year)


def _fill_pd(text):
    return (text.replace("__PD_LITE_LABEL__", PD_LITE_LABEL)
                .replace("__PD_LITE__", str(PD_LITE))
                .replace("__PD_GROWTH_3__", str(3 * PD_GROWTH))
                .replace("__PD_GROWTH__", str(PD_GROWTH))
                .replace("__PD_LITE_YEAR__", str(PD_LITE * 12))
                .replace("__PD_VERIFIED__", PD_VERIFIED_HUMAN))


p4_body = """
<section class="hero editorial-hero editorial-hero-wrap">
  <h1>Pipedrive vs Monday CRM cost 2026</h1>
  <p class="lead">For 1 user, Pipedrive Lite is $__PD_LITE__ a month billed annually ($__PD_LITE_YEAR__ a year). monday CRM Basic bills a 3-seat minimum at $12 a seat, so 1 user is $36 a month ($432 a year).</p>
  <p class="src-cluster"><a class="src-link" href="https://www.pipedrive.com/en/pricing" target="_blank" rel="noopener">Pipedrive pricing</a> <span class="src-date">Accessed 29 Nov 2026.</span> <a class="src-link" href="https://monday.com/crm/pricing" target="_blank" rel="noopener">monday CRM pricing</a> <span class="src-date">Accessed 30 Nov 2026.</span></p>
  <div class="cta-stack">
    <a class="btn-cta" href="/go/pipedrive" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="pipedrive" data-cta-location="hero">See Pipedrive pricing &rarr;</a>
  </div>
  <p class="summary-caveat">To check the current plan on the vendor page.</p>
  <p class="summary-caveat"><a class="footer-disclosure" href="../../index.html#methodology">Some links are affiliate links. They never change the math.</a></p>
</section>

<section class="calc-box">
  <h2 style="margin-top:0;">Compare seat-bucket pricing for 1 to 15 users</h2>
  <p style="color:var(--muted); margin-bottom:20px; font-size:0.95rem;">monday CRM sells seats in fixed buckets of <strong>3, 5, 10, and 15 seats</strong>. Adding a 4th user jumps your bill from 3 seats to 5 seats (+67%); adding a 6th user jumps your bill from 5 seats to 10 seats (+100%).</p>
  <div class="calc-grid">
    <div class="control-group">
      <label for="sm-users">Actual team members needing CRM access: <span class="val-pill" id="sm-users-val">1</span> user(s)</label>
      <input class="wb-range" type="range" id="sm-users" min="1" max="15" value="1" />
    </div>
    <div class="control-group">
      <label for="sm-tier">Plan tier comparison</label>
      <select id="sm-tier">
        <option value="entry" selected>Basic ($12/seat billed annually, $18 billed monthly)</option>
        <option value="standard">Standard ($17/seat billed annually, $25 billed monthly)</option>
      </select>
    </div>
  </div>
  <div id="sm-summary" class="summary-strip" aria-live="polite">
    <div class="summary-card card-lowest">
      <div class="summary-label">Lowest Year-1 cost</div>
      <div class="summary-metric">$168 / yr (Pipedrive)</div>
      <div class="summary-scenario">1 user, Basic tier, annual billing. monday CRM Basic is $432 for the 3-seat minimum.</div>
      <div class="summary-actions"><a class="btn-cta" href="/go/pipedrive" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="pipedrive" data-cta-location="summary-card">See Pipedrive pricing &rarr;</a></div>
    </div>
  </div>
  <p class="summary-interpretation"><strong>How to read this comparison:</strong> Lowest cost depends on whether your team size lands on a 1:1 seat count (1, 2, 4, 6&ndash;9 users) or cleanly matches monday CRM&rsquo;s 3, 5, 10, or 15-seat buckets.</p>
  <p class="summary-interpretation"><a href="../close-vs-pipedrive-year-1-cost-calculator/" data-track="internal-audit">Comparing only Close and Pipedrive? Include calling costs &rarr;</a></p>
  <div class="table-wrap mobile-cards">
    <table>
      <caption>monday CRM prices checked 30 Nov 2026. Pipedrive annual prices checked __PD_VERIFIED__. HubSpot Sales Hub dollars were not readable on 29 Nov 2026, so that row stays unknown. HubSpot figures elsewhere on this site were last verified 25 Oct 2026.</caption>
      <thead>
        <tr>
          <th>CRM Platform</th>
          <th>Advertised Price / Seat</th>
          <th>Billed Seats</th>
          <th>Effective Cost Per Actual User</th>
          <th>Total Annual Bill (USD)</th>
          <th>Compare</th>
        </tr>
      </thead>
      <tbody id="sm-tbody"></tbody>
    </table>
  </div>
</section>

<section>
  <h2>Who should pick which</h2>
  <ul class="key-list">
    <li>1 or 2 people: Pipedrive bills the seats you use. monday CRM paid plans start at 3 seats, then 5, 10, 15, 20, 25, 30, 40, and 50. After 50 the next step is a 200-seat contact tier.</li>
    <li>Exactly 3, 5, or 10 people: monday CRM Standard is $17 a seat billed annually, so 3 seats are $51 a month. Pipedrive Growth is $__PD_GROWTH__ a seat, so 3 seats are $__PD_GROWTH_3__ a month. monday CRM is lower when the bucket matches the team.</li>
    <li>You need a HubSpot Sales Hub dollar figure from this check: unknown. The public pricing page did not show a readable seat price on 29 Nov 2026.</li>
  </ul>
  <p class="src-cluster"><a class="src-link" href="https://monday.com/crm/pricing" target="_blank" rel="noopener">monday CRM pricing</a> <span class="src-date">Accessed 30 Nov 2026.</span></p>
</section>
<p class="summary-interpretation"><a href="../close-vs-pipedrive-year-1-cost-calculator/" data-track="internal-audit">Close vs Pipedrive cost</a> &middot; <a href="../pipedrive-vs-salesforce-starter-and-pro-suite-cost/" data-track="internal-audit">Pipedrive vs Salesforce Year-1 cost</a></p>

<script>
function getMondayBucket(u) {
  if (u <= 3) return 3;
  if (u <= 5) return 5;
  if (u <= 10) return 10;
  if (u <= 15) return 15;
  if (u <= 20) return 20;
  if (u <= 25) return 25;
  if (u <= 30) return 30;
  if (u <= 40) return 40;
  if (u <= 50) return 50;
  return 200;
}
function updateSmCalc() {
  const u = parseInt(document.getElementById('sm-users').value, 10);
  const tier = document.getElementById('sm-tier').value;
  document.getElementById('sm-users-val').textContent = u;
  const monRate = tier === 'entry' ? 12 : 17;
  const pipeRate = tier === 'entry' ? __PD_LITE__ : __PD_GROWTH__;
  const closeRate = tier === 'entry' ? 35 : 99;
  const monSeats = getMondayBucket(u);
  const monMo = monSeats * monRate;
  const pipeMo = u * pipeRate;
  const closeMo = u * closeRate;
  const pipeYr = pipeMo * 12;
  const closeYr = closeMo * 12;
  const monYr = monMo * 12;
  const unusedSeats = Math.max(0, monSeats - u);
  const unusedCostYr = unusedSeats * monRate * 12;
  const tierLabel = tier === 'entry' ? 'Entry / Basic tier' : 'Standard / Growth tier';
  const scenarioLine = `Based on ${u} active user${u === 1 ? '' : 's'}, annual billing (${tierLabel})`;

  const smSummary = document.getElementById('sm-summary');
  if (smSummary) {
    const mondayLower = monYr < pipeYr;
    const lowName = mondayLower ? 'monday CRM' : 'Pipedrive';
    const lowYr = mondayLower ? monYr : pipeYr;
    smSummary.innerHTML = `
      <div class="summary-card card-lowest">
        <div class="summary-label">Lowest Year-1 cost</div>
        <div class="summary-metric">$${lowYr.toLocaleString()} / yr (${lowName})</div>
        <div class="summary-scenario">${scenarioLine}</div>
        <div class="summary-breakdown">${mondayLower ? `monday CRM is lower at this headcount ($${monYr.toLocaleString()} for a ${monSeats}-seat bucket). Pipedrive is $${pipeYr.toLocaleString()}.` : `Pipedrive is $${pipeYr.toLocaleString()} for ${u} seat${u===1?'':'s'}. monday CRM is $${monYr.toLocaleString()} for ${monSeats} seats.`}</div>
        <div class="summary-actions">
          <div class="cta-stack">
            <a class="btn-cta" href="/go/pipedrive" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="pipedrive" data-cta-location="summary-card">See Pipedrive pricing &rarr;</a>
          </div>
        </div>
      </div>
      <div class="summary-card card-hidden">
        <div class="summary-label">monday CRM Seat Padding</div>
        <div class="summary-metric" style="color:${unusedSeats > 0 ? 'var(--rose)' : 'var(--emerald)'};">$${monYr.toLocaleString()} / yr (${monSeats} seats)</div>
        <div class="summary-scenario">${scenarioLine}</div>
        <div class="summary-breakdown">$${(u * monRate * 12).toLocaleString()} active seats + $${unusedCostYr.toLocaleString()} unused seat padding</div>
        <div class="summary-caveat">${unusedSeats > 0 ? `monday CRM forces a ${monSeats}-seat bucket for ${u} user${u===1?'':'s'}, adding $${unusedCostYr.toLocaleString()}/yr for ${unusedSeats} unused seat${unusedSeats===1?'':'s'} ($${(monMo / u).toFixed(2)}/user/mo effective rate).` : `At exactly ${u} users, you use 100% of monday CRM's ${monSeats}-seat bucket ($0 wasted seat padding).`}</div>
        <div class="summary-actions">
          <div class="cta-stack">
            <a class="btn-secondary" href="https://monday.com/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="monday-crm" data-cta-location="summary-card">View monday CRM pricing &rarr;</a>
          </div>
        </div>
      </div>
      <div class="summary-card card-highest">
        <div class="summary-label">HubSpot Sales Hub</div>
        <div class="summary-metric">unknown</div>
        <div class="summary-scenario">${scenarioLine}</div>
        <div class="summary-breakdown">The seat price and onboarding fee were not readable on the public pricing page on 29 Nov 2026.</div>
        <div class="summary-actions">
          <a class="summary-audit-link" href="https://www.hubspot.com/pricing/sales" target="_blank" rel="noopener">HubSpot Sales pricing</a>
        </div>
      </div>
    `;
  }

  if (typeof window.saasbillApplyWorkbench === 'function') {
    window.saasbillApplyWorkbench({
      product: 'monday CRM',
      sticker: u * monRate * 12,
      hidden: unusedCostYr,
      total: monYr,
      baseLabel: u + ' users at $' + monRate + '/seat',
      hiddenLabel: unusedSeats + ' unused seats in the ' + monSeats + '-seat bucket',
      bestHtml: '<strong>Lowest Year-1 cost:</strong> ' + (monYr < pipeYr ? 'monday CRM' : 'Pipedrive') + ' at $' + Math.min(pipeYr, monYr).toLocaleString() + '/yr.',
      ctaHref: '/go/pipedrive',
      ctaLabel: 'See Pipedrive pricing',
      ctaVendor: 'pipedrive'
    });
  }

  document.getElementById('sm-tbody').innerHTML = `
    <tr>
      <td data-label="CRM Platform"><strong>Pipedrive CRM</strong> <span class="status-pill status-verified">Verified</span><div class="source-inline">Source: <a href="https://www.pipedrive.com/en/pricing" target="_blank" rel="noopener">Pipedrive pricing &nearr;</a> &middot; ${tier === 'entry' ? '__PD_LITE_LABEL__' : 'Growth'}, annual, verified __PD_VERIFIED__</div></td>
      <td data-label="Advertised Price" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$${pipeRate}/seat/mo</td>
      <td data-label="Billed Seats"><span class="badge badge-low">${u} seat(s) (exact 1:1)</span></td>
      <td data-label="Effective Cost / User" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$${pipeRate.toFixed(2)} / user / mo</td>
      <td data-label="Total Annual Bill" class="price-highlight">$${pipeYr.toLocaleString()} / yr<div class="cell-scenario">${scenarioLine}</div></td>
      <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="/go/pipedrive" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="pipedrive" data-cta-location="table-row">See Pipedrive pricing &rarr;</a></div></td>
    </tr>
    <tr>
      <td data-label="CRM Platform"><strong>Close CRM (${tier === 'entry' ? 'Essentials' : 'Growth'})</strong> <span class="status-pill status-verified">Verified</span><div class="source-inline">Verified source: <a href="https://www.close.com/pricing" target="_blank" rel="noopener">Close pricing &nearr;</a></div></td>
      <td data-label="Advertised Price" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$${closeRate}/seat/mo</td>
      <td data-label="Billed Seats"><span class="badge badge-low">${u} seat(s) (exact 1:1, $0 onboarding)</span></td>
      <td data-label="Effective Cost / User" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$${closeRate.toFixed(2)} / user / mo</td>
      <td data-label="Total Annual Bill" class="price-highlight">$${closeYr.toLocaleString()} / yr<div class="cell-scenario">${scenarioLine}</div></td>
      <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="/go/close" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="close-crm" data-cta-location="table-row">Check Close pricing &rarr;</a></div></td>
    </tr>
    <tr>
      <td data-label="CRM Platform"><strong>monday CRM</strong> <span class="status-pill status-verified">Verified</span><div class="source-inline">Verified source: <a href="https://monday.com/pricing" target="_blank" rel="noopener">monday.com pricing &nearr;</a></div></td>
      <td data-label="Advertised Price" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$${monRate}/seat/mo</td>
      <td data-label="Billed Seats"><span class="badge ${monSeats > u ? 'badge-medium' : 'badge-low'}">${monSeats} seats (${monSeats - u} unused)</span></td>
      <td data-label="Effective Cost / User" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">$${(monMo / u).toFixed(2)} / user / mo</td>
      <td data-label="Total Annual Bill" class="price-highlight">$${monYr.toLocaleString()} / yr<div class="cell-scenario">${scenarioLine}</div></td>
      <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="https://monday.com/pricing" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="monday-crm" data-cta-location="table-row">View monday CRM pricing &rarr;</a></div></td>
    </tr>
    <tr>
      <td data-label="CRM Platform"><strong>HubSpot Sales Hub</strong> <span class="status-pill status-unknown">Unknown</span><div class="source-inline">Source: <a href="https://www.hubspot.com/pricing/sales" target="_blank" rel="noopener">HubSpot pricing</a> &middot; checked 29 Nov 2026</div></td>
      <td data-label="Advertised Price">unknown</td>
      <td data-label="Billed Seats">unknown</td>
      <td data-label="Effective Cost / User">unknown</td>
      <td data-label="Total Annual Bill">unknown</td>
      <td data-label="Next Step">The public page did not show a readable seat price.</td>
    </tr>
  `;
}
if (typeof window.trackSaaSBillEvent === 'function') window.trackSaaSBillEvent('result_rendered', { page: 'seat-minimums' });
document.getElementById('sm-users').addEventListener('input', updateSmCalc);
document.getElementById('sm-tier').addEventListener('input', updateSmCalc);
updateSmCalc();
</script>
"""

p4_faqs = [
    ("Pipedrive vs Monday CRM: what does 1 user cost?", "Pipedrive Lite is $" + str(PD_LITE) + " a seat per month billed annually. monday CRM Basic is $12 a seat billed annually, with a 3-seat minimum, so 1 user is $36 a month. Checked 30 Nov 2026."),
    ("Monday CRM vs Pipedrive at 3 seats?", "monday CRM Standard is $17 a seat billed annually, so 3 seats are $51 a month. Pipedrive Growth is $" + str(PD_GROWTH) + " a seat, so 3 seats are $" + str(3 * PD_GROWTH) + " a month. monday CRM is lower when the seat count matches a bucket. Checked 30 Nov 2026."),
    ("Does monday CRM have a 3-seat minimum?", "Yes. Paid plans start at 3 seats, then 5, 10, 15, 20, 25, and 30. After 30 the steps are 40 and 50, then a 200-seat contact tier. 4 users take 5 seats and 6 users take 10. Checked 30 Nov 2026."),
    ("What is the monday CRM monthly price?", "Billed monthly, Basic is $18 a seat and Standard is $25 a seat. Billed annually, Basic is $12 and Standard is $17. Checked 30 Nov 2026."),
]

p4_body = p4_body.replace(
    "<script>",
    render_pipedrive_close_cost_pages("/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/") + "<script>",
    1,
)
_p4_html = wrap_calculator_shell(_fill_pd(p4_body))
for _old, _new in (
    ('id="shell-product">Year-1 total<', 'id="shell-product">monday CRM<'),
    ('id="shell-big">$0<', 'id="shell-big">$432<'),
    ('id="shell-sticker">$0<', 'id="shell-sticker">$144<'),
    ('id="shell-gap">$0<', 'id="shell-gap">+$288<'),
    ('id="shell-sub">Matches advertised price ($0 hidden fees).</p>', 'id="shell-sub">2 unused seats in the 3-seat minimum.</p>'),
    ('href="#comparison" data-track="vendor-cta" data-vendor="saasbill" data-cta-location="workbench">See pricing &rarr;</a>',
     'href="/go/pipedrive" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="pipedrive" data-cta-location="workbench">See Pipedrive pricing &rarr;</a>'),
):
    if _old not in _p4_html:
        raise SystemExit("missing monday shell text: " + _old)
    _p4_html = _p4_html.replace(_old, _new, 1)

render_page(
    "compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/index.html",
    "Pipedrive vs Monday CRM cost 2026 – saasbill.io",
    "Pipedrive vs Monday CRM: 1 user is $14 a month on Pipedrive Lite, billed annually. monday CRM Basic is $36 a month because of a 3-seat minimum. Checked 30 Nov 2026.",
    "/compare/monday-crm-vs-pipedrive-vs-hubspot-seat-minimums/",
    _p4_html,
    faqs=p4_faqs,
    modified_datetime="2026-11-30T00:00:00+00:00",
)

# ---------------------------------------------------------
# Page 5: HIPAA BAA & SOC 2 Pricing Tiers Matrix
# ---------------------------------------------------------
p5_body = """
<section class="hero">
  <h1>Which software plans can sign a HIPAA BAA (and what SOC 2 really costs).</h1>
  <p class="lead">Most vendors lock HIPAA Business Associate Agreements and SAML SSO behind $20,000+ Enterprise contracts. A handful offer HIPAA features or SAML SSO on self-serve plans, and Vanta or Drata quotes rarely include your CPA auditor bill.</p>
  <div class="geo-direct-answer">
    <p><strong>The short version:</strong> HIPAA features are on <strong>Jotform Gold ($99/mo billed annually, $129/mo monthly, 1-user account)</strong>. Eligible customers with HIPAA features enabled can sign a BAA with Jotform. A self-serve HIPAA BAA is available on <strong>1Password Business ($8.99/user/mo billed annually [$107.88/yr], which also includes SAML SSO with no Enterprise markup)</strong>. HubSpot ($150/seat + $3,500 onboarding, last verified 25 Oct 2026), Zendesk ($115/agent Suite Pro), and Intercom ($132/seat Expert) require upper-tier plans. Vanta and Drata do not publish prices on their own sites. AWS Marketplace lists Vanta Essentials at $14,000 for 12 months at 1 to 20 employees and Drata Foundation at $15,000 for 12 months at 1 to 50 FTE. Vanta cites a typical SOC 2 audit fee of $10,000 to $50,000, billed separately. Comp AI's price is not published.</p>
  </div>
</section>

<section class="calc-box">
  <h2 style="margin-top:0;">Estimate your real Year-1 SOC 2 budget (platform + CPA auditor)</h2>
  <p style="color:var(--muted); margin-bottom:20px; font-size:0.95rem;">Because Vanta, Drata, and CPA audit firms use custom quotes rather than public price sheets, all figures in this estimator are labeled <span class="status-pill status-estimated">Estimated (Benchmark)</span> based on buyer contract ranges. Adjust headcount, frameworks, and your negotiated discount below.</p>
  <div class="calc-grid">
    <div class="control-group">
      <label for="soc-emp">Company headcount: <span class="val-pill" id="soc-emp-val">20</span> employees</label>
      <input class="wb-range" type="range" id="soc-emp" min="5" max="150" step="5" value="20" />
    </div>
    <div class="control-group">
      <label for="soc-fw">Frameworks needed</label>
      <select id="soc-fw">
        <option value="1">SOC 2 Type II only</option>
        <option value="1.45" selected>SOC 2 Type II + HIPAA</option>
        <option value="1.85">SOC 2 + HIPAA + GDPR / ISO 27001</option>
      </select>
    </div>
    <div class="control-group">
      <label for="soc-disc">Negotiated platform discount (up to 50% reported): <span class="val-pill" id="soc-disc-val">35</span>%</label>
      <input class="wb-range" type="range" id="soc-disc" min="0" max="50" step="5" value="35" />
    </div>
  </div>
  <div id="soc2-summary" class="summary-strip" aria-live="polite"></div>
  <p class="summary-interpretation"><strong>Verified vs. Estimated (Benchmark) note:</strong> HIPAA and SAML SSO tiers below (Jotform Gold, 1Password Business, Zendesk, Help Scout, HubSpot) are <span class="status-pill status-verified">Verified</span> against published vendor pricing. SOC 2 platform and CPA auditor figures are <span class="status-pill status-estimated">Estimated (Benchmark)</span> from buyer contract ranges because Vanta, Drata, and CPA firms quote custom packages.</p>
  <div class="table-wrap mobile-cards">
    <table>
      <caption>2026 SOC 2 Type II &amp; HIPAA Automation Total Cost Estimator: Vanta vs. Drata vs. Comp AI (USD, benchmarked Oct 25, 2026)</caption>
      <thead>
        <tr>
          <th>Compliance Platform</th>
          <th>Est. List Platform Quote</th>
          <th>Negotiated Platform Cost</th>
          <th>Est. External CPA Auditor Fee</th>
          <th>Total Year-1 SOC 2 Cost</th>
          <th>Compare</th>
        </tr>
      </thead>
      <tbody id="soc-tbody"></tbody>
    </table>
  </div>
</section>

<section>
  <h2>Which SaaS tiers can sign a HIPAA BAA or include SAML SSO</h2>
  <p class="section-tldr">Before signing a $25,000+ Enterprise contract for a HIPAA BAA or Okta SAML Single Sign-On, check the minimum qualifying edition for each vendor below.</p>
  <div class="table-wrap mobile-cards">
    <table>
      <caption>Minimum Pricing Tier for a HIPAA BAA &amp; SAML SSO (verified Oct 25, 2026)</caption>
      <thead>
        <tr>
          <th>Vendor &amp; Category</th>
          <th>Lowest Tier That Can Sign a HIPAA BAA</th>
          <th>Minimum SAML SSO Tier</th>
          <th>SOC 2 Type II Status</th>
          <th>Details</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td data-label="Vendor">
            <strong>Jotform (Forms &amp; Intake)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Source: <a href="https://www.jotform.com/hipaa/pricing/" target="_blank" rel="noopener">Jotform HIPAA pricing &nearr;</a></div>
          </td>
          <td data-label="Lowest HIPAA BAA Tier"><span class="badge badge-low">Gold ($99/mo annual &middot; $129/mo monthly &middot; 1 user)</span></td>
          <td data-label="Min SAML SSO Tier">Enterprise (Multi-user SAML)</td>
          <td data-label="SOC 2 Status">SOC 2 Type II &amp; HIPAA</td>
          <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="/go/jotform" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="jotform-hipaa" data-cta-location="table-row">Check Jotform HIPAA plans &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Vendor">
            <strong>1Password (Access &amp; Secrets)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://1password.com/pricing/business" target="_blank" rel="noopener">1Password Business pricing &nearr;</a></div>
          </td>
          <td data-label="Lowest HIPAA BAA Tier"><span class="badge badge-low">Business ($8.99/user/mo annual)</span></td>
          <td data-label="Min SAML SSO Tier"><span class="badge badge-low">Business ($8.99/user/mo annual &middot; no SSO tax)</span></td>
          <td data-label="SOC 2 Status">SOC 2 Type II &amp; ISO 27001</td>
          <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="https://1password.com/pricing/business" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="1password-business" data-cta-location="table-row">View 1Password pricing &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Vendor">
            <strong>Zendesk (Customer Support)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://www.zendesk.com/pricing/" target="_blank" rel="noopener">Zendesk pricing &nearr;</a></div>
          </td>
          <td data-label="Lowest HIPAA BAA Tier"><span class="badge badge-medium">Suite Professional ($115/agent/mo)</span></td>
          <td data-label="Min SAML SSO Tier">Listed across Suite plans</td>
          <td data-label="SOC 2 Status">SOC 2 Type II</td>
          <td data-label="Next Step"><a class="btn-secondary" href="../pricing/zendesk-ai-resolution-and-automated-outcome-cost/" data-track="internal-audit">Zendesk audit &rarr;</a></td>
        </tr>
        <tr>
          <td data-label="Vendor">
            <strong>Help Scout (Customer Support)</strong>
            <span class="status-pill status-verified">Verified</span>
            <div class="source-inline">Verified source: <a href="https://www.helpscout.com/pricing/" target="_blank" rel="noopener">Help Scout pricing &nearr;</a></div>
          </td>
          <td data-label="Lowest HIPAA BAA Tier"><span class="badge badge-medium">Pro ($75/user/mo, 10-user min)</span></td>
          <td data-label="Min SAML SSO Tier">Pro or Plus add-on</td>
          <td data-label="SOC 2 Status">SOC 2 Type II &amp; HIPAA</td>
          <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="https://www.helpscout.com/pricing/" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="help-scout-plus" data-cta-location="table-row">Check Help Scout plans &rarr;</a></div></td>
        </tr>
        <tr>
          <td data-label="Vendor">
            <strong>HubSpot (CRM &amp; Marketing)</strong>
            <span class="status-pill status-estimated">Last verified 25 Oct 2026</span>
            <div class="source-inline">Source: <a href="https://www.hubspot.com/pricing/sales" target="_blank" rel="noopener">HubSpot pricing &nearr;</a></div>
          </td>
          <td data-label="Lowest HIPAA BAA Tier"><span class="badge badge-high">Enterprise ($150/seat + $3,500 onboarding)</span></td>
          <td data-label="Min SAML SSO Tier">Enterprise tier only</td>
          <td data-label="SOC 2 Status">SOC 2 Type II</td>
          <td data-label="Details"><a class="btn-secondary" href="../pricing/hubspot-true-cost-and-onboarding-fees/">HubSpot audit &rarr;</a></td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>What IT buyers need to know about compliance quotes</h2>
  <div class="evidence-box">
    <strong>Why SOC 2 automation requires two separate budgets</strong>
    <p style="margin-top:6px;">Compliance automation software collects evidence, but an independent CPA still issues the SOC 2 report. Vanta cites a typical audit fee of $10,000 to $50,000, billed separately from the platform.</p>
    <cite>Sources: <a href="https://www.vanta.com/pricing" target="_blank" rel="noopener">Vanta Plans &amp; Audit Partner Model</a> &amp; <a href="https://drata.com/" target="_blank" rel="noopener">Drata Compliance Automation</a></cite>
  </div>
</section>

<script>
function updateSocCalc() {
  const emp = parseInt(document.getElementById('soc-emp').value, 10);
  const fwMult = parseFloat(document.getElementById('soc-fw').value);
  const disc = parseInt(document.getElementById('soc-disc').value, 10) / 100;
  document.getElementById('soc-emp-val').textContent = emp;
  document.getElementById('soc-disc-val').textContent = Math.round(disc * 100);
  const vantaInBand = emp <= 20;
  const drataInBand = emp <= 50;
  const vantaList = 14000;
  const drataList = 15000;
  const platformText = (vantaInBand && drataInBand) ? '' : (!vantaInBand && drataInBand ? ' Vanta Essentials is not published above 20 employees. Drata Foundation stays listed through 50 FTE.' : ' Above 50 FTE the platform prices used here are not published.');
  const fwSelect = document.getElementById('soc-fw');
  const fwLabel = fwSelect.options[fwSelect.selectedIndex].text;
  const scenarioLine = 'Based on ' + emp + ' employees, ' + fwLabel + '. Vanta Essentials is listed for 1 to 20 employees. Drata Foundation is listed for 1 to 50 FTE.' + platformText + ' A negotiated discount is not published, so the ' + Math.round(disc * 100) + '% slider is not applied.';
  const vantaCell = vantaInBand ? ('$' + vantaList.toLocaleString() + '/yr') : 'not published';
  const drataCell = drataInBand ? ('$' + drataList.toLocaleString() + '/yr') : 'not published';

  const socSummary = document.getElementById('soc2-summary');
  if (socSummary) {
    socSummary.innerHTML = `
      <div class="summary-card card-hidden">
        <div class="summary-label">Separate CPA Auditor Fee</div>
        <div class="summary-metric" style="color:var(--rose);">$10,000 to $50,000</div>
        <div class="summary-scenario">${scenarioLine}</div>
        <div class="summary-breakdown">Vanta cites this typical SOC 2 audit range. It is not added to the platform list.</div>
        <div class="summary-caveat">Vanta cites a typical SOC 2 audit fee of $10,000 to $50,000. That fee is not included in the platform price.</div>
        <div class="summary-actions">
          <div class="cta-stack">
            <a class="btn-secondary" href="/go/vanta" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="vanta-soc2" data-cta-location="summary-card">View Vanta pricing &rarr;</a>
          </div>
          <a class="summary-audit-link" href="/go/drata" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="drata-soc2" data-cta-location="summary-card">Explore Drata platform &rarr;</a>
        </div>
      </div>
      <div class="summary-card card-lowest">
        <div class="summary-label">Vanta vs. Drata Benchmark</div>
        <div class="summary-metric">${vantaInBand && drataInBand ? '$14,000 and $15,000' : (drataInBand ? 'not published and $15,000' : 'not published')}</div>
        <div class="summary-scenario">${scenarioLine}</div>
        <div class="summary-breakdown">${vantaInBand && drataInBand ? 'Vanta Essentials $14,000 for 1 to 20 employees. Drata Foundation $15,000 for 1 to 50 FTE.' : (drataInBand ? 'Vanta Essentials is not published above 20 employees. Drata Foundation $15,000 for 1 to 50 FTE.' : 'Vendor sites do not publish a price, and the AWS lists used here stop at 20 employees for Vanta and 50 FTE for Drata.')}</div>
        <div class="summary-caveat">These are AWS Marketplace listings, not prices printed on vanta.com or drata.com. Comp AI is not published.</div>
        <div class="summary-actions">
          <div class="cta-stack">
            <a class="btn-cta" href="/go/drata" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="drata-soc2" data-cta-location="summary-card">Explore Drata platform &rarr;</a>
          </div>
        </div>
      </div>
      <div class="summary-card card-highest">
        <div class="summary-label">HIPAA features and SSO</div>
        <div class="summary-metric" style="color:var(--emerald);">Jotform Gold ($99/mo) &middot; 1Password ($8.99/u)</div>
        <div class="summary-scenario">Verified published self-serve tiers (no Enterprise quote required)</div>
        <div class="summary-breakdown">Jotform Gold: $1,188/yr (1 user, HIPAA features) &middot; 1Password Business: $107.88/user/yr (SAML SSO incl.)</div>
        <div class="summary-caveat"><strong>Verified terms:</strong> Both plans publish transparent self-serve pricing without $20k+ Enterprise gating.</div>
        <div class="summary-actions">
          <div class="cta-stack">
            <a class="btn-secondary" href="/go/jotform" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="jotform-hipaa" data-cta-location="summary-card">Check Jotform HIPAA plans &rarr;</a>
          </div>
          <a class="summary-audit-link" href="https://1password.com/pricing/business" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="1password-business" data-cta-location="summary-card">View 1Password pricing &rarr;</a>
        </div>
      </div>
    `;
  }

  document.getElementById('soc-tbody').innerHTML = `
    <tr>
      <td data-label="Compliance Platform"><strong>Vanta</strong> <span class="status-pill status-estimated">Estimated (Benchmark)</span><div class="source-inline">Source: <a href="https://www.vanta.com/pricing" target="_blank" rel="noopener">Vanta packages &nearr;</a></div></td>
      <td data-label="Est. List Quote" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">${vantaCell}</td>
      <td data-label="Negotiated Platform Cost">not published</td>
      <td data-label="Est. CPA Auditor Fee">$10,000 to $50,000</td>
      <td data-label="Total Year-1 SOC 2 Cost" class="price-highlight">${vantaInBand ? '$14,000 platform list' : 'not published'}<div class="cell-scenario">${scenarioLine}</div></td>
      <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="/go/vanta" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="vanta-soc2" data-cta-location="table-row">View Vanta pricing &rarr;</a></div></td>
    </tr>
    <tr>
      <td data-label="Compliance Platform"><strong>Drata</strong> <span class="status-pill status-estimated">Estimated (Benchmark)</span><div class="source-inline">Verified source: <a href="https://drata.com/" target="_blank" rel="noopener">Drata plans &nearr;</a></div></td>
      <td data-label="Est. List Quote" style="font-family:var(--sans); font-variant-numeric:tabular-nums;">${drataCell}</td>
      <td data-label="Negotiated Platform Cost">not published</td>
      <td data-label="Est. CPA Auditor Fee">$10,000 to $50,000</td>
      <td data-label="Total Year-1 SOC 2 Cost" class="price-highlight">${drataInBand ? '$15,000 platform list' : 'not published'}<div class="cell-scenario">${scenarioLine}</div></td>
      <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="/go/drata" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="drata-soc2" data-cta-location="table-row">Explore Drata platform &rarr;</a></div></td>
    </tr>
    <tr>
      <td data-label="Compliance Platform"><strong>Comp AI</strong> <span class="status-pill status-unknown">not published</span></td>
      <td data-label="Est. List Quote">not published</td>
      <td data-label="Negotiated Platform Cost">not published</td>
      <td data-label="Est. CPA Auditor Fee">$10,000 to $50,000</td>
      <td data-label="Total Year-1 SOC 2 Cost" class="price-highlight">not published<div class="cell-scenario">${scenarioLine}</div></td>
      <td data-label="Next Step"><div class="cta-stack"><a class="btn-secondary" href="https://trycomp.ai/" target="_blank" rel="nofollow noopener" data-track="vendor-cta" data-vendor="comp-ai" data-cta-location="table-row">View Comp AI pricing &rarr;</a></div></td>
    </tr>
  `;
  if (typeof window.saasbillApplyWorkbench === 'function') {
    window.saasbillApplyWorkbench({
      product: 'Vanta Essentials, AWS Marketplace',
      sticker: vantaInBand ? 14000 : 0,
      hidden: 0,
      total: vantaInBand ? 14000 : 0,
      unknownPrice: !vantaInBand,
      unknownLabel: 'not published',
      unknownNote: 'Vanta Essentials is not published above 20 employees.',
      baseLabel: vantaInBand ? 'AWS Marketplace list, 1 to 20 employees' : 'Platform price not published above 20 employees',
      hiddenLabel: 'CPA audit is $10,000 to $50,000 and is not in this total',
      bestHtml: vantaInBand
        ? '<strong>AWS Marketplace:</strong> Vanta Essentials $14,000 for 1 to 20 employees. Drata Foundation $15,000 for 1 to 50 FTE. The audit range is separate.'
        : (drataInBand
          ? '<strong>AWS Marketplace:</strong> Vanta Essentials is not published above 20 employees. Drata Foundation $15,000 for 1 to 50 FTE. The audit range is separate.'
          : '<strong>AWS Marketplace:</strong> Vanta Essentials and Drata Foundation are not published at this headcount. The audit range is separate.'),
      ctaHref: '/go/vanta',
      ctaLabel: 'View Vanta pricing',
      ctaVendor: 'vanta-soc2'
    });
  }
}
if (typeof window.trackSaaSBillEvent === 'function') window.trackSaaSBillEvent('result_rendered', { page: 'soc2-hipaa' });
['soc-emp', 'soc-fw', 'soc-disc'].forEach(id => document.getElementById(id).addEventListener('input', updateSocCalc));
updateSocCalc();
</script>
"""

p5_faqs = [
    ("Which Jotform plan has HIPAA features?", "HIPAA features are on the self-serve Gold plan ($99/month billed annually, $129/month billed monthly, 1-user account) and the Enterprise plan (multi-user)."),
    ("Does Vanta or Drata pricing include the SOC 2 CPA auditor fee?", "No. Their own sites do not publish a platform price. AWS Marketplace lists Vanta Essentials at $14,000 for 12 months at 1 to 20 employees and Drata Foundation at $15,000 for 12 months at 1 to 50 FTE. Vanta cites a typical audit fee of $10,000 to $50,000, billed separately."),
    ("Do Vanta or Drata publish a price?", "Not on vanta.com or drata.com. The figures on this page for those two platforms are AWS Marketplace list prices, not a negotiated quote. Comp AI's price is not published.")
]

render_page(
    "compliance/hipaa-baa-and-soc2-pricing-tiers/index.html",
    "HIPAA BAA and SOC 2 Year-1 cost – saasbill.io",
    "Jotform Gold with HIPAA features is $99/month. Vanta and Drata quotes are separate from the CPA audit fee.",
    "/compliance/hipaa-baa-and-soc2-pricing-tiers/",
    wrap_calculator_shell(p5_body),
    faqs=p5_faqs
)

print("Wrote Page 3, Page 4, and Page 5 in light editorial style.")
