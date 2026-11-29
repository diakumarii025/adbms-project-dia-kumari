const token = document.querySelector('meta[name="csrf-token"]').content;
const money = (n) => new Intl.NumberFormat("en-PK").format(n);
const values = (form) => Object.fromEntries(new FormData(form));
function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
async function api(path, method = "GET", data, signal) {
  const options = {
    method,
    signal,
    headers: { "X-CSRF-Token": token, "Content-Type": "application/json" },
  };
  if (data) options.body = JSON.stringify(data);
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Connection unavailable. Check your connection and retry.");
  }
  const result = await response.json().catch(() => ({}));
  if (!response.ok)
    throw new Error(result.error || "Request failed. Refresh and try again.");
  return result;
}
function facts(entries) {
  const list = node("dl", undefined, "facts");
  for (const [key, value] of entries) {
    const pair = node("div");
    pair.append(node("dt", key), node("dd", value));
    list.append(pair);
  }
  return list;
}
function vehicle(result, v) {
  result.append(
    node("h3", v.registration_no),
    facts([
      ["Vehicle", `${v.manufacturer} ${v.model}`],
      ["Category", v.vehicle_type],
      ["Engine", `${v.engine_cc} cc`],
      ["Color", v.color],
      ["Model year", v.year],
      ["Registered", v.registration_date],
      ["Current-year tax", v.tax_status],
    ]),
  );
}
const form = document.querySelector("#service-form");
if (form) {
  const result = document.querySelector("#result");
  let pending;
  form.addEventListener("input", () => {
    pending?.abort();
    result.replaceChildren(
      node("h2", "Ready to check"),
      node("p", "Submit the updated details."),
    );
    form.querySelector("button").disabled = false;
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    pending?.abort();
    const controller = (pending = new AbortController());
    const service = form.dataset.service;
    const data = values(form);
    const reg = encodeURIComponent(data.reg || "");
    const endpoints = {
      verify: `/api/vehicle/${reg}?category=${encodeURIComponent(data.category || "")}`,
      "plate-status": `/api/plate/${reg}`,
      "tax-calculator": "/api/tax/calculate",
      "owner/verify": "/api/owner/verify",
    };
    form.querySelector("button").disabled = true;
    result.replaceChildren(node("p", "Checking the registry…"));
    try {
      const post = ["tax-calculator", "owner/verify"].includes(service);
      const record = await api(
        endpoints[service],
        post ? "POST" : "GET",
        post ? data : undefined,
        controller.signal,
      );
      result.replaceChildren(node("div", "REGISTRY RESPONSE", "eyebrow"));
      if (service === "verify") {
        result.append(node("h2", "Vehicle dossier"));
        vehicle(result, record);
      } else if (service === "plate-status") {
        result.append(
          node("h2", record.plate_number),
          node("p", `Application date: ${record.application_date}`),
        );
        const stages = ["Pending", "Processing", "Ready", "Delivered"];
        const timeline = node("ol", undefined, "timeline");
        for (const [i, stage] of stages.entries()) {
          const item = node(
            "li",
            stage === record.status ? `${stage} · Current stage` : stage,
          );
          if (i <= stages.indexOf(record.status)) item.className = "complete";
          timeline.append(item);
        }
        result.append(timeline);
        if (record.delivery_date)
          result.append(node("p", `Delivered on ${record.delivery_date}`));
      } else if (service === "tax-calculator") {
        result.append(
          node("h2", `PKR ${money(record.total)}`),
          node("p", "Estimated annual token tax for the selected period."),
          facts([
            ["Category", record.category],
            ["Rate rule", record.rule],
            ["Annual rate", `PKR ${money(record.annual_rate)}`],
            ["Years", record.years],
          ]),
        );
      } else {
        result.append(node("h2", `${record.vehicles.length} linked vehicles`));
        record.vehicles.forEach((v) => vehicle(result, v));
        if (!record.vehicles.length)
          result.append(
            node("p", "No active vehicles are registered to this account."),
          );
      }
    } catch (error) {
      if (!controller.signal.aborted)
        result.replaceChildren(
          node("h2", "Lookup notice"),
          node("p", error.message),
        );
    } finally {
      if (pending === controller) form.querySelector("button").disabled = false;
    }
  });
  if (form.elements.reg?.value) form.requestSubmit();
}
for (const button of document.querySelectorAll("[data-role]")) {
  button.addEventListener("click", () => {
    for (const tab of document.querySelectorAll("[data-role]"))
      tab.setAttribute("aria-pressed", String(tab === button));
    document.querySelector("#login-tip").textContent =
      button.dataset.role === "admin"
        ? "Use the private administrator credentials issued during setup."
        : "Citizen demo: citizen / SindhDemo123!";
  });
}
const login = document.querySelector("#login");
const editor = document.querySelector("#record-form");
async function submitForm(form, method, endpoint, success) {
  const feedback = form.querySelector(".feedback");
  const buttons = form.querySelectorAll("button");
  buttons.forEach((button) => (button.disabled = true));
  feedback.textContent = "Submitting…";
  try {
    const result = await api(endpoint, method, values(form));
    success(result);
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    buttons.forEach((button) => (button.disabled = false));
  }
}
login?.addEventListener("submit", (event) => {
  event.preventDefault();
  submitForm(login, "POST", "/api/login", (result) =>
    location.assign(result.destination),
  );
});
editor?.addEventListener("submit", (event) => {
  event.preventDefault();
  submitForm(
    editor,
    editor.dataset.edit === "yes" ? "PUT" : "POST",
    editor.dataset.endpoint,
    (result) =>
      location.assign(
        `${location.pathname}?edit=${encodeURIComponent(result._id)}&saved=1#editor`,
      ),
  );
});
if (editor && new URLSearchParams(location.search).has("saved"))
  editor.querySelector(".feedback").textContent = "Record saved.";
document.querySelector("#archive")?.addEventListener("click", () => {
  if (
    confirm(
      "Archive this vehicle? It will disappear from operational lookups and dashboard totals.",
    )
  )
    submitForm(editor, "DELETE", editor.dataset.endpoint, () =>
      location.assign(location.pathname),
    );
});
