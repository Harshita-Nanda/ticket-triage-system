// dashboard.js — loads /api/stats and draws three Chart.js charts.

// Same colors as the CSS so priorities look the same everywhere.
const PRIORITY_COLORS = { P1: "#c8372d", P2: "#e08a1e", P3: "#3c7db8", P4: "#8a97a3" };
const SENTIMENT_COLORS = { Positive: "#3f9a63", Neutral: "#8a97a3", Negative: "#c8372d" };
const ACCENT = "#2d6a8e";

Chart.defaults.font.family = '"Public Sans", "Segoe UI", Roboto, Arial, sans-serif';
Chart.defaults.color = "#5b6b7a";

function barChart(canvasId, counts, colors, horizontal = false) {
  const labels = Object.keys(counts);
  new Chart(document.getElementById(canvasId), {
    type: "bar",
    data: {
      labels: labels,
      datasets: [{
        label: "Tickets",
        data: Object.values(counts),
        backgroundColor: colors ? labels.map((l) => colors[l]) : ACCENT,
        borderRadius: 4,
      }],
    },
    options: {
      indexAxis: horizontal ? "y" : "x",   // "y" = horizontal bars
      maintainAspectRatio: false,          // fill the .chart-box height
      plugins: { legend: { display: false } },
      scales: {
        x: { beginAtZero: true, ticks: { precision: 0 } },
        y: { beginAtZero: true, ticks: { precision: 0 } },
      },
    },
  });
}

function doughnutChart(canvasId, counts, colors) {
  const labels = Object.keys(counts);
  new Chart(document.getElementById(canvasId), {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [{
        data: Object.values(counts),
        backgroundColor: labels.map((l) => colors[l]),
      }],
    },
    options: { maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
  });
}

async function loadDashboard() {
  const response = await fetch("/api/stats");
  const stats = await response.json();

  document.getElementById("total").textContent = stats.total;

  if (stats.total === 0) {
    document.getElementById("charts").hidden = true;
    document.getElementById("empty-state").hidden = false;
    return;
  }

  const urgent = stats.priority.P1 || 0;
  document.getElementById("p1-note").textContent =
    urgent === 1 ? "1 ticket needs urgent attention (P1)" : `${urgent} tickets need urgent attention (P1)`;

  // Make sure P1–P4 always appear in order, even when a count is 0.
  const priorityCounts = {};
  ["P1", "P2", "P3", "P4"].forEach((p) => (priorityCounts[p] = stats.priority[p] || 0));

  barChart("category-chart", stats.category, null, true);
  barChart("priority-chart", priorityCounts, PRIORITY_COLORS);
  doughnutChart("sentiment-chart", stats.sentiment, SENTIMENT_COLORS);
}

loadDashboard();
