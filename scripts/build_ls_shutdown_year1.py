"""Year-1 cost of leaving Lemon Squeezy before it stops processing.

Rates read 14 Dec 2026 on each vendor's own pricing page:
- https://www.lemonsqueezy.com/pricing: 5% + 50 cents. Extra fees exist; amounts are on the fees doc.
- https://docs.lemonsqueezy.com/help/getting-started/fees: +1.5% international, +1.5% PayPal, +0.5% subscriptions.
- https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy: stops processing 31 Mar 2027. New sign-ups closed 16 Nov 2026.
- https://docs.lemonsqueezy.com/migration/faq: 5% + 50 cents today. Managed Payments is 3.5% plus Stripe processing. Migrating merchants pay 1.5% through 1 Dec 2027, from the day the toolkit is installed.
- https://docs.lemonsqueezy.com/migration/guide/faqs: end-to-end migration is expected to take four to eight weeks. Eligible subscriptions move after mapping, review, and a 14-day notice. Customer copy does not move subscriptions by itself.
- https://stripe.com/pricing: domestic cards 2.9% + $0.30. Managed Payments 3.5% per successful transaction, payments pricing separate. Billing 0.7%. Tax Basic 0.5%.
- https://stripe.com/pricing/local-payment-methods: +1.5% international cards, +1% if currency conversion is required.
- https://www.paddle.com/pricing: 5% + 50 cents per checkout. Merchant of record. Product under $10 is bespoke, rate not published.
- https://polar.sh/docs/merchant-of-record/fees: Starter 5% + 50 cents and no monthly fee. Pro $20, 3.8% + 40 cents. Growth $100, 3.6% + 35 cents. Scale $400, 3.4% + 30 cents. +1.5% for cards issued outside the US. Early Member is only for organizations created before 27 May 2026.
- https://www.creem.io/pricing: 3.9% + $0.40. No monthly fee. No international card fee. A currency-conversion fee and a payout fee are not on this page.
- https://docs.whop.com/fees: 2.7% + $0.30 domestic cards. +1.5% international. +1% if currency conversion applies. Same domestic rate as the Gumroad vs Whop vs Lemon Squeezy page.
"""
import json
import math
import os
import re
from datetime import date

from layout import BASE_DIR, PUBLIC_DIR, render_page, render_workbench

TITLE = "Lemon Squeezy move: Year-1 fees"
REL = "exit/lemon-squeezy-shutdown-migration-year-1-cost/index.html"
SLUG = "/exit/lemon-squeezy-shutdown-migration-year-1-cost/"
MODIFIED = "2026-12-14T00:00:00+00:00"
CHECKED = "Checked 14 Dec 2026."
WHOP_GO = "/go/whop"

ANCHOR = date(2026, 12, 14)
YEAR_DAYS = (date(2027, 12, 14) - ANCHOR).days
LS_MAX_DAYS = (date(2027, 3, 31) - ANCHOR).days
PROMO_DAYS = (date(2027, 12, 1) - ANCHOR).days

POLAR = (
    ("Polar Starter", 500, 50, 0),
    ("Polar Pro", 380, 40, 2000),
    ("Polar Growth", 360, 35, 10000),
    ("Polar Scale", 340, 30, 40000),
)

MONTH_LABELS = (
    "Move now",
    "0.5 month",
    "1 month",
    "1.5 months",
    "2 months",
    "2.5 months",
    "3 months",
    "Until 31 Mar 2027",
)


def iround(value):
    return int(math.floor(float(value) + 0.5))


def money(cents):
    cents = int(cents)
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    if cents == 0:
        return "$0"
    dollars, rem = divmod(cents, 100)
    if rem == 0:
        return "%s$%s" % (sign, f"{dollars:,}")
    return "%s$%s.%02d" % (sign, f"{dollars:,}", rem)


def percent_text(bps):
    whole, frac = divmod(int(bps), 100)
    if frac == 0:
        return "%d%%" % whole
    text = "%d.%02d" % (whole, frac)
    text = text.rstrip("0").rstrip(".")
    return text + "%"


def days_on_ls(step):
    step = int(step)
    if step >= 7:
        return LS_MAX_DAYS
    if step <= 0:
        return 0
    return min(LS_MAX_DAYS, iround(step / 2.0 * YEAR_DAYS / 12.0))


def piece(monthly_cents, txn, days, bps, fixed_cents, plan_cents=0):
    if days <= 0:
        return 0
    revenue = monthly_cents * 12.0 * days / YEAR_DAYS
    percent = iround(revenue * bps / 10000.0)
    fixed = iround(fixed_cents * txn * 12.0 * days / YEAR_DAYS)
    plan = iround(plan_cents * 12.0 * days / YEAR_DAYS)
    return percent + fixed + plan


