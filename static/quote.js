// AI-assisted implementation: verified with Node's built-in test runner.
function todayISO(now) {
  now = now || new Date();
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit"
  }).formatToParts(now);
  const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
  return `${values.year}-${values.month}-${values.day}`;
}

function slotLabel(hour) {
  const suffix = hour < 12 ? "AM" : "PM";
  const h = hour % 12 === 0 ? 12 : hour % 12;
  return h + " " + suffix;
}

function formatRupees(amount) {
  return "₹" + Number(amount).toLocaleString("en-IN");
}

function buildQuoteUrl(courtId, playDate, startHour, hours) {
  const params = new URLSearchParams({
    court_id: courtId, date: playDate, start_hour: startHour, hours: hours
  });
  return "/api/quote?" + params.toString();
}

function quoteSummary(quote) {
  const label = quote.lines.length === 1 ? "1 hour" : quote.lines.length + " hours";
  return label + ": " + formatRupees(quote.subtotal) + " + GST " + formatRupees(quote.gst) +
    " = " + formatRupees(quote.total);
}

if (typeof module !== "undefined") {
  module.exports = { todayISO, slotLabel, formatRupees, buildQuoteUrl, quoteSummary };
}
