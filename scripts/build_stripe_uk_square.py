"""Stripe UK vs Square UK Year-1 card fees.

Rates read 8 Dec 2026:
- https://stripe.com/gb/pricing
  Online: 1.5% + 20p standard UK cards, 2.8% + 20p premium UK cards,
  2.5% + 20p European Economic Area cards, 3.15% + 20p international cards,
  +2% if currency conversion is required.
  Terminal: 1.4% + 10p for UK and EEA cards, 2.9% + 10p for all other cards,
  +10p per Tap to Pay authorisation.
  Bacs Direct Debit: 1%, minimum 20p, £4.00 cap.
  Dispute received fee £20.00.
- https://support.stripe.com/questions/what-s-the-difference-between-standard-and-premium-cards
  Stripe's own card-type article. Premium domestic cards are commercial,
  corporate, or business cards from Visa, Mastercard, and Cartes Bancaires.
- https://squareup.com/gb/en/pricing
  In person: 1.75% UK cards, 1.75% + 1.5% non-UK cards.
  Online Store, Online Checkout, eCommerce API: 1.4% + 25p UK cards, 2.5% + 25p non-UK cards.
  Manually entered / card on file: 2.5%, and 2.5% + 1.5% non-UK.
  Invoices: 2.5%, and 2.5% + 1.5% non-UK.
  No separate premium rate on that page.
- Reported, not Stripe's wording: a 31 Jul 2026 report says that from 21 October 2026
  the UK premium-card fee moves from 1.9% to 2.8% + 20p. Blink Payment reports
  1.9% + 20p moving to 2.8% + 20p.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from layout import BASE_DIR, PUBLIC_DIR, render_page, render_workbench  # noqa: E402

TITLE = "Stripe UK vs Square Year-1 fees"
H1 = "What do Stripe UK card fees cost versus Square in Year 1?"
REL = "pricing/stripe-uk-vs-square-card-fees-year-1-calculator/index.html"
SLUG = "/pricing/stripe-uk-vs-square-card-fees-year-1-calculator/"
MODIFIED = "2026-12-08T00:00:00+00:00"
LINK = (
    '<p class="summary-interpretation"><a href="%s" data-track="internal-audit">Stripe UK vs Square Year-1 card fees</a></p>'
    % SLUG
)

UKSQ_JS = r"""
function uksqMoney(pence) {
  var n = Math.round(Number(pence));
  var sign = n < 0 ? "-" : "";
  var abs = Math.abs(n);
  var pounds = Math.floor(abs / 100);
  var rem = abs % 100;
  var body = String(pounds);
  var i = body.length - 3;
  while (i > 0) {
    body = body.slice(0, i) + "," + body.slice(i);
    i -= 3;
  }
  var frac = rem < 10 ? "0" + rem : String(rem);
  return sign + "£" + body + "." + frac;
}

function uksqPercent(feePence, volPence) {
  if (!volPence) return "unknown";
  var tenths = Math.round(feePence / volPence * 1000);
  var whole = Math.floor(Math.abs(tenths) / 10);
  var frac = Math.abs(tenths) % 10;
  var sign = tenths < 0 ? "-" : "";
  if (frac === 0) return sign + String(whole) + "%";
  return sign + String(whole) + "." + String(frac) + "%";
}

function uksqClampPct(value) {
  var n = Math.round(Number(value) || 0);
  if (n < 0) return 0;
  if (n > 100) return 100;
  return n;
}

function uksqAllocate(total, weights) {
  var sum = 0;
  var i;
  var out = [];
  for (i = 0; i < weights.length; i++) {
    sum += weights[i];
    out.push(0);
  }
  if (total <= 0 || sum <= 0) return out;
  var raw = [];
  var used = 0;
  for (i = 0; i < weights.length; i++) {
    var exact = total * weights[i] / sum;
    raw.push(exact);
    out[i] = Math.floor(exact);
    used += out[i];
  }
  var left = total - used;
  var order = [];
  for (i = 0; i < weights.length; i++) order.push(i);
  order.sort(function (a, b) {
    var fa = raw[a] - out[a];
    var fb = raw[b] - out[b];
    if (fb !== fa) return fb - fa;
    return a - b;
  });
  for (i = 0; i < left; i++) out[order[i]] += 1;
  return out;
}

function uksqFee(volPence, txnCount, bps, fixedPence) {
  return Math.round(volPence * bps / 10000) + txnCount * fixedPence;
}

function uksqChannel(monthlyPounds, avgPence, weights) {
  var monthPence = Math.max(0, Math.round(Number(monthlyPounds) * 100));
  var yearPence = monthPence * 12;
  var txns = yearPence === 0 ? 0 : Math.round(yearPence / avgPence);
  if (yearPence > 0 && txns < 1) txns = 1;
  var volParts = uksqAllocate(yearPence, weights);
  var txnParts = uksqAllocate(txns, weights);
  return {
    yearPence: yearPence,
    txns: txns,
    vol: { standard: volParts[0], premium: volParts[1], nonUk: volParts[2] },
    txn: { standard: txnParts[0], premium: txnParts[1], nonUk: txnParts[2] }
  };
}