def calc_move(monthly_dollars, txn, step):
    monthly_cents = iround(float(monthly_dollars) * 100)
    txn = float(txn)
    step = int(step)
    ls_days = days_on_ls(step)
    dest_days = YEAR_DAYS - ls_days
    promo_days = max(0, PROMO_DAYS - ls_days)
    standard_days = YEAR_DAYS - max(ls_days, PROMO_DAYS)
    ls_cents = piece(monthly_cents, txn, ls_days, 500, 50)
    stay_cents = piece(monthly_cents, txn, LS_MAX_DAYS, 500, 50)

    def after(bps, fixed, plan=0):
        return ls_cents + piece(monthly_cents, txn, dest_days, bps, fixed, plan)

    polar_rows = []
    for name, bps, fixed, plan in POLAR:
        polar_rows.append({
            "name": name,
            "bps": bps,
            "fixed": fixed,
            "plan": plan,
            "total": after(bps, fixed, plan),
        })
    polar = min(polar_rows, key=lambda row: (row["total"], row["plan"], row["name"]))
    smp = (
        ls_cents
        + piece(monthly_cents, txn, promo_days, 150, 0)
        + piece(monthly_cents, txn, promo_days, 290, 30)
        + piece(monthly_cents, txn, standard_days, 350, 0)
        + piece(monthly_cents, txn, standard_days, 290, 30)
    )
    rows = [
        {"id": "stay", "name": "Lemon Squeezy until 31 Mar 2027", "total": None, "known": stay_cents},
        {"id": "smp", "name": "Stripe Managed Payments", "total": smp},
        {"id": "stripe", "name": "Stripe", "total": after(290, 30)},
        {"id": "paddle", "name": "Paddle", "total": after(500, 50)},
        {"id": "polar", "name": polar["name"], "total": polar["total"], "bps": polar["bps"], "fixed": polar["fixed"], "plan": polar["plan"]},
        {"id": "creem", "name": "Creem", "total": after(390, 40)},
        {"id": "whop", "name": "Whop", "total": after(270, 30)},
    ]
    known = [row for row in rows if row["total"] is not None]
    low = min(row["total"] for row in known)
    winners = [row for row in known if row["total"] == low]
    return {
        "ls_days": ls_days,
        "dest_days": dest_days,
        "promo_days": promo_days,
        "standard_days": standard_days,
        "ls_cents": ls_cents,
        "stay_cents": stay_cents,
        "rows": rows,
        "polar_plans": polar_rows,
        "lowest": winners,
    }


def rate_for(row):
    if row["id"] == "stay":
        return "5% + $0.50"
    if row["id"] == "smp":
        return "1.5% + 2.9% + $0.30 until 1 Dec 2027, then 3.5% + 2.9% + $0.30"
    if row["id"] == "stripe":
        return "2.9% + $0.30"
    if row["id"] == "paddle":
        return "5% + $0.50"
    if row["id"] == "creem":
        return "3.9% + $0.40"
    if row["id"] == "whop":
        return "2.7% + $0.30"
    plan = ""
    if row.get("plan"):
        plan = ", plus %s a month" % money(row["plan"])
    return "%s + %s%s" % (percent_text(row["bps"]), money(row["fixed"]), plan)


SOURCES = {
    "stay": [("Lemon Squeezy pricing", "https://www.lemonsqueezy.com/pricing")],
    "smp": [
        ("Stripe pricing", "https://stripe.com/pricing"),
        ("Lemon Squeezy wind-down FAQ", "https://docs.lemonsqueezy.com/migration/faq"),
    ],
    "stripe": [("Stripe pricing", "https://stripe.com/pricing")],
    "paddle": [("Paddle pricing", "https://www.paddle.com/pricing")],
    "polar": [("Polar fees", "https://polar.sh/docs/merchant-of-record/fees")],
    "creem": [("Creem pricing", "https://www.creem.io/pricing")],
    "whop": [("Whop fees", "https://docs.whop.com/fees")],
}


def source_html(row_id):
    parts = []
    for label, url in SOURCES[row_id]:
        parts.append(
            '<a class="src-link" href="%s" target="_blank" rel="noopener">%s</a> <span class="src-date">%s</span>'
            % (url, label, CHECKED)
        )
    return " ".join(parts)


def fee_html(row):
    if row["total"] is None:
        body = "unknown"
        note = '<p class="summary-caveat">Fees through 31 Mar 2027: %s. The rest of the year is unknown.</p>' % money(row["known"])
    else:
        body = money(row["total"])
        note = ""
    if row["id"] == "whop":
        note += (
            '<p class="summary-caveat"><a class="btn-secondary" href="%s" target="_blank" rel="sponsored nofollow noopener" '
            'data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="table-row">See Whop pricing &rarr;</a></p>'
            '<p class="summary-caveat"><a class="footer-disclosure" href="../../index.html#methodology">Some links are affiliate links. They never change the math.</a></p>'
        ) % WHOP_GO
    return body + note


def row_html(row):
    return (
        "<tr>"
        '<td data-label="Option">%s</td>'
        '<td data-label="Rate">%s</td>'
        '<td data-label="Year-1 fees">%s</td>'
        '<td data-label="Source">%s</td>'
        "</tr>"
    ) % (row["name"], rate_for(row), fee_html(row), source_html(row["id"]))


def lowest_label(result):
    names = [row["name"] for row in result["lowest"]]
    if len(names) == 1:
        return "Lowest Year-1 cost: %s" % names[0]
    return "Lowest Year-1 cost: %s" % " and ".join(names)


