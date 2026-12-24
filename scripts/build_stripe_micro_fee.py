"""Stripe fees on a $1 subscription.

Rates read 1 Dec 2026:
- https://stripe.com/pricing: domestic cards 2.9% + $0.30; ACH Direct Debit 0.8% with a $5 cap; dispute received fee $15.
- https://stripe.com/billing/pricing: 0.7% of Billing volume. Cards 2.9% + 30 cents. ACH Direct Debit 0.8% with a $5 cap.
- https://www.paddle.com/pricing: 5% + 50 cents. Bespoke pricing for a product under $10, rate not published. Chargebacks are included.
- https://www.lemonsqueezy.com/pricing: 5% + 50 cents. Additional fees are mentioned, amounts not listed. No per-dispute fee.
- https://docs.lemonsqueezy.com/help/getting-started/fees: +0.5% on subscription payments. Custom pricing for products under $10. No per-dispute fee.
- https://docs.whop.com/fees: domestic cards 2.7% + $0.30; ACH 1.5% capped at $5; Billing 0.5% when enabled; card dispute $15.
- https://whop.com/pricing did not show a rate card on 1 Dec 2026. Whop rates are not verified on that URL.
"""
import json
import os
import subprocess
import tempfile

from layout import BASE_DIR, LEMON_SQUEEZY_WINDDOWN_NOTE, PUBLIC_DIR, render_page, render_workbench

TITLE = "Stripe fees on a $1 subscription"
REL = "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html"
SLUG = "/pricing/stripe-micro-subscription-fixed-fee-calculator/"
MODIFIED = "2026-12-01T00:00:00+00:00"
LINK = (
    '<p class="summary-interpretation"><a href="%s" data-track="internal-audit">Stripe fees on a $1 subscription</a></p>'
    % SLUG
)

