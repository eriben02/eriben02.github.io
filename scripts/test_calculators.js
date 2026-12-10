#!/usr/bin/env node
/**
 * Chargeback calculator checks.
 * Run from the repo root: node scripts/test_calculators.js
 */
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const rel = "public/chargeback-fee-and-recovery-calculator/index.html";
const mirrorRel = "public/pricing/stripe-shopify-chargeback-fee-and-chargeflow-roi-calculator/index.html";
const html = fs.readFileSync(path.join(root, rel), "utf8");
const mirror = fs.readFileSync(path.join(root, mirrorRel), "utf8");
const keptUrl = "https://saasbill.io/chargeback-fee-and-recovery-calculator/";

function fail(msg) {
  console.error("FAIL:", msg);
  process.exit(1);
}

for (const bad of ["\u2014", "&mdash;", "SaaSTruth", "Erik Bengtsson"]) {
  if (html.includes(bad) || mirror.includes(bad)) fail("banned token " + bad);
}

const required = [
  "Paddle ($20 dispute fee)",
  "Stripe ($15 + $15 counter fee)",
  "Shopify Payments ($15 fee)",
  "Manual In-House Dispute Handling",
  "Chargeflow Pay-On-Performance",
  "Chargeback Protection is not listed",
  "deprecated Chargeback Protection",
  "Baseline (20% Win Rate)",
  "25% of recovered dollars",
  "best-card",
  "Lowest modeled cost",
  "The 65% win rate is our planning assumption, not a Chargeflow figure. Adjust it to yours.",
  "Chargeblast",
  "Show calculation",
  "math-drawer",
  'data-track="vendor-cta"',
  'data-vendor="chargeflow"',
  "https://www.chargeflow.io/",
];
for (const token of required) {
  if (!html.includes(token)) fail("missing " + token);
}
if (!mirror.includes('rel="canonical" href="' + keptUrl + '"')) fail("redirect canonical");
if (!mirror.includes('content="0; url=' + keptUrl + '"')) fail("redirect refresh");
if (!mirror.includes('location.replace("' + keptUrl + '")')) fail("redirect replace");
if (!mirror.includes('content="noindex"')) fail("redirect noindex");
if (!mirror.includes('href="' + keptUrl + '">Chargeback cost calculator</a>')) fail("redirect link");
if (mirror.includes("function calcChargeback") || mirror.includes("/go/")) fail("redirect must stay a short page");

const match = html.match(/function calcChargeback\(input\) \{[\s\S]*?\n\}\n\nfunction renderChargeback/);
if (!match) fail("could not extract calcChargeback");
const sandbox = {};
vm.createContext(sandbox);
vm.runInContext(match[0].replace(/\nfunction renderChargeback$/, ""), sandbox);
const c = sandbox.calcChargeback({ orders: 2000, aov: 120, rate: 0.0065, fee: 15, counterFee: 15 });

assert.strictEqual(c.gmv, 2880000);
assert.strictEqual(c.disputes, 156);
assert.strictEqual(c.disputed, 18720);
assert.strictEqual(c.fees, 2340);
assert.strictEqual(c.unmanaged, 21060);
assert.strictEqual(c.manualGross, 3744);
assert.strictEqual(c.manualLost, 14976);
assert.strictEqual(c.manualOps, 4680);
assert.strictEqual(c.manualNetAfterOps, -936);
assert.strictEqual(c.manualFeeKept, 2340);
assert.strictEqual(c.manualCounterKept, 1872);
assert.strictEqual(c.manualLoss, 23868);
assert.strictEqual(c.recovered, 12168);
assert.strictEqual(c.successFee, 3042);
assert.strictEqual(c.netRecovered, 9126);
assert.strictEqual(c.cfLost, 6552);
assert.strictEqual(c.cfOps, 0);
assert.strictEqual(c.cfFeeKept, 2340);
assert.strictEqual(c.cfLoss, 11934);
assert.strictEqual(c.savings, 11934);
assert.ok(c.cfLoss < c.manualLoss);
assert.ok(!html.includes("0.40%") && !html.includes("0.4%"), "do not print 0.40% as a Chargeback Protection price");
assert.ok(!mirror.includes("0.40%") && !mirror.includes("0.4%"), "redirect must not print 0.40%");

const severe = sandbox.calcChargeback({ orders: 2000, aov: 120, rate: 0.02, fee: 15, counterFee: 15 });
assert.ok(severe.cfLoss < severe.manualLoss, "at a 2% dispute rate pay-on-performance should still cost less than manual handling");
assert.strictEqual(severe.disputes, 480);
assert.strictEqual(c.cfWin, 0.65);
assert.strictEqual(c.manualWin, 0.2);