function calcUkSquare(input) {
  var premium = uksqClampPct(input.premium);
  var nonUk = uksqClampPct(input.nonUk);
  var standard = Math.max(0, 100 - premium - nonUk);
  var scaled = premium + nonUk > 100;
  var weights = scaled ? [0, premium, nonUk] : [standard, premium, nonUk];
  var avgPence = Math.max(1, Math.round(Number(input.avg) * 100));
  var online = uksqChannel(input.online, avgPence, weights);
  var inPerson = uksqChannel(input.inPerson, avgPence, weights);

  function stripeOnline(ch) {
    return uksqFee(ch.vol.standard, ch.txn.standard, 150, 20)
      + uksqFee(ch.vol.premium, ch.txn.premium, 280, 20)
      + uksqFee(ch.vol.nonUk, ch.txn.nonUk, 250, 20);
  }
  function stripePerson(ch) {
    return uksqFee(ch.vol.standard, ch.txn.standard, 140, 10)
      + uksqFee(ch.vol.premium, ch.txn.premium, 140, 10)
      + uksqFee(ch.vol.nonUk, ch.txn.nonUk, 140, 10);
  }
  function squareOnline(ch) {
    return uksqFee(ch.vol.standard + ch.vol.premium, ch.txn.standard + ch.txn.premium, 140, 25)
      + uksqFee(ch.vol.nonUk, ch.txn.nonUk, 250, 25);
  }
  function squarePerson(ch) {
    return uksqFee(ch.vol.standard + ch.vol.premium, ch.txn.standard + ch.txn.premium, 175, 0)
      + uksqFee(ch.vol.nonUk, ch.txn.nonUk, 325, 0);
  }

  var stripePence = stripeOnline(online) + stripePerson(inPerson);
  var squarePence = squareOnline(online) + squarePerson(inPerson);
  var yearVolume = online.yearPence + inPerson.yearPence;
  return {
    premium: premium,
    nonUk: nonUk,
    standard: scaled ? 0 : standard,
    scaled: scaled,
    avgPence: avgPence,
    online: online,
    inPerson: inPerson,
    stripeOnline: stripeOnline(online),
    stripePerson: stripePerson(inPerson),
    squareOnline: squareOnline(online),
    squarePerson: squarePerson(inPerson),
    stripePence: stripePence,
    squarePence: squarePence,
    yearVolume: yearVolume,
    stripeRate: uksqPercent(stripePence, yearVolume),
    squareRate: uksqPercent(squarePence, yearVolume)
  };
}

function uksqLowest(result) {
  if (result.stripePence < result.squarePence) {
    return "Lowest Year-1 fees: Stripe at " + uksqMoney(result.stripePence) + ".";
  }
  if (result.squarePence < result.stripePence) {
    return "Lowest Year-1 fees: Square at " + uksqMoney(result.squarePence) + ".";
  }
  return "Lowest Year-1 fees: Stripe and Square at " + uksqMoney(result.stripePence) + ".";
}

function uksqDiff(result) {
  var diff = result.stripePence - result.squarePence;
  if (diff === 0) return "Difference: the Year-1 fees match.";
  if (diff > 0) return "Difference: Square is " + uksqMoney(diff) + " lower.";
  return "Difference: Stripe is " + uksqMoney(-diff) + " lower.";
}

function uksqTable(result) {
  var rows = [
    ["Stripe", uksqMoney(result.stripePence), result.stripeRate],
    ["Square", uksqMoney(result.squarePence), result.squareRate]
  ];
  var html = "";
  var i;
  for (i = 0; i < rows.length; i++) {
    html += "<tr><td data-label=\"Provider\">" + rows[i][0] + "</td>";
    html += "<td data-label=\"Year-1 fees\">" + rows[i][1] + "</td>";
    html += "<td data-label=\"Effective rate\">" + rows[i][2] + "</td></tr>";
  }
  return html;
}

function uksqMath(result) {
  function bucket(name, vol, txns, rate) {
    return name + " " + uksqMoney(vol) + " across " + String(txns) + " payments at " + rate;
  }
  var o = result.online;
  var p = result.inPerson;
  var bits = [];
  bits.push("Year volume " + uksqMoney(result.yearVolume) + ".");
  if (result.scaled) {
    bits.push("The premium and EEA shares add up to more than 100%, so they are scaled to 100% and the standard UK share is 0%.");
  } else {
    bits.push("Standard UK " + String(result.standard) + "%, premium UK " + String(result.premium) + "%, EEA / non-UK " + String(result.nonUk) + "%.");
  }
  bits.push("Online " + uksqMoney(o.yearPence) + " (" + String(o.txns) + " payments). " + bucket("Stripe standard", o.vol.standard, o.txn.standard, "1.5% + 20p") + ". " + bucket("Stripe premium", o.vol.premium, o.txn.premium, "2.8% + 20p") + ". " + bucket("Stripe EEA", o.vol.nonUk, o.txn.nonUk, "2.5% + 20p") + ". Online Stripe " + uksqMoney(result.stripeOnline) + ".");
  bits.push("Square prices standard and premium UK cards together at 1.4% + 25p, and the EEA / non-UK share at 2.5% + 25p. Online Square " + uksqMoney(result.squareOnline) + ".");
  bits.push("In person " + uksqMoney(p.yearPence) + " (" + String(p.txns) + " payments). Stripe Terminal is 1.4% + 10p on UK and EEA cards, so the premium share does not change that rate. In-person Stripe " + uksqMoney(result.stripePerson) + ".");
  bits.push("Square in person is 1.75% on UK cards and 1.75% + 1.5% on the EEA / non-UK share. In-person Square " + uksqMoney(result.squarePerson) + ".");
  bits.push("Year-1 Stripe " + uksqMoney(result.stripePence) + " (" + result.stripeRate + "). Year-1 Square " + uksqMoney(result.squarePence) + " (" + result.squareRate + ").");
  return bits.join(" ");
}