MICRO_JS = r"""
function microMoneyFromCents(cents) {
  var n = Math.round(Number(cents));
  var sign = n < 0 ? "-" : "";
  var abs = Math.abs(n);
  if (abs === 0) return "$0";
  var dollars = Math.floor(abs / 100);
  var rem = abs % 100;
  var body = String(dollars);
  var i = body.length - 3;
  while (i > 0) {
    body = body.slice(0, i) + "," + body.slice(i);
    i -= 3;
  }
  var frac = rem < 10 ? "0" + rem : String(rem);
  return sign + "$" + body + "." + frac;
}

function microPercent(feeCents, amountCents) {
  if (!amountCents) return "unknown";
  var tenths = Math.round(feeCents / amountCents * 1000);
  var whole = Math.floor(tenths / 10);
  var frac = tenths % 10;
  if (frac === 0) return String(whole) + "%";
  return String(whole) + "." + String(frac) + "%";
}

function calcMicroSubscription(input) {
  var price = Number(input.price);
  var interval = input.interval || "monthly";
  var subscribers = Math.round(Number(input.subscribers) || 1);
  var method = input.method === "ach" ? "ach" : "card";
  var billingOn = !!input.billingOn;
  var disputes = Math.max(0, Math.round(Number(input.disputes) || 0));
  var months = interval === "yearly" ? 12 : (interval === "quarterly" ? 3 : 1);
  var chargesPerYear = 12 / months;
  var amountCents = Math.round(price * months * 100);
  var revenueCents = Math.round(price * 12 * subscribers * 100);

  function feeCents(percent, fixedCents, capCents, billPercent) {
    var pay = Math.round(amountCents * percent + fixedCents);
    if (typeof capCents === "number" && pay > capCents) pay = capCents;
    var bill = billPercent ? Math.round(amountCents * billPercent) : 0;
    return pay + bill;
  }

  function makeRow(spec) {
    var processingKnown = method === "card" || !!spec.ach;
    var per = 0;
    var rate = method === "ach" ? spec.achRate : spec.cardRate;
    if (processingKnown && method === "ach") {
      per = feeCents(spec.achPercent, 0, spec.achCapCents, billingOn ? spec.bill : 0);
    } else if (processingKnown) {
      per = feeCents(spec.cardPercent, spec.cardFixedCents, spec.cardCapCents, billingOn ? spec.bill : 0);
    }
    var disputeKnown = true;
    var disputeAdd = 0;
    if (disputes > 0 && spec.dispute === "unpublished") disputeKnown = false;
    if (disputes > 0 && spec.dispute === "fee") disputeAdd = disputes * spec.disputeCents;
    var yearKnown = processingKnown && disputeKnown;
    var year = yearKnown ? per * chargesPerYear * subscribers + disputeAdd : 0;
    return {
      id: spec.id,
      name: spec.name,
      rate: rate,
      billLabel: spec.billLabel || "",
      processingKnown: processingKnown,
      perChargeCents: processingKnown ? per : 0,
      yearKnown: yearKnown,
      yearCents: year,
      dispute: spec.dispute
    };
  }

  return {
    price: price,
    interval: interval,
    subscribers: subscribers,
    method: method,
    billingOn: billingOn,
    disputes: disputes,
    months: months,
    chargesPerYear: chargesPerYear,
    amountCents: amountCents,
    revenueCents: revenueCents,
    rows: [
      makeRow({
        id: "stripe", name: "Stripe",
        cardPercent: 0.029, cardFixedCents: 30, cardRate: "2.9% + $0.30",
        ach: true, achPercent: 0.008, achCapCents: 500, achRate: "0.8%, cap $5",
        bill: 0.007, billLabel: "0.7%", dispute: "fee", disputeCents: 1500
      }),
      makeRow({
        id: "paddle", name: "Paddle",
        cardPercent: 0.05, cardFixedCents: 50, cardRate: "5% + $0.50",
        ach: false, achRate: "No ACH rate published",
        bill: 0, billLabel: "", dispute: "included"
      }),
      makeRow({
        id: "lemonsqueezy", name: "Lemon Squeezy",
        cardPercent: 0.055, cardFixedCents: 50, cardRate: "5% + $0.50 + 0.5% subscription",
        ach: false, achRate: "No ACH rate published",
        bill: 0, billLabel: "", dispute: "unpublished"
      }),
      makeRow({
        id: "whop", name: "Whop",
        cardPercent: 0.027, cardFixedCents: 30, cardRate: "2.7% + $0.30",
        ach: true, achPercent: 0.015, achCapCents: 500, achRate: "1.5%, cap $5",
        bill: 0.005, billLabel: "0.5%", dispute: "fee", disputeCents: 1500
      })
    ]
  };
}

function microLowestSentence(result) {
  var known = [];
  var i;
  for (i = 0; i < result.rows.length; i++) {
    if (result.rows[i].yearKnown) known.push(result.rows[i]);
  }
  if (!known.length) return "Lowest Year-1 fees: unknown.";
  var min = known[0].yearCents;
  for (i = 1; i < known.length; i++) {
    if (known[i].yearCents < min) min = known[i].yearCents;
  }
  var names = [];
  for (i = 0; i < known.length; i++) {
    if (known[i].yearCents === min) names.push(known[i].name);
  }
  var label = names.length === 1 ? names[0] : names.slice(0, -1).join(", ") + " and " + names[names.length - 1];
  return "Lowest Year-1 fees: " + label + " at " + microMoneyFromCents(min) + ".";
}

function microTableHtml(input) {
  var result = calcMicroSubscription(input);
  var html = "";
  var i;
  for (i = 0; i < result.rows.length; i++) {
    var row = result.rows[i];
    var rate = row.rate;
    if (result.billingOn && row.billLabel && row.processingKnown) rate = rate + " + " + row.billLabel + " billing";
    var per = row.processingKnown ? microMoneyFromCents(row.perChargeCents) : "unknown";
    var pct = row.processingKnown ? microPercent(row.perChargeCents, result.amountCents) : "unknown";
    var year = row.yearKnown ? microMoneyFromCents(row.yearCents) : "unknown";
    var net = row.yearKnown ? microMoneyFromCents(result.revenueCents - row.yearCents) : "unknown";
    html += "<tr><td data-label=\"Provider\">" + row.name + " <span class=\"summary-caveat\">" + rate + "</span></td>";
    html += "<td data-label=\"Fee per charge\">" + per + "</td>";
    html += "<td data-label=\"Share of revenue\">" + pct + "</td>";
    html += "<td data-label=\"Year-1 fees\">" + year + "</td>";
    html += "<td data-label=\"Net revenue\">" + net + "</td></tr>";
  }
  return html;
}

function microMathText(result) {
  var lines = [];
  var i;
  lines.push("Charge " + microMoneyFromCents(result.amountCents) + " (" + String(result.chargesPerYear) + " charges a year per subscriber). Revenue " + microMoneyFromCents(result.revenueCents) + ".");
  for (i = 0; i < result.rows.length; i++) {
    var row = result.rows[i];
    if (!row.processingKnown) {
      lines.push(row.name + ": ACH rate not published.");
      continue;
    }
    var bit = row.name + " " + row.rate + ": " + microMoneyFromCents(row.perChargeCents) + " per charge";
    if (result.billingOn && row.billLabel) bit += " including " + row.billLabel + " billing";
    if (result.disputes > 0 && row.dispute === "fee") bit += " plus " + String(result.disputes) + " times the $15 dispute fee";
    if (result.disputes > 0 && row.dispute === "included") bit += ". Chargebacks are included in the list rate";
    if (result.disputes > 0 && row.dispute === "unpublished") bit += ". Dispute fee not verified";
    if (row.yearKnown) bit += ". Year-1 fees " + microMoneyFromCents(row.yearCents);
    lines.push(bit + ".");
  }
  return lines.join(" ");
}

function microShell(input) {
  var result = calcMicroSubscription(input);
  var stripe = result.rows[0];
  var yearKnown = stripe.yearKnown;
  return {
    big: stripe.processingKnown ? microMoneyFromCents(stripe.perChargeCents) : "unknown",
    sub: yearKnown ? ("Year-1 fees " + microMoneyFromCents(stripe.yearCents) + ". Net " + microMoneyFromCents(result.revenueCents - stripe.yearCents) + ".") : "Year-1 fees unknown.",
    best: microLowestSentence(result),
    sticker: microMoneyFromCents(result.revenueCents),
    gap: yearKnown ? microMoneyFromCents(stripe.yearCents) : "unknown",
    base: stripe.processingKnown ? microMoneyFromCents(stripe.perChargeCents) : "unknown",
    hidden: yearKnown ? microMoneyFromCents(stripe.yearCents) : "unknown",
    math: microMathText(result),
    table: microTableHtml(input),
    lowest: microLowestSentence(result)
  };
}

function microBuildPayload() {
  var card = { subscribers: 1, method: "card", billingOn: false, disputes: 0 };
  function pack(input) {
    var result = calcMicroSubscription(input);
    var stripe = result.rows[0];
    var whop = result.rows[3];
    return {
      per: microMoneyFromCents(stripe.perChargeCents),
      pct: microPercent(stripe.perChargeCents, result.amountCents),
      year: microMoneyFromCents(stripe.yearCents),
      net: microMoneyFromCents(result.revenueCents - stripe.yearCents),
      whopPer: microMoneyFromCents(whop.perChargeCents),
      whopYear: microMoneyFromCents(whop.yearCents),
      shell: microShell(input)
    };
  }
  return {
    monthly: pack({ price: 1, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 0 }),
    yearly: pack({ price: 1, interval: "yearly", subscribers: 1, method: "card", billingOn: false, disputes: 0 }),
    fiveMonthly: pack({ price: 5, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 0 }),
    fiveYearly: pack({ price: 5, interval: "yearly", subscribers: 1, method: "card", billingOn: false, disputes: 0 }),
    fiveAch: pack({ price: 5, interval: "monthly", subscribers: 1, method: "ach", billingOn: false, disputes: 0 }),
    ten: pack({ price: 10, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 0 }),
    bundleTwo: microMoneyFromCents(calcMicroSubscription({ price: 5, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 0 }).rows[0].perChargeCents * 2)
  };
}
"""