const shopify = sandbox.calcChargeback({ orders: 2000, aov: 120, rate: 0.0065, fee: 15, feeReturnedOnWin: true });
assert.strictEqual(shopify.manualFeeKept, 1872);
assert.strictEqual(shopify.cfFeeKept, 819);
assert.strictEqual(shopify.manualLoss, 21528);
assert.strictEqual(shopify.cfLoss, 10413);

const paddle = sandbox.calcChargeback({ orders: 2000, aov: 120, rate: 0.0065, fee: 20 });
assert.strictEqual(paddle.fees, 3120);
assert.strictEqual(paddle.manualLoss, 22776);
assert.strictEqual(paddle.cfLoss, 12714);
assert.strictEqual(paddle.savings, 10062);

console.log("ok chargeback calculator: net $9,126, save $11,934 vs manual drain $23,868");

function extractFn(file, name) {
  const text = fs.readFileSync(path.join(root, file), "utf8");
  for (const bad of ["\u2014", "&mdash;", "SaaSTruth", "Erik Bengtsson"]) {
    if (text.includes(bad)) fail(file + " banned token " + bad);
  }
  const re = new RegExp("function " + name + "\\([^)]*\\) \\{[\\s\\S]*?\\n\\}");
  const m = text.match(re);
  if (!m) fail("missing " + name + " in " + file);
  const box = {};
  vm.createContext(box);
  vm.runInContext(m[0], box);
  return { text, fn: box[name] };
}

const reserve = extractFn("public/exit/stripe-shopify-paddle-frozen-funds-alternatives/index.html", "calcReserveDisputes");
if (!reserve.text.includes('id="res-dispute-rate"')) fail("missing res-dispute-rate");
if (!reserve.text.includes('id="res-output"')) fail("missing res-output");
if (!reserve.text.includes('data-vendor="chargeflow"')) fail("reserve page missing chargeflow vendor");
if (!reserve.text.includes("https://www.chargeflow.io/")) fail("reserve page missing chargeflow url");
const rd = reserve.fn(50000, 0.65);
assert.strictEqual(rd.disputesYr, 39);
assert.strictEqual(rd.disputed, 3900);
assert.strictEqual(rd.fees, 585);
assert.strictEqual(rd.prep, 1170);
assert.strictEqual(rd.drain, 5655);
assert.strictEqual(rd.netRecovered, 1901);

const stripe = extractFn("public/pricing/stripe-billing-0-7-percent-recurring-tax-calculator/index.html", "calcStripeDisputes");
if (!stripe.text.includes('id="sb-dispute-rate"')) fail("missing sb-dispute-rate");
if (!stripe.text.includes("Annual chargeback and dispute drain")) fail("stripe billing missing drain label");
const sd = stripe.fn(40000, 800, 0.5);
assert.strictEqual(sd.disputes, 48);
assert.strictEqual(sd.disputed, 2400);
assert.strictEqual(sd.fees, 720);
assert.strictEqual(sd.counter, 720);
assert.strictEqual(sd.drain, 3840);
assert.strictEqual(sd.net, 1170);
for (const token of [
  "Chargeflow (Automated Dispute Recovery)",
  "25% of recovered disputes ($0/mo fixed)",
  "$0/yr base fee",
  "Pay-on-performance add-on for Stripe/Shopify on disputed volume ($0 fee on unrecovered disputes). The 65% win rate is our planning assumption, not a Chargeflow figure. Adjust it to yours.",
  "Saves $' + cb.net.toLocaleString('en-US') + '/yr net",
  "https://www.chargeflow.io/pricing",
  'href="https://www.chargeflow.io/"',
  'data-vendor="${r.vendor}"',
  "ctaLocation: 'table-row'",
  "View Chargeflow pricing"
]) {
  if (!stripe.text.includes(token)) fail("stripe billing table missing " + token);
}

const both = extractFn("public/faq/stripe-vs-paddle-true-cost/index.html", "calcProcessorDisputes");
if (!both.text.includes('id="sp-dispute-rate"')) fail("missing sp-dispute-rate");
const ss = both.fn(50000, 1000, 0.5, 15);
const pp = both.fn(50000, 1000, 0.5, 20);
assert.strictEqual(ss.disputes, 60);
assert.strictEqual(ss.disputed, 3000);
assert.strictEqual(ss.unrecovered, 2400);
assert.strictEqual(ss.fees, 900);
assert.strictEqual(ss.drain, 3300);
assert.strictEqual(ss.net, 1462);
assert.strictEqual(pp.fees, 1200);
assert.strictEqual(pp.drain, 3600);
for (const token of [
  "Chargeflow (Automated Dispute Recovery)",
  "Saves $' + stripeCb.net.toLocaleString('en-US') + '/yr net",
  "https://www.chargeflow.io/pricing",
  "ctaLocation: 'table-row'"
]) {
  if (!both.text.includes(token)) fail("stripe vs paddle table missing " + token);
}