function uksqShell(result) {
  var lower = result.stripePence <= result.squarePence ? result.stripePence : result.squarePence;
  return {
    big: uksqMoney(lower),
    lowest: uksqLowest(result),
    diff: uksqDiff(result),
    sub: uksqDiff(result) + " Effective rate " + result.stripeRate + " on Stripe and " + result.squareRate + " on Square.",
    sticker: uksqMoney(result.stripePence),
    gap: uksqMoney(result.squarePence),
    math: uksqMath(result),
    table: uksqTable(result),
    mix: String(result.premium) + "% premium, " + String(result.nonUk) + "% EEA"
  };
}

function uksqBuildPayload() {
  function pack(input) {
    var result = calcUkSquare(input);
    return {
      stripePence: result.stripePence,
      squarePence: result.squarePence,
      stripe: uksqMoney(result.stripePence),
      square: uksqMoney(result.squarePence),
      stripeRate: result.stripeRate,
      squareRate: result.squareRate,
      diff: uksqDiff(result),
      lowest: uksqLowest(result),
      shell: uksqShell(result)
    };
  }
  return {
    defaults: pack({ online: 10000, inPerson: 5000, avg: 25, premium: 20, nonUk: 5 }),
    onlineStandard: pack({ online: 1000, inPerson: 0, avg: 10, premium: 0, nonUk: 0 }),
    personStandard: pack({ online: 0, inPerson: 1000, avg: 10, premium: 0, nonUk: 0 }),
    onlinePremium: pack({ online: 1000, inPerson: 0, avg: 100, premium: 100, nonUk: 0 }),
    onlineEea: pack({ online: 1000, inPerson: 0, avg: 100, premium: 0, nonUk: 100 }),
    personEea: pack({ online: 0, inPerson: 1000, avg: 100, premium: 0, nonUk: 100 }),
    scaled: pack({ online: 1200, inPerson: 0, avg: 10, premium: 80, nonUk: 40 }),
    empty: pack({ online: 0, inPerson: 0, avg: 25, premium: 20, nonUk: 5 })
  };
}
/* uksq-lib-end */
"""

RENDER_JS = r"""
function renderUkSquarePage() {
  var input = {
    online: Number(document.getElementById("uksq-online").value),
    inPerson: Number(document.getElementById("uksq-person").value),
    avg: Number(document.getElementById("uksq-avg").value),
    premium: Number(document.getElementById("uksq-premium").value),
    nonUk: Number(document.getElementById("uksq-nonuk").value)
  };
  document.getElementById("uksq-online-val").textContent = uksqMoney(Math.round(input.online * 100));
  document.getElementById("uksq-person-val").textContent = uksqMoney(Math.round(input.inPerson * 100));
  document.getElementById("uksq-avg-val").textContent = uksqMoney(Math.round(input.avg * 100));
  document.getElementById("uksq-premium-val").textContent = String(input.premium) + "%";
  document.getElementById("uksq-nonuk-val").textContent = String(input.nonUk) + "%";
  var note = document.getElementById("uksq-share-note");
  if (note) {
    var over = input.premium + input.nonUk > 100;
    note.hidden = !over;
    note.style.display = over ? "block" : "none";
  }
  var result = calcUkSquare(input);
  var shell = uksqShell(result);
  document.getElementById("uksq-tbody").innerHTML = shell.table;
  document.getElementById("uksq-diff").textContent = shell.diff;
  document.getElementById("uksq-lowest").textContent = shell.lowest;
  document.getElementById("shell-product").textContent = "Lower Year-1 fees";
  document.getElementById("shell-big").textContent = shell.big;
  document.getElementById("shell-sub").textContent = shell.sub;
  document.getElementById("shell-best").textContent = shell.lowest;
  document.getElementById("shell-sticker").textContent = shell.sticker;
  document.getElementById("shell-sticker-note").textContent = shell.mix;
  document.getElementById("shell-gap").textContent = shell.gap;
  document.getElementById("shell-amt-base").textContent = shell.sticker;
  document.getElementById("shell-title-base").textContent = "Stripe";
  document.getElementById("shell-sub-base").textContent = "Year-1 fees";
  document.getElementById("shell-amt-hidden").textContent = shell.gap;
  document.getElementById("shell-title-hidden").textContent = "Square";
  document.getElementById("shell-sub-hidden").textContent = "Year-1 fees";
  document.getElementById("shell-math").textContent = shell.math;
  var total = Math.max(result.stripePence, result.squarePence, 1);
  var base = document.getElementById("shell-row-base");
  var hidden = document.getElementById("shell-row-hidden");
  if (base) base.style.flex = Math.max(8, result.stripePence / total * 100) + " 1 0px";
  if (hidden) hidden.style.flex = Math.max(8, result.squarePence / total * 100) + " 1 0px";
  if (typeof window.trackSaaSBillEvent === "function") {
    window.trackSaaSBillEvent("result_rendered", { page: "/pricing/stripe-uk-vs-square-card-fees-year-1-calculator/" });
  }
}
["uksq-online", "uksq-person", "uksq-avg", "uksq-premium", "uksq-nonuk"].forEach(function (id) {
  var el = document.getElementById(id);
  el.addEventListener("input", renderUkSquarePage);
  el.addEventListener("change", renderUkSquarePage);
});
renderUkSquarePage();
"""


def load_payload():
    import subprocess
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as handle:
        handle.write(UKSQ_JS)
        handle.write("\nprocess.stdout.write(JSON.stringify(uksqBuildPayload()));\n")
        path = handle.name
    try:
        out = subprocess.check_output(["node", path], text=True)
    finally:
        os.unlink(path)
    return json.loads(out)


def expect(payload, key, stripe, square, stripe_rate, square_rate):
    row = payload[key]
    got = (row["stripePence"], row["squarePence"], row["stripeRate"], row["squareRate"])
    wanted = (stripe, square, stripe_rate, square_rate)
    if got != wanted:
        raise SystemExit("%s mismatch: got %s wanted %s" % (key, got, wanted))


def assert_payload(payload):
    expect(payload, "defaults", 421200, 404100, "2.3%", "2.2%")
    expect(payload, "onlineStandard", 42000, 46800, "3.5%", "3.9%")
    expect(payload, "personStandard", 28800, 21000, "2.4%", "1.8%")
    expect(payload, "onlinePremium", 36000, 19800, "3%", "1.7%")
    expect(payload, "onlineEea", 32400, 33000, "2.7%", "2.8%")
    expect(payload, "personEea", 18000, 39000, "1.5%", "3.3%")
    expect(payload, "scaled", 67680, 61440, "4.7%", "4.3%")
    expect(payload, "empty", 0, 0, "unknown", "unknown")
    defaults = payload["defaults"]
    if defaults["stripe"] != "£4,212.00" or defaults["square"] != "£4,041.00":
        raise SystemExit("default money mismatch: %s %s" % (defaults["stripe"], defaults["square"]))
    if "Square is £171.00 lower." not in defaults["diff"]:
        raise SystemExit("default difference mismatch: " + defaults["diff"])
    if defaults["lowest"] != "Lowest Year-1 fees: Square at £4,041.00.":
        raise SystemExit("default lowest mismatch: " + defaults["lowest"])


CONTROLS = """
        <div class="wb-control-item">
          <label class="wb-control-label" for="uksq-online">Monthly online volume <span class="val-pill" id="uksq-online-val">£10,000.00</span></label>
          <div class="wb-slider-row">
            <input type="range" id="uksq-online" min="0" max="100000" step="100" value="10000" aria-label="Monthly online volume in pounds" data-track="calculator-control" data-control="online-volume" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="uksq-person">Monthly in-person volume <span class="val-pill" id="uksq-person-val">£5,000.00</span></label>
          <div class="wb-slider-row">
            <input type="range" id="uksq-person" min="0" max="100000" step="100" value="5000" aria-label="Monthly in-person volume in pounds" data-track="calculator-control" data-control="in-person-volume" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="uksq-avg">Average transaction size <span class="val-pill" id="uksq-avg-val">£25.00</span></label>
          <div class="wb-slider-row">
            <input type="range" id="uksq-avg" min="1" max="500" step="1" value="25" aria-label="Average transaction size in pounds" data-track="calculator-control" data-control="average-transaction" />
          </div>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="uksq-premium">Share of premium UK cards <span class="val-pill" id="uksq-premium-val">20%</span></label>
          <div class="wb-slider-row">
            <input type="range" id="uksq-premium" min="0" max="100" step="1" value="20" aria-label="Share of premium UK cards" data-track="calculator-control" data-control="premium-share" />
          </div>
          <p class="wb-budget-subnote">Premium changes Stripe's online rate only. Stripe Terminal lists one UK and EEA rate. Square does not publish a separate premium rate, so those cards use the UK card rate.</p>
        </div>
        <div class="wb-control-item">
          <label class="wb-control-label" for="uksq-nonuk">Share of EEA / non-UK cards <span class="val-pill" id="uksq-nonuk-val">5%</span></label>
          <div class="wb-slider-row">
            <input type="range" id="uksq-nonuk" min="0" max="100" step="1" value="5" aria-label="Share of EEA and non-UK cards" data-track="calculator-control" data-control="eea-share" />
          </div>
          <p class="wb-budget-subnote">This share is priced as European Economic Area cards. Stripe's online rate for that is 2.5% + 20p. Cards issued outside the UK and the EEA are 3.15% + 20p online and 2.9% + 10p on Terminal, and they are not in this total.</p>
          <p class="wb-budget-subnote" id="uksq-share-note" hidden style="display:none">Those two shares add up to more than 100%. They are scaled so they sum to 100%, and the standard UK share is 0%.</p>
        </div>
