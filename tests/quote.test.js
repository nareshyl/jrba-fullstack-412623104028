process.env.TZ = "Asia/Kolkata";
const test = require("node:test");
const assert = require("node:assert");
const q = require("../static/quote.js");

test("slotLabel shows 12 PM for noon", () => assert.strictEqual(q.slotLabel(12), "12 PM"));
test("peak boundary is reflected by server pricing tests", () => assert.strictEqual(q.slotLabel(18), "6 PM"));
test("buildQuoteUrl follows the API start_hour contract", () => {
  assert.strictEqual(q.buildQuoteUrl(1, "2026-12-12", 18, 2),
    "/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=2");
});
test("quoteSummary reads total, not an undefined property", () => {
  assert.strictEqual(q.quoteSummary({subtotal:3200,gst:576,total:3776,lines:[{},{}]}),
    "2 hours: ₹3,200 + GST ₹576 = ₹3,776");
});
test("todayISO uses Indian calendar date across UTC midnight", () => {
  assert.strictEqual(q.todayISO(new Date("2026-12-12T20:00:00Z")), "2026-12-13");
});
test("formatRupees uses Indian digit grouping", () => assert.strictEqual(q.formatRupees(125000), "₹1,25,000"));