CALC_JS = r"""
function iround(value) {
  return Math.floor(value + 0.5);
}
function moneyLs(cents) {
  var n = Math.round(cents);
  var sign = n < 0 ? "-" : "";
  n = Math.abs(n);
  if (n === 0) return "$0";
  var dollars = Math.floor(n / 100);
  var rem = n % 100;
  var body = String(dollars);
  var i = body.length - 3;
  while (i > 0) {
    body = body.slice(0, i) + "," + body.slice(i);
    i -= 3;
  }
  if (rem === 0) return sign + "$" + body;
  var frac = rem < 10 ? "0" + rem : String(rem);
  return sign + "$" + body + "." + frac;
}
function percentText(bps) {
  var whole = Math.floor(bps / 100);
  var frac = bps % 100;
  if (frac === 0) return String(whole) + "%";
  var text = String(whole) + "." + (frac < 10 ? "0" : "") + String(frac);
  text = text.replace(/0+$/, "").replace(/\.$/, "");
  return text + "%";
}
function daysOnLs(step) {
  step = Math.round(step);
  if (step >= 7) return 107;
  if (step <= 0) return 0;
  return Math.min(107, iround(step / 2 * 365 / 12));
}
function piece(monthlyCents, txn, days, bps, fixedCents, planCents) {
  if (days <= 0) return 0;
  var revenue = monthlyCents * 12 * days / 365;
  var percent = iround(revenue * bps / 10000);
  var fixed = iround(fixedCents * txn * 12 * days / 365);
  var plan = iround((planCents || 0) * 12 * days / 365);
  return percent + fixed + plan;
}
var POLAR_PLANS = [
  ["Polar Starter", 500, 50, 0],
  ["Polar Pro", 380, 40, 2000],
  ["Polar Growth", 360, 35, 10000],
  ["Polar Scale", 340, 30, 40000]
];
var MONTH_LABELS = ["Move now", "0.5 month", "1 month", "1.5 months", "2 months", "2.5 months", "3 months", "Until 31 Mar 2027"];
function calcLsMove(monthlyDollars, txn, step) {
  var monthlyCents = iround(Number(monthlyDollars) * 100);
  txn = Number(txn);
  step = Math.round(step);
  var lsDays = daysOnLs(step);
  var destDays = 365 - lsDays;
  var promoDays = Math.max(0, 352 - lsDays);
  var standardDays = 365 - Math.max(lsDays, 352);
  var lsCents = piece(monthlyCents, txn, lsDays, 500, 50, 0);
  var stayCents = piece(monthlyCents, txn, 107, 500, 50, 0);
  function after(bps, fixed, plan) {
    return lsCents + piece(monthlyCents, txn, destDays, bps, fixed, plan || 0);
  }
  var polar = null;
  var plans = [];
  for (var p = 0; p < POLAR_PLANS.length; p++) {
    var plan = POLAR_PLANS[p];
    var total = after(plan[1], plan[2], plan[3]);
    var row = {name: plan[0], bps: plan[1], fixed: plan[2], plan: plan[3], total: total};
    plans.push(row);
    if (!polar || total < polar.total || (total === polar.total && plan[3] < polar.plan)) polar = row;
  }
  var smp = lsCents
    + piece(monthlyCents, txn, promoDays, 150, 0, 0)
    + piece(monthlyCents, txn, promoDays, 290, 30, 0)
    + piece(monthlyCents, txn, standardDays, 350, 0, 0)
    + piece(monthlyCents, txn, standardDays, 290, 30, 0);
  return {
    lsDays: lsDays,
    destDays: destDays,
    promoDays: promoDays,
    standardDays: standardDays,
    lsCents: lsCents,
    stayCents: stayCents,
    smp: smp,
    stripe: after(290, 30, 0),
    paddle: after(500, 50, 0),
    polar: polar,
    plans: plans,
    creem: after(390, 40, 0),
    whop: after(270, 30, 0)
  };
}
"""