"""


def build_body(payload):
    defaults = payload["defaults"]
    shell = defaults["shell"]
    lead = (
        "On £10,000 a month online and £5,000 in person, with a £25 average sale, 20% premium UK cards and 5% EEA cards, Square's Year-1 card fees are "
        + defaults["square"]
        + " ("
        + defaults["squareRate"]
        + "). Stripe's are "
        + defaults["stripe"]
        + " ("
        + defaults["stripeRate"]
        + ")."
    )
    description = (
        "On £10,000 a month online and £5,000 in person, Square's Year-1 card fees are "
        + defaults["square"]
        + " and Stripe's are "
        + defaults["stripe"]
        + "."
    )
    hero = """
<section class="hero editorial-hero editorial-hero-wrap">
  <h1>%s</h1>
  <p class="lead">%s</p>
  <p class="src-cluster"><a class="src-link" href="https://stripe.com/gb/pricing" target="_blank" rel="noopener">Stripe UK pricing</a> <span class="src-date">Checked 8 Dec 2026.</span> <a class="src-link" href="https://support.stripe.com/questions/what-s-the-difference-between-standard-and-premium-cards" target="_blank" rel="noopener">Stripe card types</a> <span class="src-date">Checked 8 Dec 2026.</span> <a class="src-link" href="https://squareup.com/gb/en/pricing" target="_blank" rel="noopener">Square UK pricing</a> <span class="src-date">Checked 8 Dec 2026.</span></p>
  <p class="summary-caveat">The rest of the cards are standard UK cards. The EEA / non-UK share is priced as EEA cards. Currency conversion, disputes, Bacs, Tap to Pay, keyed cards, and invoices are not in the Year-1 total.</p>
