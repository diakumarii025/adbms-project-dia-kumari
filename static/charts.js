const metrics = JSON.parse(document.querySelector("#metrics").textContent);
const colors = [
  "#001227",
  "#006c4a",
  "#0096d5",
  "#89ceff",
  "#947493",
  "#add8c8",
];
for (const canvas of document.querySelectorAll("[data-series]")) {
  const key = canvas.dataset.series;
  const rows = metrics[key];
  if (!rows.some((row) => row.count)) {
    canvas.replaceWith(document.createTextNode("No records yet."));
    continue;
  }
  const dashboard = document.body.classList.contains("design-admin");
  const doughnut = key === "fleet";
  if (dashboard && doughnut) {
    const total = document.createElement("span");
    total.className = "chart-total";
    total.textContent = metrics.vehicles.toLocaleString();
    const label = document.createElement("small");
    label.textContent = "Provincial fleet";
    total.append(label);
    canvas.after(total);
  }
  new Chart(canvas, {
    type: key === "fleet" ? "doughnut" : "bar",
    data: {
      labels: rows.map((row) => row._id),
      datasets: [
        {
          label: "Vehicles",
          data: rows.map((row) => row.count),
          backgroundColor: !doughnut && dashboard ? "#0f2742" : colors,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { display: doughnut && !dashboard } },
    },
  });
}