RENDER_JS = r"""
function rateText(id, polar) {
  if (id === "stay" || id === "paddle") return "5% + $0.50";
  if (id === "smp") return "1.5% + 2.9% + $0.30 until 1 Dec 2027, then 3.5% + 2.9% + $0.30";
  if (id === "stripe") return "2.9% + $0.30";
  if (id === "creem") return "3.9% + $0.40";
  if (id === "whop") return "2.7% + $0.30";
  var extra = polar.plan ? ", plus " + moneyLs(polar.plan) + " a month" : "";
  return percentText(polar.bps) + " + " + moneyLs(polar.fixed) + extra;
}
function sourceCell(id) {
  var checked = '<span class="src-date">Checked 14 Dec 2026.</span>';
  var links = {
    stay: [['Lemon Squeezy pricing', 'https://www.lemonsqueezy.com/pricing']],
    smp: [['Stripe pricing', 'https://stripe.com/pricing'], ['Lemon Squeezy wind-down FAQ', 'https://docs.lemonsqueezy.com/migration/faq']],
    stripe: [['Stripe pricing', 'https://stripe.com/pricing']],
    paddle: [['Paddle pricing', 'https://www.paddle.com/pricing']],
    polar: [['Polar fees', 'https://polar.sh/docs/merchant-of-record/fees']],
    creem: [['Creem pricing', 'https://www.creem.io/pricing']],
    whop: [['Whop fees', 'https://docs.whop.com/fees']]
  };
  return links[id].map(function (pair) {
    return '<a class="src-link" href="' + pair[1] + '" target="_blank" rel="noopener">' + pair[0] + '</a> ' + checked;
  }).join(" ");
}
function feeCell(id, amount, known) {
  var body = amount === null ? "unknown" : moneyLs(amount);
  var note = "";
  if (amount === null) {
    note = '<p class="summary-caveat">Fees through 31 Mar 2027: ' + moneyLs(known) + '. The rest of the year is unknown.</p>';
  }
  if (id === "whop") {
    note += '<p class="summary-caveat"><a class="btn-secondary" href="/go/whop" target="_blank" rel="sponsored nofollow noopener" data-track="vendor-cta" data-vendor="whop-payments" data-cta-location="table-row">See Whop pricing &rarr;</a></p>';
    note += '<p class="summary-caveat"><a class="footer-disclosure" href="../../index.html#methodology">Some links are affiliate links. ' + 'They never change the math.</a></p>';
  }
  return body + note;
}
var lsLastMode = "sales";
function readInputs() {
  var revenue = Number(document.getElementById("ls-revenue").value);
  var mode = document.getElementById("ls-mode").value;
  var amount = Number(document.getElementById("ls-amount").value);
  var step = Number(document.getElementById("ls-months").value);
  var txn = mode === "aov" ? revenue / amount : amount;
  return {revenue: revenue, mode: mode, amount: amount, step: step, txn: txn};
}
function renderLsMove() {
  var slider = document.getElementById("ls-amount");
  var mode = document.getElementById("ls-mode").value;
  var revenue = Number(document.getElementById("ls-revenue").value);
  if (mode !== lsLastMode) {
    var current = Number(slider.value);
    if (mode === "aov") {
      slider.min = "5";
      slider.max = "500";
      slider.value = String(Math.max(5, Math.min(500, Math.round(revenue / Math.max(current, 1)))));
      slider.setAttribute("aria-label", "Average order value");
    } else {
      slider.min = "1";
      slider.max = "2000";
      slider.value = String(Math.max(1, Math.min(2000, Math.round(revenue / Math.max(current, 1)))));
      slider.setAttribute("aria-label", "Sales per month");
    }
    lsLastMode = mode;
  }
  var input = readInputs();
  document.getElementById("ls-revenue-val").textContent = moneyLs(iround(input.revenue * 100));
  document.getElementById("ls-amount-label").textContent = input.mode === "aov" ? "Average order value" : "Sales per month";
  document.getElementById("ls-amount-val").textContent = input.mode === "aov" ? moneyLs(iround(input.amount * 100)) : String(input.amount);
  document.getElementById("ls-months-val").textContent = MONTH_LABELS[input.step] || MONTH_LABELS[0];
  var order = input.txn ? input.revenue / input.txn : 0;
  document.getElementById("ls-derived").textContent = input.mode === "aov"
    ? ("Sales per month: " + (Math.round(input.txn * 100) / 100))
    : ("Average order value: " + moneyLs(iround(order * 100)));
  var result = calcLsMove(input.revenue, input.txn, input.step);
  var options = [
    {id: "stay", name: "Lemon Squeezy until 31 Mar 2027", total: null, known: result.stayCents},
    {id: "smp", name: "Stripe Managed Payments", total: result.smp},
    {id: "stripe", name: "Stripe", total: result.stripe},
    {id: "paddle", name: "Paddle", total: result.paddle},
    {id: "polar", name: result.polar.name, total: result.polar.total},
    {id: "creem", name: "Creem", total: result.creem},
    {id: "whop", name: "Whop", total: result.whop}
  ];
  var low = options[1].total;
  options.forEach(function (row) {
    if (row.total !== null && row.total < low) low = row.total;
  });
  var names = options.filter(function (row) { return row.total === low; }).map(function (row) { return row.name; });
  var html = options.map(function (row) {
    return "<tr><td data-label=\"Option\">" + row.name + "</td><td data-label=\"Rate\">" + rateText(row.id, result.polar) + "</td><td data-label=\"Year-1 fees\">" + feeCell(row.id, row.total, row.known) + "</td><td data-label=\"Source\">" + sourceCell(row.id) + "</td></tr>";
  }).join("");
  document.getElementById("ls-tbody").innerHTML = html;
  var dest = low - result.lsCents;
  document.getElementById("shell-product").textContent = names.join(" and ");
  document.getElementById("shell-quote").textContent = "True Year-1 cost";
  document.getElementById("shell-big").textContent = moneyLs(low);
  document.getElementById("shell-best").textContent = "Lowest Year-1 cost: " + names.join(" and ");
  document.getElementById("shell-amt-base").textContent = moneyLs(result.lsCents);
  document.getElementById("shell-amt-hidden").textContent = moneyLs(dest);
  document.getElementById("shell-sticker").textContent = moneyLs(result.lsCents);
  document.getElementById("shell-gap").textContent = dest > 0 ? "+" + moneyLs(dest) : "$0";
  document.getElementById("shell-sticker-note").textContent = result.lsDays + " days on Lemon Squeezy";
  var parts = Math.max(1, result.lsCents + dest);
  document.getElementById("shell-row-base").style.flex = ((result.lsCents / parts) * 100) + " 1 0px";
  document.getElementById("shell-row-hidden").style.flex = ((dest / parts) * 100) + " 1 0px";
  var lines = [];
  if (result.lsDays > 0) lines.push("Lemon Squeezy, " + result.lsDays + " days: " + moneyLs(result.lsCents) + ".");
  else lines.push("No days on Lemon Squeezy before the move.");
  if (names.indexOf("Stripe Managed Payments") !== -1) {
    lines.push("Then " + result.promoDays + " days at the 1.5% Managed Payments rate plus Stripe processing, and " + result.standardDays + " days at 3.5% plus Stripe processing.");
  } else {
    lines.push("Then " + result.destDays + " days on " + names.join(" and ") + ": " + moneyLs(dest) + ".");
  }
  lines.push("Total " + moneyLs(low) + ".");
  document.getElementById("shell-math").innerHTML = "<p>" + lines.join(" ") + "</p>";
}
["ls-revenue", "ls-mode", "ls-amount", "ls-months"].forEach(function (id) {
  var el = document.getElementById(id);
  el.addEventListener("input", renderLsMove);
  el.addEventListener("change", renderLsMove);
});
renderLsMove();
"""