</section>
""" % (H1, lead)
    workbench = render_workbench(
        CONTROLS,
        controls_title="Your card mix",
        chart_title="Year-1 card fees",
        cta_href="#rates",
        cta_label="See the rate table",
        cta_vendor="saasbill",
    )
    replacements = [
        ('id="shell-product">Year-1 total<', 'id="shell-product">Lower Year-1 fees<'),
        ('id="shell-big">$0<', 'id="shell-big">%s<' % shell["big"]),
        ('id="shell-sub">Matches advertised price ($0 hidden fees).</p>', 'id="shell-sub">%s</p>' % shell["sub"]),
        ('id="shell-best"></div>', 'id="shell-best">%s</div>' % shell["lowest"]),
        ('id="shell-sticker">$0<', 'id="shell-sticker">%s<' % shell["sticker"]),
        ('id="shell-sticker-note">Advertised price<', 'id="shell-sticker-note">%s<' % shell["mix"]),
        ('id="shell-gap">$0<', 'id="shell-gap">%s<' % shell["gap"]),
        ('<div class="summary-label">Sticker Price</div>', '<div class="summary-label">Stripe Year-1 fees</div>'),
        ('<div class="summary-label">Cost above list price</div>', '<div class="summary-label">Square Year-1 fees</div>'),
        ('<div class="summary-scenario">Above the advertised price</div>', '<div class="summary-scenario">Square</div>'),
        ('id="shell-amt-base">$0<', 'id="shell-amt-base">%s<' % shell["sticker"]),
        ('id="shell-title-base">Sticker Price<', 'id="shell-title-base">Stripe<'),
        ('id="shell-sub-base">Advertised price<', 'id="shell-sub-base">Year-1 fees<'),
        ('id="shell-amt-seats">$0<', 'id="shell-amt-seats">£0.00<'),
        ('id="shell-amt-hidden">$0<', 'id="shell-amt-hidden">%s<' % shell["gap"]),
        ('id="shell-title-hidden">Cost above list price<', 'id="shell-title-hidden">Square<'),
        ('id="shell-sub-hidden">Fees above the advertised price<', 'id="shell-sub-hidden">Year-1 fees<'),
        ('<div class="math-drawer-body" id="shell-math"></div>', '<div class="math-drawer-body" id="shell-math">%s</div>' % shell["math"]),
        ('id="shell-row-seats" style="flex: 8 1 0px;"', 'id="shell-row-seats" style="display:none;"'),
    ]
    for old, new in replacements:
        if old not in workbench:
            raise SystemExit("missing workbench text: " + old)
        workbench = workbench.replace(old, new, 1)
    middle = """
<p class="summary-interpretation" id="uksq-lowest">%s</p>
<p class="summary-interpretation" id="uksq-diff">%s</p>
<div class="table-wrap editorial-gap-table mobile-cards" id="comparison">
  <table>
    <caption>Year-1 card fees and the effective rate on the volume you set. The effective rate is fees divided by card volume.</caption>
    <thead>
      <tr>
        <th>Provider</th>
        <th>Year-1 fees</th>
        <th>Effective rate</th>
      </tr>
    </thead>
    <tbody id="uksq-tbody">%s</tbody>
  </table>