RENDER_JS = r"""
function renderMicroPage() {
  var input = {
    price: Number(document.getElementById("micro-price").value),
    interval: document.getElementById("micro-interval").value,
    subscribers: Number(document.getElementById("micro-subs").value),
    method: document.getElementById("micro-method").value,
    billingOn: document.getElementById("micro-billing").value === "on",
    disputes: Number(document.getElementById("micro-disputes").value)
  };
  document.getElementById("micro-price-val").textContent = microMoneyFromCents(Math.round(input.price * 100));
  document.getElementById("micro-subs-val").textContent = String(input.subscribers);
  document.getElementById("micro-disputes-val").textContent = String(input.disputes);
  var shell = microShell(input);
  var result = calcMicroSubscription(input);
  document.getElementById("micro-tbody").innerHTML = shell.table;
  document.getElementById("micro-lowest").textContent = shell.lowest;
  var under = document.getElementById("micro-under-ten");
  if (under) under.hidden = result.amountCents >= 1000;
  document.getElementById("shell-product").textContent = "Stripe fee per charge";
  document.getElementById("shell-big").textContent = shell.big;
  document.getElementById("shell-sub").textContent = shell.sub;
  document.getElementById("shell-best").textContent = shell.best;
  document.getElementById("shell-sticker").textContent = shell.sticker;
  document.getElementById("shell-sticker-note").textContent = String(input.subscribers) + (input.subscribers === 1 ? " subscriber" : " subscribers");
  document.getElementById("shell-gap").textContent = shell.gap;
  document.getElementById("shell-amt-base").textContent = shell.base;
  document.getElementById("shell-title-base").textContent = "Fee per charge";
  document.getElementById("shell-sub-base").textContent = "Stripe";
  document.getElementById("shell-amt-hidden").textContent = shell.hidden;
  document.getElementById("shell-title-hidden").textContent = "Year-1 fees";
  document.getElementById("shell-sub-hidden").textContent = "Stripe";
  document.getElementById("shell-math").textContent = shell.math;
  var seats = document.getElementById("shell-row-seats");
  if (seats) seats.style.display = "none";
  if (typeof window.trackSaaSBillEvent === "function") {
    window.trackSaaSBillEvent("result_rendered", { page: "/pricing/stripe-micro-subscription-fixed-fee-calculator/" });
  }
}
["micro-price", "micro-interval", "micro-subs", "micro-method", "micro-billing", "micro-disputes"].forEach(function (id) {
  var el = document.getElementById(id);
  el.addEventListener("input", renderMicroPage);
  el.addEventListener("change", renderMicroPage);
});
renderMicroPage();
"""