def math_html(result):
    low = result["lowest"][0]["total"]
    dest = low - result["ls_cents"]
    names = [row["name"] for row in result["lowest"]]
    bits = []
    if result["ls_days"] > 0:
        bits.append("Lemon Squeezy, %s days: %s." % (result["ls_days"], money(result["ls_cents"])))
    else:
        bits.append("No days on Lemon Squeezy before the move.")
    if "Stripe Managed Payments" in names:
        bits.append(
            "Then %s days at the 1.5%% Managed Payments rate plus Stripe processing, and %s days at 3.5%% plus Stripe processing."
            % (result["promo_days"], result["standard_days"])
        )
    else:
        bits.append("Then %s days on %s: %s." % (result["dest_days"], " and ".join(names), money(dest)))
    bits.append("Total %s." % money(low))
    return "<p>%s</p>" % " ".join(bits)


def build_body(result):
    low = result["lowest"]
    names = [row["name"] for row in low]
    joined = " and ".join(names)
    amount = money(low[0]["total"])
    lead = (
        "At $5,000 a month and 100 sales, staying on Lemon Squeezy until 31 Mar 2027 and then using %s costs %s in fees over the next year."
        % (joined, amount)
    )
    description = (
        "Year-1 fees to leave Lemon Squeezy before 31 Mar 2027. At $5,000 a month, %s is %s. Checked 14 Dec 2026."
        % (joined, amount)
    )
    if len(description) > 155:
        raise SystemExit("description is %s characters" % len(description))
    rows = "\n".join(row_html(row) for row in result["rows"])
    dest = low[0]["total"] - result["ls_cents"]
    parts = max(1, result["ls_cents"] + dest)
    base_flex = result["ls_cents"] / parts * 100
    hidden_flex = dest / parts * 100
    controls = """
        <div class="wb-control-item">
          <label class="wb-control-label" for="ls-revenue">Monthly revenue <span class="val-pill" id="ls-revenue-val">$5,000</span></label>
          <div class="wb-slider-row">
            <input type="range" id="ls-revenue" min="100" max="50000" step="100" value="5000" aria-label="Monthly revenue" data-track="calculator-control" data-control="revenue" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="ls-mode">Sales or average order</label>
          <select id="ls-mode" class="wb-tool-select" data-track="calculator-control" data-control="mode">
            <option value="sales" selected>Sales per month</option>
            <option value="aov">Average order value</option>
          </select>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="ls-amount"><span id="ls-amount-label">Sales per month</span> <span class="val-pill" id="ls-amount-val">100</span></label>
          <div class="wb-slider-row">
            <input type="range" id="ls-amount" min="1" max="2000" step="1" value="100" aria-label="Sales per month" data-track="calculator-control" data-control="sales" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="ls-months">Months on Lemon Squeezy before the move <span class="val-pill" id="ls-months-val">Until 31 Mar 2027</span></label>
          <div class="wb-slider-row">
            <input type="range" id="ls-months" min="0" max="7" step="1" value="7" aria-label="Months on Lemon Squeezy before the move" data-track="calculator-control" data-control="months" />
          </div>
        </div>
        <p class="summary-caveat" id="ls-derived">Average order value: $50</p>
"""
    hero = """
<section class="hero editorial-hero editorial-hero-wrap">
  <h1>Lemon Squeezy shutdown: Year-1 cost of moving</h1>
  <p class="lead">%s</p>
  <p class="src-cluster"><a class="src-link" href="https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy" target="_blank" rel="noopener">Lemon Squeezy announcement</a> <span class="src-date">%s</span> <a class="src-link" href="https://docs.lemonsqueezy.com/migration/faq" target="_blank" rel="noopener">Wind-down FAQ</a> <span class="src-date">%s</span></p>
</section>
""" % (lead, CHECKED, CHECKED)
    workbench = render_workbench(
        controls,
        controls_title="Your sales",
        chart_title="Year-1 fees",
        cta_href="#fees",
        cta_label="See the fee table",
        cta_vendor="saasbill",
    )
    replacements = [
        ('id="shell-product">Year-1 total<', 'id="shell-product">%s<' % joined),
        ('id="shell-big">$0<', 'id="shell-big">%s<' % amount),
        ('id="shell-quote">True Year-1 cost<', 'id="shell-quote">Year-1 fees<'),
        ('id="shell-sub">Matches advertised price ($0 hidden fees).</p>', 'id="shell-sub">Fees before the move plus fees after the move.</p>'),
        ('id="shell-best"></div>', 'id="shell-best">%s</div>' % lowest_label(result)),
        ('id="shell-sticker">$0<', 'id="shell-sticker">%s<' % money(result["ls_cents"])),
        ('id="shell-sticker-note">Advertised price<', 'id="shell-sticker-note">%s days on Lemon Squeezy<' % result["ls_days"]),
        ('id="shell-gap">$0<', 'id="shell-gap">+%s<' % money(dest)),
        ('<div class="summary-label">Sticker Price</div>', '<div class="summary-label">Fees before the move</div>'),
        ('<div class="summary-label">Cost above list price</div>', '<div class="summary-label">Fees after the move</div>'),
        ('<div class="summary-scenario">Above the advertised price</div>', '<div class="summary-scenario">%s</div>' % joined),
        ('id="shell-amt-base">$0<', 'id="shell-amt-base">%s<' % money(result["ls_cents"])),
        ('id="shell-title-base">Sticker Price<', 'id="shell-title-base">Fees before the move<'),
        ('id="shell-sub-base">Advertised price<', 'id="shell-sub-base">Lemon Squeezy<'),
        ('id="shell-amt-hidden">$0<', 'id="shell-amt-hidden">%s<' % money(dest)),
        ('id="shell-title-hidden">Cost above list price<', 'id="shell-title-hidden">Fees after the move<'),
        ('id="shell-sub-hidden">Fees above the advertised price<', 'id="shell-sub-hidden">%s<' % joined),
        ('<div class="math-drawer-body" id="shell-math"></div>', '<div class="math-drawer-body" id="shell-math">%s</div>' % math_html(result)),
        ('id="shell-row-seats" style="flex: 8 1 0px;"', 'id="shell-row-seats" style="display:none;"'),
        ('id="shell-row-base" style="flex: 40 1 0px;"', 'id="shell-row-base" style="flex: %s 1 0px;"' % base_flex),
        ('id="shell-row-hidden" style="flex: 52 1 0px;"', 'id="shell-row-hidden" style="flex: %s 1 0px;"' % hidden_flex),
    ]
    for old, new in replacements:
        if old not in workbench:
            raise SystemExit("missing workbench text: " + old)
        workbench = workbench.replace(old, new, 1)
    middle = """
<div class="table-wrap editorial-gap-table mobile-cards" id="fees">
  <table>
    <caption>Year-1 fees for US domestic cards in USD. The Lemon Squeezy row stops on 31 Mar 2027, so its year total is unknown.</caption>
    <thead>
      <tr>
        <th>Option</th>
        <th>Rate</th>
        <th>Year-1 fees</th>
        <th>Source</th>
      </tr>
    </thead>
    <tbody id="ls-tbody">
      %s
    </tbody>
  </table>
</div>
<details class="full-table-disclosure below-disclosure">
  <summary class="full-table-summary">
    <span class="below-disclosure-title">What this total leaves out</span>
    <span class="full-table-toggle-pill" aria-hidden="true">&darr;</span>
  </summary>
  <div class="full-table-body">
    <ul class="key-list">
      <li>The year is 14 Dec 2026 to 14 Dec 2027 (365 days). 31 Mar 2027 is day 107. 1 Dec 2027 is day 352. The last slider step uses all 107 days.</li>
      <li>International cards and currency conversion are not applied. Stripe and Whop publish +1.5%% for international cards and +1%% when currency conversion applies. Polar publishes +1.5%% for cards issued outside the US. Lemon Squeezy publishes +1.5%% outside the US. Paddle does not publish a separate international or currency-conversion fee. Creem's pricing page says there is no international card fee. A Creem currency-conversion fee is not published.</li>
      <li>Separate subscription percents are not applied: Lemon Squeezy +0.5%%, Whop Billing 0.5%% when enabled, and Stripe Billing 0.7%%. Paddle, Creem, and Polar Starter, Pro, Growth, and Scale include subscription billing in the list rate.</li>
      <li>On plain Stripe, sales tax and VAT stay with you. That compliance cost is not published. Stripe Tax Basic is 0.5%% and is not added. Stripe Managed Payments, Paddle, Polar, Creem, and Lemon Squeezy handle indirect tax on the cited pages. Whop tax is 0.5%% or 2%% only when that option is on, and it is not added.</li>
      <li>Payout fees are not in the total. Polar's payout amount is not published. Creem's payout fee is not published on its pricing page. Whop lists next-day ACH at $2.50 a payout. The number of payouts is not an input, so that fee is not added.</li>
      <li>A custom rate for a product under $10 is not published by Paddle or by Lemon Squeezy. The rows use the published list rate.</li>
      <li>Polar's published plans are Starter at 5%% + $0.50 with no monthly fee, Pro at $20 a month and 3.8%% + $0.40, Growth at $100 a month and 3.6%% + $0.35, and Scale at $400 a month and 3.4%% + $0.30. The table uses the plan with the lower Year-1 fee. Early Member, 4%% + $0.40 and an extra 0.5%% on subscriptions, applies only to organizations created before 27 May 2026. A new Polar account does not get it.</li>
      <li>Lemon Squeezy says an end-to-end migration is expected to take four to eight weeks. A longer migration is unknown.</li>
      <li>Churn from customers entering a card again is unknown.</li>
    </ul>
    <p class="src-cluster"><a class="src-link" href="https://stripe.com/pricing/local-payment-methods" target="_blank" rel="noopener">Stripe local payment methods</a> <span class="src-date">%s</span> <a class="src-link" href="https://docs.lemonsqueezy.com/help/getting-started/fees" target="_blank" rel="noopener">Lemon Squeezy fees</a> <span class="src-date">%s</span> <a class="src-link" href="https://docs.lemonsqueezy.com/migration/guide/faqs" target="_blank" rel="noopener">Migration FAQ</a> <span class="src-date">%s</span></p>
  </div>
</details>
<script>
%s
%s
</script>
""" % (rows, CHECKED, CHECKED, CHECKED, CALC_JS, RENDER_JS)
    middle = middle.replace("%%", "%")
    faqs = [
        (
            "When does Lemon Squeezy stop?",
            "Lemon Squeezy stops processing payments on 31 Mar 2027. The wind-down FAQ says that date will not be extended. New store sign-ups closed on 16 Nov 2026. Checked 14 Dec 2026.",
        ),
        (
            "Can subscriptions move automatically?",
            "No. Copying customer records does not move subscriptions. Eligible card subscriptions move later, after product mapping, an eligibility review, and a 14-day notice. PayPal subscriptions do not move to Stripe Managed Payments. A move to another provider is not automatic: only card subscriptions are eligible for that data export, and the new provider sets the steps. Lemon Squeezy says an end-to-end migration is expected to take four to eight weeks. Anything longer is unknown. Churn from customers entering a card again is unknown. Checked 14 Dec 2026.",
        ),
        (
            "What does Stripe Managed Payments cost for migrating merchants?",
            "Stripe lists 3.5% per successful Managed Payments transaction, plus its payment processing fee. US domestic cards are 2.9% + $0.30. Lemon Squeezy says merchants who migrate pay 1.5% instead of 3.5% through 1 Dec 2027, starting when the migration toolkit is installed. Processing fees still apply. After 1 Dec 2027 the Managed Payments fee is 3.5%. Stripe is the merchant of record on this path and handles sales tax, VAT, and GST. Checked 14 Dec 2026.",
        ),
    ]
    return hero + workbench + middle, description, faqs, lead