</div>
<section id="rates">
  <h2>Rates used in this total</h2>
  <div class="table-wrap editorial-gap-table mobile-cards">
    <table>
      <caption>Published card rates. Rows marked out of the total are not added to the Year-1 figure.</caption>
      <thead>
        <tr>
          <th>Fee</th>
          <th>Stripe UK</th>
          <th>Square UK</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td data-label="Fee">Online, standard UK cards</td>
          <td data-label="Stripe UK">1.5%% + 20p</td>
          <td data-label="Square UK">1.4%% + 25p</td>
        </tr>
        <tr>
          <td data-label="Fee">Online, premium UK cards</td>
          <td data-label="Stripe UK">2.8%% + 20p</td>
          <td data-label="Square UK">1.4%% + 25p. Square does not publish a separate premium rate.</td>
        </tr>
        <tr>
          <td data-label="Fee">Online, EEA cards</td>
          <td data-label="Stripe UK">2.5%% + 20p</td>
          <td data-label="Square UK">2.5%% + 25p for non-UK cards</td>
        </tr>
        <tr>
          <td data-label="Fee">Online, cards outside the UK and the EEA</td>
          <td data-label="Stripe UK">3.15%% + 20p. Out of the total.</td>
          <td data-label="Square UK">2.5%% + 25p for non-UK cards. Out of the total, because the EEA share uses the EEA line above.</td>
        </tr>
        <tr>
          <td data-label="Fee">Currency conversion</td>
          <td data-label="Stripe UK">+2%% on the international section. Out of the total. This model assumes the charge is in GBP.</td>
          <td data-label="Square UK">Not a separate line on the card rates used here.</td>
        </tr>
        <tr>
          <td data-label="Fee">In person, UK and EEA cards</td>
          <td data-label="Stripe UK">Terminal: 1.4%% + 10p. No separate premium rate in that section.</td>
          <td data-label="Square UK">1.75%% for UK cards. The EEA share uses the non-UK line below.</td>
        </tr>
        <tr>
          <td data-label="Fee">In person, cards outside the UK and the EEA</td>
          <td data-label="Stripe UK">Terminal: 2.9%% + 10p. Out of the total.</td>
          <td data-label="Square UK">1.75%% + 1.5%% for non-UK cards. Used for the EEA / non-UK share.</td>
        </tr>
        <tr>
          <td data-label="Fee">Tap to Pay authorisation</td>
          <td data-label="Stripe UK">+10p per authorisation. Out of the total.</td>
          <td data-label="Square UK">Not a separate line on the pricing page.</td>
        </tr>
        <tr>
          <td data-label="Fee">Manually entered or card on file</td>
          <td data-label="Stripe UK">Not used. The online rows are the standard card rates.</td>
          <td data-label="Square UK">2.5%%, or 2.5%% + 1.5%% for non-UK cards. Out of the total.</td>
        </tr>
        <tr>
          <td data-label="Fee">Invoices</td>
          <td data-label="Stripe UK">Not used.</td>
          <td data-label="Square UK">2.5%%, or 2.5%% + 1.5%% for non-UK cards. Out of the total.</td>
        </tr>
        <tr>
          <td data-label="Fee">Bacs Direct Debit</td>
          <td data-label="Stripe UK">1%%, minimum 20p, £4.00 cap. Out of the total.</td>
          <td data-label="Square UK">Invoices can be paid by BACS. A separate BACS rate is not on the pricing page.</td>
        </tr>
        <tr>
          <td data-label="Fee">Dispute received</td>
          <td data-label="Stripe UK">£20.00 per dispute received. Out of the total.</td>
          <td data-label="Square UK">A per-dispute fee is not on the pricing page.</td>
        </tr>
      </tbody>
    </table>
  </div>
  <p class="summary-caveat">Square online means Online Store, Online Checkout, and the eCommerce API. Square in person is the contactless, chip, and PIN rate. Stripe in person is the Terminal rate on the UK pricing page.</p>
</section>
<section class="editorial-below-section">
  <details class="full-table-disclosure below-disclosure">
    <summary class="full-table-summary">
      <span class="below-disclosure-title">What premium means, and the reported October change</span>
      <span class="full-table-toggle-pill" aria-hidden="true">&darr;</span>
    </summary>
    <div class="full-table-body">
      <p>Stripe's card-type article says standard domestic cards include consumer cards from Visa, Mastercard, and Cartes Bancaires, plus all cards from American Express, Discover, Diners Club, Maestro, and UnionPay. The same article says premium domestic cards are commercial, corporate, or business cards from Visa, Mastercard, and Cartes Bancaires. Stripe says it reads that from the card networks when the payment is captured.</p>
      <p>A 31 Jul 2026 report says that from 21 October 2026 Stripe's UK premium-card fee moves from 1.9%% to 2.8%% + 20p. Blink Payment reports the premium rate moving from 1.9%% + 20p to 2.8%% + 20p. Those are reports, not Stripe's own wording. Stripe's UK pricing page, checked 8 Dec 2026, lists 2.8%% + 20p for premium UK cards and does not describe that change.</p>
      <p class="src-cluster"><a class="src-link" href="https://support.stripe.com/questions/what-s-the-difference-between-standard-and-premium-cards" target="_blank" rel="noopener">Stripe card types</a> <span class="src-date">Checked 8 Dec 2026.</span> <a class="src-link" href="https://beyondthebasket.beehiiv.com/p/beyond-the-basket-31-07-26" target="_blank" rel="noopener">Beyond the Basket, 31 Jul 2026</a> <span class="src-date">Checked 8 Dec 2026.</span> <a class="src-link" href="https://www.blinkpayment.co.uk/stripe-pricing-increase/" target="_blank" rel="noopener">Blink Payment</a> <span class="src-date">Checked 8 Dec 2026.</span></p>
    </div>
  </details>
  <details class="full-table-disclosure below-disclosure">
    <summary class="full-table-summary">
      <span class="below-disclosure-title">How the Year-1 figure is built</span>
      <span class="full-table-toggle-pill" aria-hidden="true">&darr;</span>
    </summary>
    <div class="full-table-body">
      <ul class="key-list">
        <li>Monthly volume times 12 is the year volume. Payments are that volume divided by the average sale, rounded to the nearest payment.</li>
        <li>The standard UK share is whatever is left after the premium share and the EEA / non-UK share. If those two add up to more than 100%%, they are scaled to 100%%.</li>
        <li>Each share is applied to the volume and to the payment count. The percent fee uses the volume. The fixed pence uses the payment count.</li>
        <li>On a standard UK online sale the two rates meet at £50. Below that, Square's 1.4%% + 25p is lower. Above that, Stripe's 1.5%% + 20p is lower. That crossover is arithmetic from the published rates.</li>
        <li>On a UK or EEA in-person sale, Stripe Terminal's 1.4%% + 10p and Square's 1.75%% meet at about £28.57. Below that, Square is lower. Above that, Stripe Terminal is lower.</li>
        <li>A higher premium share raises Stripe's online fee and leaves Square's fee unchanged, because Square has no separate premium rate on its pricing page.</li>
      </ul>
    </div>
  </details>