const take = extractFn("public/compare/gumroad-vs-whop-vs-lemon-squeezy-take-rate-calculator/index.html", "calcChargeflowOnDisputes");
if (!take.text.includes('id="tr-cf-cta"')) fail("missing take-rate chargeflow cta");
const td = take.fn(29, 200, 0.5);
assert.strictEqual(td.disputedYr, 348);
assert.strictEqual(td.feeYr, 180);
assert.strictEqual(td.net, 169);

const home = fs.readFileSync(path.join(root, "public/index.html"), "utf8");
for (const token of ["Sticker Price: Base rate", "Sticker Price: Per-tx fees", "0.65% chargeback drain", "Monthly GMV ($k)", "Monthly transactions", "$0 evidence prep", "0.75% is a commonly cited monitoring level"]) {
  if (!home.includes(token)) fail("homepage missing " + token);
}
const payStart = home.indexOf("/* QUOTE_PAY_PROFILE_START */");
const payEnd = home.indexOf("/* QUOTE_PAY_PROFILE_END */");
if (payStart < 0 || payEnd < 0) fail("homepage missing quotePayProfile");
const paySandbox = { window: {} };
paySandbox.window = paySandbox;
vm.runInNewContext(home.slice(payStart, payEnd), paySandbox);
const payStripe = paySandbox.quotePayProfile("stripe-payments", 50000, 1000);
const payWhop = paySandbox.quotePayProfile("whop-payments", 50000, 1000);
const payPaddle = paySandbox.quotePayProfile("paddle-mor", 50000, 1000);
const payLemon = paySandbox.quotePayProfile("lemon-squeezy", 50000, 1000);
const payCf = paySandbox.quotePayProfile("chargeflow", 50000, 1000);
assert.strictEqual(payStripe.total, 2683);
assert.strictEqual(payStripe.h, 933);
assert.strictEqual(payStripe.gapLine, "+$933/mo (+$11,196/yr, +53% above the $1,750/mo list price)");
assert.strictEqual(payWhop.total, 2483);
assert.strictEqual(payWhop.without, 2483);
assert.strictEqual(payWhop.held, 0);
assert.strictEqual(payPaddle.total, 3390);
assert.strictEqual(payPaddle.h, 390);
assert.strictEqual(payLemon.total, 3833);
assert.strictEqual(payLemon.h, 833);
assert.strictEqual(payCf.netYr, 1901);
assert.strictEqual(payCf.netMo, 158);
assert.strictEqual(payCf.b, 0);
assert.strictEqual(payCf.s, 0);

console.log("ok payment calculators: reserve net $1,901, stripe billing net $1,170, stripe vs paddle net $1,462");