def patch_site():
    card = """
    <div class="card" data-cat="payments">
      <span class="badge badge-high">Payments</span>
      <h3><a href="./exit/lemon-squeezy-shutdown-migration-year-1-cost/">Lemon Squeezy shutdown Year-1 cost</a></h3>
      <p>Year-1 fees to leave Lemon Squeezy before it stops on 31 Mar 2027, across Stripe Managed Payments, Paddle, Polar, Creem, and Whop.</p>
    </div>
"""
    directory = '        <li><a href="./exit/lemon-squeezy-shutdown-migration-year-1-cost/">Lemon Squeezy shutdown Year-1 cost</a></li>\n'
    gumroad_card_end = """      <p>Net creator payouts after Gumroad&rsquo;s 10% + 50&cent; (+ 2.9% + 30&cent;), Lemon Squeezy&rsquo;s 5% + 50&cent;, and Whop&rsquo;s 2.7% + 30&cent;.</p>
    </div>
"""
    gumroad_li = '        <li><a href="./compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/">Gumroad vs Whop vs Lemon Squeezy take rate</a></li>\n'
    sitemap_line = "  <url><loc>https://saasbill.io/exit/lemon-squeezy-shutdown-migration-year-1-cost/</loc><lastmod>2026-12-14T00:00:00+00:00</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>\n"
    llms_anchor = "- [Gumroad vs. Whop vs. Lemon Squeezy Net Payout Calculator](https://saasbill.io/compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/): Creator & SaaS take rates.\n"
    llms_line = "- [Lemon Squeezy shutdown Year-1 cost](https://saasbill.io/exit/lemon-squeezy-shutdown-migration-year-1-cost/): Lemon Squeezy stops processing on 31 Mar 2027. Year-1 fees cover the months still on Lemon Squeezy, then Stripe Managed Payments, Stripe, Paddle, Polar, Creem, or Whop. Checked 14 Dec 2026.\n"
    link = '<p class="summary-interpretation"><a href="/exit/lemon-squeezy-shutdown-migration-year-1-cost/" data-track="internal-audit">Lemon Squeezy shutdown Year-1 cost</a></p>\n'
    for name in ("index.html", os.path.join("public", "index.html")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        changed = False
        if '<h3><a href="./exit/lemon-squeezy-shutdown-migration-year-1-cost/">' not in html:
            if gumroad_card_end not in html:
                raise SystemExit("homepage anchors missing in " + name)
            html = html.replace(gumroad_card_end, gumroad_card_end + card, 1)
            changed = True
        if directory not in html:
            if gumroad_li not in html:
                raise SystemExit("homepage anchors missing in " + name)
            html = html.replace(gumroad_li, gumroad_li + directory, 1)
            changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(html)
    for name in ("sitemap.xml", os.path.join("public", "sitemap.xml")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            xml = handle.read()
        if SLUG not in xml:
            if "</urlset>" not in xml:
                raise SystemExit("sitemap close missing in " + name)
            xml = xml.replace("</urlset>", sitemap_line + "</urlset>", 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(xml)
    for name in ("llms.txt", "llms-full.txt", os.path.join("public", "llms.txt"), os.path.join("public", "llms-full.txt")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if "lemon-squeezy-shutdown-migration-year-1-cost" not in text:
            if llms_anchor not in text:
                raise SystemExit("llms anchor missing in " + name)
            text = text.replace(llms_anchor, llms_anchor + llms_line, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
    backlinks = [
        "faq/stripe-vs-paddle-true-cost/index.html",
        "compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html",
        "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
    ]
    for rel in backlinks:
        for base in (BASE_DIR, PUBLIC_DIR):
            path = os.path.join(base, rel)
            with open(path, encoding="utf-8") as handle:
                html = handle.read()
            if "lemon-squeezy-shutdown-migration-year-1-cost" in html:
                continue
            needle = '<section aria-labelledby="faq-heading">'
            if needle not in html:
                raise SystemExit("faq heading missing in " + path)
            html = html.replace(needle, link + needle, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(html)
    queue_path = os.path.join(BASE_DIR, "data", "publishing_queue.json")
    with open(queue_path, encoding="utf-8") as handle:
        queue = json.load(handle)
    if not any(item.get("slug") == SLUG for item in queue):
        with open(os.path.join(BASE_DIR, "data", "affiliate_links.json"), encoding="utf-8") as handle:
            affiliates = json.load(handle)
        whop = affiliates["whop"]
        if not whop.get("is_affiliate"):
            raise SystemExit("whop is not marked as an affiliate")
        queue.append({
            "priority": max(item.get("priority", 0) for item in queue) + 1,
            "slug": SLUG,
            "title": "Lemon Squeezy shutdown: Year-1 cost of moving",
            "category": "Payment Processors & MoR",
            "primary_affiliate": "whop",
            "status": "published",
            "published_at": "2026-12-14",
            "url": "https://saasbill.io" + SLUG,
            "strategic_rationale": "Year-1 card fees for a Lemon Squeezy seller who must move before processing stops, with Whop as the affiliate comparison.",
            "verification_note": (
                "Checked 14 Dec 2026. "
                "https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy and https://docs.lemonsqueezy.com/migration/faq: processing stops 31 Mar 2027 and the date is not extended. New sign-ups closed 16 Nov 2026. "
                "https://www.lemonsqueezy.com/pricing: 5% + 50 cents. "
                "https://docs.lemonsqueezy.com/help/getting-started/fees: +1.5% international, +1.5% PayPal, +0.5% subscriptions. "
                "https://docs.lemonsqueezy.com/migration/faq: Managed Payments standard price is 3.5% plus Stripe processing. Migrating merchants pay 1.5% through 1 Dec 2027, starting when the toolkit is installed. "
                "https://stripe.com/pricing: domestic cards 2.9% + $0.30. Managed Payments 3.5%, payments pricing separate. Billing 0.7%. Tax Basic 0.5%. "
                "https://stripe.com/pricing/local-payment-methods: +1.5% international cards, +1% if currency conversion is required. "
                "https://www.paddle.com/pricing: 5% + 50 cents. Product under $10 is bespoke and the rate is not published. "
                "https://polar.sh/docs/merchant-of-record/fees: Starter 5% + 50 cents, no monthly fee. Pro $20 and 3.8% + 40 cents. Growth $100 and 3.6% + 35 cents. Scale $400 and 3.4% + 30 cents. +1.5% for cards issued outside the US. Early Member is only for organizations created before 27 May 2026. Payout amount is not published. "
                "https://www.creem.io/pricing: 3.9% + $0.40, no monthly fee, no international card fee. A currency-conversion fee and a payout fee are not published on that page. "
                "https://docs.whop.com/fees: 2.7% + $0.30 domestic cards, the same domestic rate as the Gumroad vs Whop vs Lemon Squeezy page. +1.5% international, +1% currency conversion. "
                "https://docs.lemonsqueezy.com/migration/guide/faqs: four to eight weeks. A longer migration is unknown. Churn from typing a card again is unknown. "
                "Whop uses /go/whop from affiliate_links.json. No other /go/ link is on the page."
            ),
        })
        with open(queue_path, "w", encoding="utf-8") as handle:
            json.dump(queue, handle, indent=2)
            handle.write("\n")


def build():
    if YEAR_DAYS != 365 or LS_MAX_DAYS != 107 or PROMO_DAYS != 352:
        raise SystemExit("date spans drifted: %s %s %s" % (YEAR_DAYS, LS_MAX_DAYS, PROMO_DAYS))
    result = calc_move(5000, 100, 7)
    body, description, faqs, lead = build_body(result)
    full_title = TITLE + " – saasbill.io"
    if len(full_title) > 60:
        raise SystemExit("title is %s characters: %s" % (len(full_title), full_title))
    for banned in ("\u2014", "Best option", "Best choice", "Winner", "$0.00", "placeholder"):
        if banned.lower() in body.lower() and banned != "placeholder":
            raise SystemExit("banned copy: " + banned)
        if banned == "placeholder" and banned in body.lower():
            raise SystemExit("banned copy: placeholder")
    gos = set(re.findall(r'href="(/go/[^"]+)"', body))
    if gos != {WHOP_GO}:
        raise SystemExit("unexpected go links: " + ", ".join(sorted(gos)))
    if lead in body.replace('<p class="lead">%s</p>' % lead, "", 1):
        raise SystemExit("lead sentence is repeated")
    render_page(
        REL,
        TITLE,
        description,
        SLUG,
        body,
        faqs=faqs,
        published_date="2026-12-14",
        modified_datetime=MODIFIED,
    )
    patch_site()
    print("built", SLUG, "lowest", lowest_label(result), money(result["lowest"][0]["total"]))


if __name__ == "__main__":
    build()