def load_payload():
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as handle:
        handle.write(MICRO_JS)
        path = handle.name
    runner = (
        "const fs=require('fs'); const vm=require('vm'); const box={};"
        "vm.createContext(box); vm.runInContext(fs.readFileSync(process.argv[1],'utf8'), box);"
        "process.stdout.write(JSON.stringify(box.microBuildPayload()));"
    )
    try:
        out = subprocess.check_output(["node", "-e", runner, path], text=True)
    finally:
        os.unlink(path)
    return json.loads(out)


def assert_payload(payload):
    monthly = payload["monthly"]
    yearly = payload["yearly"]
    five = payload["fiveMonthly"]
    five_year = payload["fiveYearly"]
    ach = payload["fiveAch"]
    ten = payload["ten"]
    expect = {
        (monthly["per"], "$0.33"),
        (monthly["pct"], "33%"),
        (monthly["year"], "$3.96"),
        (monthly["net"], "$8.04"),
        (yearly["per"], "$0.65"),
        (yearly["pct"], "5.4%"),
        (yearly["year"], "$0.65"),
        (five["per"], "$0.45"),
        (five["pct"], "9%"),
        (five["year"], "$5.40"),
        (five_year["per"], "$2.04"),
        (five_year["pct"], "3.4%"),
        (ach["per"], "$0.04"),
        (ach["pct"], "0.8%"),
        (ach["year"], "$0.48"),
        (ach["whopPer"], "$0.08"),
        (ten["per"], "$0.59"),
        (ten["pct"], "5.9%"),
        (payload["bundleTwo"], "$0.90"),
    }
    for got, wanted in expect:
        if got != wanted:
            raise SystemExit("formula mismatch: got %s wanted %s" % (got, wanted))
    table = monthly["shell"]["table"]
    for token in ("$0.55", "$6.60", "$5.40", "$0.56", "$6.72", "$5.28", "Stripe and Whop at $3.96"):
        blob = table + monthly["shell"]["lowest"]
        if token not in blob:
            raise SystemExit("missing default token " + token)


CONTROLS = """
        <div class="wb-control-item">
          <label class="wb-control-label" for="micro-price">Price per month <span class="val-pill" id="micro-price-val">$1.00</span></label>
          <div class="wb-slider-row">
            <input type="range" id="micro-price" min="1" max="50" step="1" value="1" aria-label="Price per month" data-track="calculator-control" data-control="price" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="micro-interval">Billing interval</label>
          <select id="micro-interval" class="wb-tool-select" data-track="calculator-control" data-control="interval">
            <option value="monthly" selected>Monthly</option>
            <option value="quarterly">Quarterly</option>
            <option value="yearly">Yearly</option>
          </select>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="micro-subs">Subscribers <span class="val-pill" id="micro-subs-val">1</span></label>
          <div class="wb-slider-row">
            <input type="range" id="micro-subs" min="1" max="500" step="1" value="1" aria-label="Number of subscribers" data-track="calculator-control" data-control="subscribers" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="micro-method">Payment method</label>
          <select id="micro-method" class="wb-tool-select" data-track="calculator-control" data-control="method">
            <option value="card" selected>Card (US domestic)</option>
            <option value="ach">ACH Direct Debit (US)</option>
          </select>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="micro-billing">Subscription billing add-on</label>
          <select id="micro-billing" class="wb-tool-select" data-track="calculator-control" data-control="billing">
            <option value="off" selected>Off</option>
            <option value="on">On</option>
          </select>
          <p class="wb-budget-subnote">On adds Stripe Billing at 0.7% and Whop Billing at 0.5%. Paddle and Lemon Squeezy already include billing in the list rate.</p>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="micro-disputes">Card disputes this year, optional <span class="val-pill" id="micro-disputes-val">0</span></label>
          <div class="wb-slider-row">
            <input type="range" id="micro-disputes" min="0" max="20" step="1" value="0" aria-label="Card disputes this year" data-track="calculator-control" data-control="disputes" />
          </div>
          <p class="wb-budget-subnote">Adds the published $15 card dispute fee on Stripe and on Whop. The same count is used for both. Paddle's list price includes chargebacks. Lemon Squeezy's per-dispute fee is not verified.</p>
        </div>
"""


