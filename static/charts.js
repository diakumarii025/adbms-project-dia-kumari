const metrics = JSON.parse(document.querySelector("#metrics").textContent);
const colors = [
  "#137965",
  "#24465f",
  "#d69a48",
  "#628da8",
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
  new Chart(canvas, {
    type: key === "fleet" ? "doughnut" : "bar",
    data: {
      labels: rows.map((row) => row._id),
      datasets: [
        {
          label: "Vehicles",
          data: rows.map((row) => row.count),
          backgroundColor: colors,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { display: key === "fleet" } },
    },
  });
}