</section>
<p class="summary-interpretation"><a href="../stripe-micro-subscription-fixed-fee-calculator/" data-track="internal-audit">Stripe fees on a $1 subscription</a> &middot; <a href="../stripe-billing-0-7-percent-recurring-tax-calculator/" data-track="internal-audit">Stripe Billing 0.7%% calculator</a> &middot; <a href="../hubspot-payments-vs-stripe-platform-fee-year-1-cost/" data-track="internal-audit">HubSpot payments vs Stripe</a></p>
""" % (shell["lowest"], shell["diff"], shell["table"])
    middle = middle.replace("%%", "%")
    script = "<script>\n" + UKSQ_JS + "\n" + RENDER_JS + "\n</script>\n"
    faqs = [
        (
            "What do Stripe UK card fees cost versus Square in Year 1?",
            "At £10,000 a month online and £5,000 in person, a £25 average sale, 20% premium UK cards, and 5% EEA cards, Square is "
            + defaults["square"]
            + " and Stripe is "
            + defaults["stripe"]
            + ". "
            + defaults["diff"]
            + " Checked 8 Dec 2026.",
        ),
        (
            "Does Square charge a higher rate for premium UK cards?",
            "Square's UK pricing page does not publish a separate premium rate. This calculator prices premium UK cards on Square at the UK card rate: 1.4% + 25p online and 1.75% in person. Stripe's online premium rate is 2.8% + 20p. Checked 8 Dec 2026.",
        ),
        (
            "What does Stripe mean by a premium card?",
            "Stripe's card-type article says premium domestic cards are commercial, corporate, or business cards from Visa, Mastercard, and Cartes Bancaires. Standard domestic cards include consumer cards from Visa, Mastercard, and Cartes Bancaires, plus all cards from American Express, Discover, Diners Club, Maestro, and UnionPay. Checked 8 Dec 2026.",
        ),
        (
            "Did Stripe raise the UK premium card rate in October 2026?",
            "A 31 Jul 2026 report says that from 21 October 2026 the UK premium-card fee moves from 1.9% to 2.8% + 20p. Blink Payment reports a move from 1.9% + 20p to 2.8% + 20p. Those are reports, not Stripe's own wording. Stripe's UK pricing page lists 2.8% + 20p for premium UK cards and does not describe that change. Checked 8 Dec 2026.",
        ),
        (
            "Are Stripe's in-person rates the same as the online rates?",
            "No. On the UK pricing page, Terminal is 1.4% + 10p for UK and EEA cards and 2.9% + 10p for other cards, plus 10p per Tap to Pay authorisation. Online standard UK cards are 1.5% + 20p and online premium UK cards are 2.8% + 20p. The Tap to Pay 10p is not in this Year-1 total. Checked 8 Dec 2026.",
        ),
    ]
    return hero + workbench + middle + script, description, faqs


def insert_link(rel):
    needle = '<section aria-labelledby="faq-heading">'
    for base in (BASE_DIR, PUBLIC_DIR):
        path = os.path.join(base, rel)
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        if "stripe-uk-vs-square-card-fees-year-1-calculator" in html:
            continue
        if needle not in html:
            raise SystemExit("faq heading missing in " + path)
        html = html.replace(needle, LINK + "\n" + needle, 1)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(html)


def patch_site(payload):
    defaults = payload["defaults"]
    card = """
    <div class="card" data-cat="payments">
      <span class="badge badge-high">Payments</span>
      <h3><a href="./pricing/stripe-uk-vs-square-card-fees-year-1-calculator/">Stripe UK vs Square Year-1 card fees</a></h3>
      <p>Year-1 Stripe UK and Square UK card fees for online and in-person volume, including premium UK cards and EEA cards.</p>
    </div>