def build_body(payload):
    monthly = payload["monthly"]
    yearly = payload["yearly"]
    five = payload["fiveMonthly"]
    five_year = payload["fiveYearly"]
    ach = payload["fiveAch"]
    ten = payload["ten"]
    shell = monthly["shell"]
    lead = (
        "On a $1 charge, Stripe's 2.9%% + $0.30 takes %s (%s). Billed yearly at $12, it is %s (%s)."
        % (monthly["per"], monthly["pct"], yearly["per"], yearly["pct"])
    )
    description = (
        "On a $1 charge Stripe takes %s (%s). Billed yearly at $12 the fee is %s (%s)."
        % (monthly["per"], monthly["pct"], yearly["per"], yearly["pct"])
    )
    hero = """
<section class="hero editorial-hero editorial-hero-wrap">
  <h1>Stripe fees on a $1 subscription</h1>
  <p class="lead">%s</p>
  <p class="src-cluster"><a class="src-link" href="https://stripe.com/pricing" target="_blank" rel="noopener">Stripe pricing</a> <span class="src-date">Accessed 1 Dec 2026.</span> <a class="src-link" href="https://stripe.com/billing/pricing" target="_blank" rel="noopener">Stripe Billing pricing</a> <span class="src-date">Accessed 1 Dec 2026.</span> <a class="src-link" href="https://www.paddle.com/pricing" target="_blank" rel="noopener">Paddle pricing</a> <span class="src-date">Accessed 1 Dec 2026.</span> <a class="src-link" href="https://www.lemonsqueezy.com/pricing" target="_blank" rel="noopener">Lemon Squeezy pricing</a> <span class="src-date">Accessed 1 Dec 2026.</span> <a class="src-link" href="https://docs.lemonsqueezy.com/help/getting-started/fees" target="_blank" rel="noopener">Lemon Squeezy fees</a> <span class="src-date">Accessed 1 Dec 2026.</span> <a class="src-link" href="https://docs.whop.com/fees" target="_blank" rel="noopener">Whop fees</a> <span class="src-date">Accessed 1 Dec 2026.</span></p>
  <p class="summary-caveat">whop.com/pricing did not show a rate card on 1 Dec 2026. Whop rates are not verified on that URL. They are taken from the fee docs above.</p>
  <div class="cta-stack">
    <a class="btn-cta" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="hero">See Whop pricing &rarr;</a>
  </div>
  <p class="summary-caveat">To check the current rate on the vendor page.</p>
  <p class="summary-caveat"><a class="footer-disclosure" href="../../index.html#methodology">Some links are affiliate links. They never change the math.</a></p>
</section>
""" % lead
    workbench = render_workbench(
        CONTROLS,
        controls_title="Your subscription",
        chart_title="Stripe fee",
        cta_href="/go/whop",
        cta_label="See Whop pricing",
        cta_vendor="whop-payments",
    )
    replacements = [
        ('id="shell-product">Year-1 total<', 'id="shell-product">Stripe fee per charge<'),
        ('id="shell-big">$0<', 'id="shell-big">%s<' % shell["big"]),
        ('<span class="wb-per-year" id="shell-per">/ year</span>', '<span class="wb-per-year" id="shell-per">per charge</span>'),
        ('id="shell-sub">Matches advertised price ($0 hidden fees).</p>', 'id="shell-sub">%s</p>' % shell["sub"]),
        ('id="shell-best"></div>', 'id="shell-best">%s</div>' % shell["best"]),
        ('id="shell-sticker">$0<', 'id="shell-sticker">%s<' % shell["sticker"]),
        ('id="shell-sticker-note">Advertised price<', 'id="shell-sticker-note">1 subscriber<'),
        ('id="shell-gap">$0<', 'id="shell-gap">%s<' % shell["gap"]),
        ('<div class="summary-label">Sticker Price</div>', '<div class="summary-label">Year-1 revenue</div>'),
        ('<div class="summary-label">Cost above list price</div>', '<div class="summary-label">Year-1 fees</div>'),
        ('<div class="summary-scenario">Above the advertised price</div>', '<div class="summary-scenario">Stripe</div>'),
        ('id="shell-amt-base">$0<', 'id="shell-amt-base">%s<' % shell["base"]),
        ('id="shell-title-base">Sticker Price<', 'id="shell-title-base">Fee per charge<'),
        ('id="shell-sub-base">Advertised price<', 'id="shell-sub-base">Stripe<'),
        ('id="shell-amt-hidden">$0<', 'id="shell-amt-hidden">%s<' % shell["hidden"]),
        ('id="shell-title-hidden">Cost above list price<', 'id="shell-title-hidden">Year-1 fees<'),
        ('id="shell-sub-hidden">Fees above the advertised price<', 'id="shell-sub-hidden">Stripe<'),
        ('<div class="math-drawer-body" id="shell-math"></div>', '<div class="math-drawer-body" id="shell-math">%s</div>' % shell["math"]),
        ('id="shell-row-seats" style="flex: 8 1 0px;"', 'id="shell-row-seats" style="display:none;"'),
        (
            'id="shell-cta" class="btn-cta wb-primary-cta" href="/go/whop" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="workbench">See Whop pricing &rarr;</a>',
            'id="shell-cta" class="btn-cta wb-primary-cta" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="workbench">See Whop pricing &rarr;</a>',
        ),
    ]
    for old, new in replacements:
        if old not in workbench:
            raise SystemExit("missing workbench text: " + old)
        workbench = workbench.replace(old, new, 1)
    middle = """
<p class="summary-interpretation" id="micro-lowest">%s</p>
<p class="summary-caveat" id="micro-under-ten">This charge is under $10. Paddle's pricing page says to ask for bespoke pricing, and that rate is not published. Lemon Squeezy's fee docs say to ask about custom pricing for products under $10. Both rows use the published list rate.</p>
<div class="table-wrap editorial-gap-table mobile-cards">
  <table>
    <caption>Fee per charge, share of that charge, Year-1 fees, and net revenue. One subscriber, billing add-on off, no disputes.</caption>
    <thead>
      <tr>
        <th>Provider</th>
        <th>Fee per charge</th>
        <th>Share of revenue</th>
        <th>Year-1 fees</th>
        <th>Net revenue</th>
      </tr>
    </thead>
    <tbody id="micro-tbody">%s</tbody>
  </table>
</div>
<p class="summary-caveat">US list prices for a domestic card or a US bank debit. Stripe adds 1.5%% for international cards. Lemon Squeezy adds 1.5%% outside the US and 1.5%% for PayPal. Those adders are not in the table. Paddle and Lemon Squeezy include tax handling in the list rate. Stripe's card rate does not include Stripe Tax. Whop tax add-ons are off.</p>
<section id="micro-cut">
  <h2>How to cut the fixed fee</h2>
  <ul class="key-list">
    <li><strong>Yearly billing.</strong> A $5 plan on a Stripe card is %s a charge, %s over the year (%s of each charge). One $60 charge is %s (%s).</li>
    <li><strong>ACH.</strong> That $5 plan on Stripe ACH is %s a debit (%s), %s over the year. Whop's ACH fee on the same $5 debit is %s.</li>
    <li><strong>A higher price.</strong> A $10 Stripe card charge is %s (%s). The fixed part of the card fee is a smaller share than on the $5 charge.</li>
    <li><strong>Bundling.</strong> Two $5 Stripe card charges are %s. One $10 charge is %s.</li>
  </ul>
</section>
<section>
  <h2>Who should pick which</h2>
  <ul class="key-list">
    <li>You can take a US bank debit and the billing add-on is off: Stripe's ACH rate is lower than Whop's on every price in this calculator. Turn the add-on on and a large yearly debit can make Whop lower. Paddle and Lemon Squeezy do not publish an ACH rate, so those rows say unknown.</li>
    <li>You bill a card once a year and the billing add-on is off: Whop's 2.7%% + $0.30 is lower than Stripe's 2.9%% + $0.30. The line above the table names the lower Year-1 fee, including when Stripe is lower.</li>
    <li>You want tax handling and chargebacks inside one list rate: Paddle, or Lemon Squeezy. On a small card charge those list rates are higher than Stripe. Paddle's price under $10 is not published.</li>
  </ul>
</section>
<p class="summary-interpretation"><a href="../../faq/stripe-vs-paddle-true-cost/" data-track="internal-audit">Stripe vs Paddle vs Whop</a> &middot; <a href="../../compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/" data-track="internal-audit">Gumroad vs Whop vs Lemon Squeezy</a> &middot; <a href="../stripe-billing-0-7-percent-recurring-tax-calculator/" data-track="internal-audit">Stripe Billing 0.7%% calculator</a></p>
""" % (
        shell["lowest"],
        shell["table"],
        five["per"],
        five["year"],
        five["pct"],
        five_year["per"],
        five_year["pct"],
        ach["per"],
        ach["pct"],
        ach["year"],
        ach["whopPer"],
        ten["per"],
        ten["pct"],
        payload["bundleTwo"],
        ten["per"],
    )
    # The middle string used %% so literal percents survive. The related link label
    # also contained a percent sign.
    table_end = "</table>\n</div>\n<p class=\"summary-caveat\">US list prices"
    if table_end not in middle:
        raise SystemExit("missing provider table for the Lemon Squeezy note")
    middle = middle.replace(
        table_end,
        "</table>\n</div>\n" + LEMON_SQUEEZY_WINDDOWN_NOTE + "\n<p class=\"summary-caveat\">US list prices",
        1,
    )
    middle = middle.replace("0.7%%", "0.7%")
    script = "<script>\n" + MICRO_JS + "\n" + RENDER_JS + "\n</script>\n"
    faqs = [
        (
            "How much does Stripe take from a $1 a month subscription?",
            "Stripe's US pricing page lists 2.9% + $0.30 on a successful domestic card charge. Rounded to the cent, a $1 charge is "
            + monthly["per"]
            + ", which is "
            + monthly["pct"]
            + " of the charge. Accessed 1 Dec 2026.",
        ),
        (
            "What if a $1 a month plan is billed once a year?",
            "One $12 charge uses the same 2.9% + $0.30 formula. Rounded to the cent, the fee is "
            + yearly["per"]
            + ", which is "
            + yearly["pct"]
            + " of $12. Accessed 1 Dec 2026.",
        ),
        (
            "Does ACH avoid the fixed card fee on a small subscription?",
            "Stripe's US pricing page lists ACH Direct Debit at 0.8% with a $5 cap and no 30 cent fee. Whop's fee docs list ACH at 1.5% with a $5 cap. Paddle and Lemon Squeezy do not publish an ACH rate. Accessed 1 Dec 2026.",
        ),
        (
            "Is Whop cheaper than Stripe on a $1 subscription?",
            "With the billing add-on off, a $1 card charge rounds to the same cent on Stripe and on Whop. On a yearly card charge, Whop's 2.7% + $0.30 is lower than Stripe's 2.9% + $0.30. On a US bank debit with the add-on off, Stripe's 0.8% rate is lower than Whop's 1.5% rate. The line above the table names the lower Year-1 fee for the inputs you set.",
        ),
        (
            "Does Paddle publish a lower fee under $10?",
            "Paddle's pricing page lists 5% + $0.50 per checkout transaction and says to contact them for bespoke pricing on a product under $10. That bespoke rate is not published, so this calculator uses 5% + $0.50. Accessed 1 Dec 2026.",
        ),
    ]
    return hero + workbench + middle + script, description, faqs


