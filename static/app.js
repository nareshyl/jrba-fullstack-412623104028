const $ = (id) => document.getElementById(id);
let selectedHour = null;
let currentUser = null;

function showMessage(message, type = "error") {
  const box = $("message");
  box.textContent = message;
  box.className = `message show ${type}`;
}
function clearMessage() {
  $("message").textContent = "";
  $("message").className = "message";
}
async function api(url, options = {}) {
  let response;
  try {
    response = await fetch(url, {
      credentials: "same-origin",
      ...options,
      headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) }
    });
  } catch (_error) {
    throw new Error("Cannot reach the server. Check your connection and try again.");
  }
  const text = await response.text();
  let data = {};
  try { data = text ? JSON.parse(text) : {}; } catch (_error) {
    throw new Error(`Server returned an unexpected response (${response.status}).`);
  }
  if (!response.ok) {
    const detail = data.details ? `: ${Object.values(data.details).join("; ")}` : "";
    throw new Error((data.error || `Request failed (${response.status})`) + detail);
  }
  return data;
}
function setUser(user) {
  currentUser = user;
  if (user) {
    $("user-info").textContent = `Logged in as ${user.name}${user.role === "staff" ? " (staff)" : ""}`;
    $("auth-forms").classList.add("hidden");
    $("logout-btn").classList.remove("hidden");
    loadMyBookings();
  } else {
    $("user-info").textContent = "Log in or create an account to book a court.";
    $("auth-forms").classList.remove("hidden");
    $("logout-btn").classList.add("hidden");
    $("my-bookings").replaceChildren();
    const li = document.createElement("li");
    li.className = "muted"; li.textContent = "Log in to view your bookings.";
    $("my-bookings").append(li);
  }
  updateBookButton();
}
async function loadCourts() {
  const result = await api("/api/courts");
  const select = $("court-select");
  select.replaceChildren();
  result.courts.forEach(court => {
    const option = document.createElement("option");
    option.value = court.id;
    option.textContent = `${court.name} · ${court.sport} · ${formatRupees(court.price_per_hour)}/hr`;
    select.append(option);
  });
  await loadSlots();
}
async function loadSlots() {
  selectedHour = null;
  $("slots").textContent = "Loading…";
  $("quote").textContent = "Select an available slot to see the price.";
  updateBookButton();
  try {
    const courtId = $("court-select").value;
    const playDate = $("date-input").value;
    const result = await api(`/api/courts/${encodeURIComponent(courtId)}/slots?date=${encodeURIComponent(playDate)}`);
    const container = $("slots");
    container.replaceChildren();
    result.slots.forEach(slot => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `slot ${slot.available ? "available" : "booked"}`;
      button.textContent = slotLabel(slot.hour);
      button.dataset.hour = slot.hour;
      button.disabled = !slot.available;
      if (slot.available) button.addEventListener("click", () => selectSlot(slot.hour, button));
      container.append(button);
    });
  } catch (error) {
    $("slots").textContent = "Slots could not be loaded.";
    showMessage(error.message);
  }
}
async function selectSlot(hour, button) {
  selectedHour = hour;
  document.querySelectorAll(".slot.selected").forEach(item => item.classList.remove("selected"));
  button.classList.add("selected");
  updateBookButton();
  await loadQuote();
}
async function loadQuote() {
  if (selectedHour === null) return;
  try {
    const url = buildQuoteUrl($("court-select").value, $("date-input").value, selectedHour, Number($("hours-select").value));
    const quote = await api(url);
    $("quote").textContent = quoteSummary(quote);
  } catch (error) {
    $("quote").textContent = error.message;
  }
}
function updateBookButton() {
  $("book-btn").disabled = !currentUser || selectedHour === null;
}
async function loadMyBookings() {
  if (!currentUser) return;
  try {
    const result = await api("/api/bookings/mine");
    const list = $("my-bookings");
    list.replaceChildren();
    if (!result.bookings.length) {
      const li = document.createElement("li"); li.className = "muted"; li.textContent = "No bookings yet."; list.append(li); return;
    }
    result.bookings.forEach(booking => {
      const li = document.createElement("li");
      li.className = "booking-item";
      li.dataset.id = booking.id;
      const info = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = `${booking.court_name} · ${booking.play_date}`;
      const detail = document.createElement("small");
      detail.textContent = `${slotLabel(booking.start_hour)} · ${booking.hours} hour(s) · ${formatRupees(booking.amount)}`;
      const status = document.createElement("span");
      status.className = "status"; status.textContent = booking.status;
      info.append(title, detail, document.createElement("br"), status);
      li.append(info);
      if (booking.status === "booked") {
        const cancel = document.createElement("button");
        cancel.type = "button"; cancel.className = "cancel-btn"; cancel.textContent = "Cancel";
        cancel.addEventListener("click", async () => {
          cancel.disabled = true;
          try {
            await api(`/api/bookings/${booking.id}/cancel`, { method: "POST" });
            showMessage(`Booking #${booking.id} cancelled.`, "success");
            await loadMyBookings(); await loadSlots();
          } catch (error) { showMessage(error.message); cancel.disabled = false; }
        });
        li.append(cancel);
      }
      list.append(li);
    });
  } catch (error) { showMessage(error.message); }
}
async function handleAuth(form, endpoint) {
  const values = Object.fromEntries(new FormData(form).entries());
  try {
    const result = await api(endpoint, { method: "POST", body: JSON.stringify(values) });
    setUser(result.user);
    form.reset();
    clearMessage();
    showMessage(`Welcome, ${result.user.name}!`, "success");
  } catch (error) { showMessage(error.message); }
}
$("login-form").addEventListener("submit", event => {
  event.preventDefault(); handleAuth(event.currentTarget, "/api/auth/login");
});
$("register-form").addEventListener("submit", event => {
  event.preventDefault(); handleAuth(event.currentTarget, "/api/auth/register");
});
$("logout-btn").addEventListener("click", async () => {
  try { await api("/api/auth/logout", { method: "POST" }); setUser(null); selectedHour = null; clearMessage(); showMessage("You have logged out.", "success"); }
  catch (error) { showMessage(error.message); }
});
$("court-select").addEventListener("change", loadSlots);
$("date-input").addEventListener("change", loadSlots);
$("hours-select").addEventListener("change", loadQuote);
$("book-btn").addEventListener("click", async () => {
  if (!currentUser || selectedHour === null) return;
  try {
    const booking = await api("/api/bookings", { method: "POST", body: JSON.stringify({
      court_id: Number($("court-select").value), date: $("date-input").value,
      start_hour: selectedHour, hours: Number($("hours-select").value)
    }) });
    showMessage(`Booked! Booking #${booking.id} – ${formatRupees(booking.amount)}`, "success");
    selectedHour = null;
    await loadSlots(); await loadMyBookings();
  } catch (error) { showMessage(error.message); }
});
async function start() {
  $("date-input").value = todayISO();
  try {
    await loadCourts();
    const result = await api("/api/auth/me");
    setUser(result.user);
  } catch (error) {
    if (error.message !== "Login required") showMessage(error.message);
    setUser(null);
  }
}
start();