const microRel = "pricing/stripe-micro-subscription-fixed-fee-calculator/index.html";
const microHtml = fs.readFileSync(path.join(root, microRel), "utf8");
const microPublic = fs.readFileSync(path.join(root, "public", microRel), "utf8");
assert.strictEqual(microHtml, microPublic);
for (const bad of ["\u2014", "&mdash;", "Best option", "Winner", "$0.00"]) {
  if (microHtml.includes(bad)) fail("micro page banned token " + bad);
}
const microBox = {};
vm.createContext(microBox);
let microSrc = "";
for (const name of ["microMoneyFromCents", "microPercent", "calcMicroSubscription", "microLowestSentence", "microTableHtml", "microMathText", "microShell"]) {
  const re = new RegExp("function " + name + "\\([^)]*\\) \\{[\\s\\S]*?\\n\\}");
  const m = microHtml.match(re);
  if (!m) fail("missing " + name);
  microSrc += m[0] + "\n";
}
vm.runInContext(microSrc, microBox);
const microMoney = microBox.microMoneyFromCents;
const microPercent = microBox.microPercent;
const calcMicro = microBox.calcMicroSubscription;
const microLowest = microBox.microLowestSentence;
const microTable = microBox.microTableHtml;
const microShell = microBox.microShell;
const card = { subscribers: 1, method: "card", billingOn: false, disputes: 0 };
const monthly = calcMicro(Object.assign({ price: 1, interval: "monthly" }, card));
const yearly = calcMicro(Object.assign({ price: 1, interval: "yearly" }, card));
assert.strictEqual(monthly.rows[0].perChargeCents, 33);
assert.strictEqual(microPercent(33, 100), "33%");
assert.strictEqual(monthly.rows[0].yearCents, 396);
assert.strictEqual(monthly.revenueCents - monthly.rows[0].yearCents, 804);
assert.strictEqual(yearly.rows[0].perChargeCents, 65);
assert.strictEqual(microPercent(65, 1200), "5.4%");
assert.strictEqual(yearly.rows[3].perChargeCents, 62);
assert.strictEqual(monthly.rows[1].perChargeCents, 55);
assert.strictEqual(monthly.rows[2].perChargeCents, 56);
assert.strictEqual(monthly.rows[3].perChargeCents, 33);
assert.strictEqual(microLowest(monthly), "Lowest Year-1 fees: Stripe and Whop at $3.96.");
assert.ok(microHtml.includes(microTable(Object.assign({ price: 1, interval: "monthly" }, card))));
assert.ok(microHtml.includes(microShell(Object.assign({ price: 1, interval: "monthly" }, card)).sub));
assert.ok(microHtml.includes("On a $1 charge, Stripe's 2.9% + $0.30 takes $0.33 (33%). Billed yearly at $12, it is $0.65 (5.4%)."));
const five = calcMicro({ price: 5, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 0 });
assert.strictEqual(five.rows[0].perChargeCents, 45);
assert.strictEqual(five.rows[0].yearCents, 540);
assert.strictEqual(microPercent(45, 500), "9%");
const fiveYear = calcMicro({ price: 5, interval: "yearly", subscribers: 1, method: "card", billingOn: false, disputes: 0 });
assert.strictEqual(fiveYear.rows[0].perChargeCents, 204);
assert.strictEqual(microPercent(204, 6000), "3.4%");
const fiveAch = calcMicro({ price: 5, interval: "monthly", subscribers: 1, method: "ach", billingOn: false, disputes: 0 });
assert.strictEqual(fiveAch.rows[0].perChargeCents, 4);
assert.strictEqual(fiveAch.rows[0].yearCents, 48);
assert.strictEqual(fiveAch.rows[3].perChargeCents, 8);
assert.strictEqual(fiveAch.rows[1].processingKnown, false);
assert.strictEqual(fiveAch.rows[2].processingKnown, false);
const ten = calcMicro({ price: 10, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 0 });
assert.strictEqual(ten.rows[0].perChargeCents, 59);
assert.strictEqual(microPercent(59, 1000), "5.9%");
assert.strictEqual(microMoney(five.rows[0].perChargeCents * 2), "$0.90");
for (const token of ["$0.45", "$5.40", "$2.04", "3.4%", "$0.04", "0.8%", "$0.48", "$0.08", "$0.59", "5.9%", "$0.90"]) {
  if (!microHtml.includes(token)) fail("static page missing " + token);
}
const disputed = calcMicro({ price: 1, interval: "monthly", subscribers: 1, method: "card", billingOn: false, disputes: 2 });
assert.strictEqual(disputed.rows[0].yearCents, 396 + 3000);
assert.strictEqual(disputed.rows[3].yearCents, 396 + 3000);
assert.strictEqual(disputed.rows[1].yearCents, 660);
assert.strictEqual(disputed.rows[2].yearKnown, false);
const achDollar = calcMicro({ price: 1, interval: "monthly", subscribers: 1, method: "ach", billingOn: false, disputes: 0 });
assert.strictEqual(achDollar.rows[0].perChargeCents, 1);
assert.strictEqual(achDollar.rows[3].perChargeCents, 2);
for (const interval of ["monthly", "quarterly", "yearly"]) {
  for (let price = 1; price <= 50; price++) {
    const achOff = calcMicro({ price: price, interval: interval, subscribers: 1, method: "ach", billingOn: false, disputes: 0 });
    assert.ok(achOff.rows[0].yearCents < achOff.rows[3].yearCents, "Stripe ACH should be lower at " + price + " " + interval);
    const cardOff = calcMicro({ price: price, interval: interval, subscribers: 1, method: "card", billingOn: false, disputes: 0 });
    if (interval === "yearly") {
      assert.ok(cardOff.rows[3].yearCents < cardOff.rows[0].yearCents, "Whop yearly card should be lower at " + price);
    }
  }
}
const bigAch = calcMicro({ price: 50, interval: "yearly", subscribers: 1, method: "ach", billingOn: true, disputes: 0 });
assert.ok(bigAch.rows[3].yearCents < bigAch.rows[0].yearCents, "Whop ACH can be lower once billing is on");
const billedYear = calcMicro({ price: 1, interval: "yearly", subscribers: 1, method: "card", billingOn: true, disputes: 0 });
assert.strictEqual(billedYear.rows[0].perChargeCents, 73);
assert.strictEqual(billedYear.rows[3].perChargeCents, 68);

console.log("ok micro subscription: $1 card $0.33 (33%), yearly $0.65 (5.4%)");
require(path.join(root, "tests/test_calculator_scenarios.js")).main();