def insert_once(path, needle, addition):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if SLUG in text or "stripe-micro-subscription-fixed-fee-calculator" in text:
        return
    if needle not in text:
        raise SystemExit("missing insertion point in " + path)
    text = text.replace(needle, addition + needle, 1)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def patch_site(payload):
    card = """
    <div class="card" data-cat="payments">
      <span class="badge badge-high">Payments</span>
      <h3><a href="./pricing/stripe-micro-subscription-fixed-fee-calculator/">Stripe fees on a $1 subscription</a></h3>
      <p>What share of a $1 to $10 monthly plan goes to the fixed card fee, on Stripe, Paddle, Lemon Squeezy, and Whop.</p>
    </div>
"""
    directory = '        <li><a href="./pricing/stripe-micro-subscription-fixed-fee-calculator/">Stripe fees on a $1 subscription</a></li>\n'
    sitemap_line = "  <url><loc>https://saasbill.io/pricing/stripe-micro-subscription-fixed-fee-calculator/</loc><lastmod>2026-12-01T00:00:00+00:00</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>\n"
    llms_line = "- [Stripe fees on a $1 subscription](https://saasbill.io/pricing/stripe-micro-subscription-fixed-fee-calculator/): On a $1 domestic card charge, Stripe's 2.9% + $0.30 is $0.33 (33%). Billed yearly at $12 it is $0.65 (5.4%). Checked 1 Dec 2026.\n"
    billing_card = '      <h3><a href="./pricing/stripe-billing-0-7-percent-recurring-tax-calculator/">Stripe Billing 0.7% recurring revenue tax</a></h3>\n      <p>Stripe&rsquo;s 2.9% + 30&cent; base rate once 0.7% Billing, 0.5% Tax, and 0.4% Invoicing are added against Whop and Paddle.</p>\n    </div>\n'
    billing_li = '        <li><a href="./pricing/stripe-billing-0-7-percent-recurring-tax-calculator/">Stripe Billing 0.7% recurring revenue tax</a></li>\n'
    billing_url = "  <url><loc>https://saasbill.io/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/</loc><lastmod>2026-11-30T00:00:00+00:00</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>\n"
    llms_anchor = "- [Stripe Billing 0.7% Recurring Tax Calculator](https://saasbill.io/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/): Stripe 2.9% + 0.7% Billing + 0.5% Tax vs. Whop & Paddle.\n"
    for name in ("index.html", os.path.join("public", "index.html")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        changed = False
        if '<h3><a href="./pricing/stripe-micro-subscription-fixed-fee-calculator/">' not in html:
            if billing_card not in html:
                raise SystemExit("homepage anchors missing in " + name)
            html = html.replace(billing_card, billing_card + card, 1)
            changed = True
        if directory not in html:
            if billing_li not in html:
                raise SystemExit("homepage anchors missing in " + name)
            html = html.replace(billing_li, billing_li + directory, 1)
            changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(html)
    for name in ("sitemap.xml", os.path.join("public", "sitemap.xml")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            xml = handle.read()
        if SLUG not in xml:
            if billing_url not in xml:
                raise SystemExit("sitemap anchor missing in " + name)
            xml = xml.replace(billing_url, billing_url + sitemap_line, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(xml)
    for name in ("llms.txt", "llms-full.txt", os.path.join("public", "llms.txt"), os.path.join("public", "llms-full.txt")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if "stripe-micro-subscription-fixed-fee-calculator" not in text:
            if llms_anchor not in text:
                raise SystemExit("llms anchor missing in " + name)
            text = text.replace(llms_anchor, llms_anchor + llms_line, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
    backlink_pages = [
        "faq/stripe-vs-paddle-true-cost/index.html",
        "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
    ]
    for rel in backlink_pages:
        for base in (BASE_DIR, PUBLIC_DIR):
            path = os.path.join(base, rel)
            with open(path, encoding="utf-8") as handle:
                html = handle.read()
            if "stripe-micro-subscription-fixed-fee-calculator" in html:
                continue
            needle = '<section aria-labelledby="faq-heading">'
            if needle not in html:
                raise SystemExit("faq heading missing in " + path)
            html = html.replace(needle, LINK + "\n" + needle, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(html)
    queue_path = os.path.join(BASE_DIR, "data", "publishing_queue.json")
    with open(queue_path, encoding="utf-8") as handle:
        queue = json.load(handle)
    if not any(item.get("slug") == SLUG for item in queue):
        queue.append({
            "priority": max(item.get("priority", 0) for item in queue) + 1,
            "slug": SLUG,
            "title": "Stripe fees on a $1 subscription",
            "category": "Payment Processors & MoR",
            "primary_affiliate": "whop",
            "status": "published",
            "published_at": "2026-12-01",
            "url": "https://saasbill.io" + SLUG,
            "strategic_rationale": "Share of a $1 to $10 monthly subscription that goes to the fixed card fee, and the levers that cut it.",
            "verification_note": "Read 1 Dec 2026. stripe.com/pricing: domestic cards 2.9% + $0.30, ACH Direct Debit 0.8% capped at $5, dispute received fee $15. stripe.com/billing/pricing: Billing 0.7% of volume, same card and ACH rates. paddle.com/pricing: 5% + $0.50, bespoke pricing under $10 not published, chargebacks included. lemonsqueezy.com/pricing: 5% + $0.50, extra fees mentioned without amounts, no per-dispute fee. docs.lemonsqueezy.com/help/getting-started/fees: +0.5% on subscription payments, custom pricing under $10, no per-dispute fee. docs.whop.com/fees: 2.7% + $0.30 domestic cards, ACH 1.5% capped at $5, Billing 0.5% when enabled, card dispute $15. whop.com/pricing did not show a rate card, so Whop rates are not verified on that URL.",
        })
        with open(queue_path, "w", encoding="utf-8") as handle:
            json.dump(queue, handle, indent=2, ensure_ascii=False)
            handle.write("\n")


def build():
    payload = load_payload()
    assert_payload(payload)
    body, description, faqs = build_body(payload)
    full_title = TITLE + " – saasbill.io"
    if len(full_title) > 60:
        raise SystemExit("title is %s characters" % len(full_title))
    for banned in ("\u2014", "Best option", "Best choice", "Winner", "$0.00"):
        if banned in body:
            raise SystemExit("banned copy: " + banned)
    render_page(
        REL,
        TITLE,
        description,
        SLUG,
        body,
        faqs=faqs,
        published_date="2026-12-01",
        modified_datetime=MODIFIED,
    )
    patch_site(payload)
    print("built", SLUG)


if __name__ == "__main__":
    build()