"""
    directory = '        <li><a href="./pricing/stripe-uk-vs-square-card-fees-year-1-calculator/">Stripe UK vs Square Year-1 card fees</a></li>\n'
    sitemap_line = "  <url><loc>https://saasbill.io/pricing/stripe-uk-vs-square-card-fees-year-1-calculator/</loc><lastmod>2026-12-08T00:00:00+00:00</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>\n"
    llms_line = (
        "- [Stripe UK vs Square Year-1 fees](https://saasbill.io/pricing/stripe-uk-vs-square-card-fees-year-1-calculator/): "
        "On £10,000 a month online and £5,000 in person, Square is %s and Stripe is %s. Checked 8 Dec 2026.\n"
        % (defaults["square"], defaults["stripe"])
    )
    micro_card = '      <h3><a href="./pricing/stripe-micro-subscription-fixed-fee-calculator/">Stripe fees on a $1 subscription</a></h3>\n      <p>What share of a $1 to $10 monthly plan goes to the fixed card fee, on Stripe, Paddle, Lemon Squeezy, and Whop.</p>\n    </div>\n'
    micro_li = '        <li><a href="./pricing/stripe-micro-subscription-fixed-fee-calculator/">Stripe fees on a $1 subscription</a></li>\n'
    micro_url = "  <url><loc>https://saasbill.io/pricing/stripe-micro-subscription-fixed-fee-calculator/</loc><lastmod>2026-12-01T00:00:00+00:00</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>\n"
    llms_anchor = "- [Stripe fees on a $1 subscription](https://saasbill.io/pricing/stripe-micro-subscription-fixed-fee-calculator/): On a $1 domestic card charge, Stripe's 2.9% + $0.30 is $0.33 (33%). Billed yearly at $12 it is $0.65 (5.4%). Checked 1 Dec 2026.\n"
    for name in ("index.html", os.path.join("public", "index.html")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        changed = False
        if '<h3><a href="./pricing/stripe-uk-vs-square-card-fees-year-1-calculator/">' not in html:
            if micro_card not in html:
                raise SystemExit("homepage anchors missing in " + name)
            html = html.replace(micro_card, micro_card + card, 1)
            changed = True
        if directory not in html:
            if micro_li not in html:
                raise SystemExit("homepage anchors missing in " + name)
            html = html.replace(micro_li, micro_li + directory, 1)
            changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(html)
    for name in ("sitemap.xml", os.path.join("public", "sitemap.xml")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            xml = handle.read()
        if SLUG not in xml:
            if micro_url not in xml:
                raise SystemExit("sitemap anchor missing in " + name)
            xml = xml.replace(micro_url, micro_url + sitemap_line, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(xml)
    for name in ("llms.txt", "llms-full.txt", os.path.join("public", "llms.txt"), os.path.join("public", "llms-full.txt")):
        path = os.path.join(BASE_DIR, name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if "stripe-uk-vs-square-card-fees-year-1-calculator" not in text:
            if llms_anchor not in text:
                raise SystemExit("llms anchor missing in " + name)
            text = text.replace(llms_anchor, llms_anchor + llms_line, 1)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
    for rel in (
        "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html",
        "pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html",
        "faq/stripe-vs-paddle-true-cost/index.html",
    ):
        insert_link(rel)
    queue_path = os.path.join(BASE_DIR, "data", "publishing_queue.json")
    with open(queue_path, encoding="utf-8") as handle:
        queue = json.load(handle)
    found = False
    for item in queue:
        if item.get("slug") != SLUG:
            continue
        found = True
        item["status"] = "published"
        item["published_at"] = "2026-12-08"
        item["url"] = "https://saasbill.io" + SLUG
        item["verification_note"] = (
            "Checked 2026-12-08 on https://stripe.com/gb/pricing and https://squareup.com/gb/en/pricing. "
            "Stripe online: 1.5% + 20p standard UK cards, 2.8% + 20p premium UK cards, 2.5% + 20p European Economic Area cards, 3.15% + 20p international cards, +2% if currency conversion is required. "
            "Stripe Terminal on the same pricing page: 1.4% + 10p per successful charge for UK and EEA cards, 2.9% + 10p for all other cards, +£0.10 per authorisation for Tap to Pay. The queue note had not captured Terminal rates. The page uses the Terminal rates and cites the pricing page. "
            "Bacs Direct Debit on the same page: 1%, minimum fee of 20p, £4.00 cap. The queue note had not captured the 1% rate. It is listed and is not in the card total. "
            "Dispute received fee £20.00. "
            "https://support.stripe.com/questions/what-s-the-difference-between-standard-and-premium-cards defines premium domestic cards as commercial, corporate, or business cards from Visa, Mastercard, and Cartes Bancaires. The pricing page links to that article. "
            "Square in person: 1.75% UK cards, 1.75% + 1.5% non-UK cards. Square online (Online Store, Online Checkout, eCommerce API): 1.4% + 25p UK cards, 2.5% + 25p non-UK cards. Manually entered and invoices: 2.5%, and 2.5% + 1.5% non-UK. No separate premium rate on that page. "
            "Reported, not Stripe's wording: https://beyondthebasket.beehiiv.com/p/beyond-the-basket-31-07-26 (31 Jul 2026) says that from 21 October 2026 the UK premium-card fee moves from 1.9% to 2.8% + 20p. https://www.blinkpayment.co.uk/stripe-pricing-increase/ reports 1.9% + 20p moving to 2.8% + 20p. "
            "The EEA / non-UK slider is priced as EEA cards. International cards outside the EEA, currency conversion, disputes, Bacs, Tap to Pay, keyed cards, and invoices are not in the Year-1 total. "
            "No affiliate partner and no /go/ link. Stripe in affiliate_links.json is editorial (is_affiliate false). A Reddit thread was the origin note only and is not linked."
        )
    if not found:
        raise SystemExit("queue entry missing")
    with open(queue_path, "w", encoding="utf-8") as handle:
        json.dump(queue, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def build():
    payload = load_payload()
    assert_payload(payload)
    body, description, faqs = build_body(payload)
    full_title = TITLE + " – saasbill.io"
    if len(full_title) > 60:
        raise SystemExit("title is %s characters: %s" % (len(full_title), full_title))
    if len(description) > 155:
        raise SystemExit("description is %s characters" % len(description))
    for banned in ("\u2014", "Best option", "Best choice", "Winner", "$0.00", "reddit.com", "/go/"):
        if banned in body:
            raise SystemExit("banned copy: " + banned)
    render_page(
        REL,
        TITLE,
        description,
        SLUG,
        body,
        faqs=faqs,
        published_date="2026-12-08",
        modified_datetime=MODIFIED,
        show_affiliate_note=False,
    )
    patch_site(payload)
    print("built", SLUG)


if __name__ == "__main__":
    build()
