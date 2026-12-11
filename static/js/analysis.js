let compChart = null;
let pressureChart = null;

document.addEventListener("DOMContentLoaded", () => {
  loadAnalysisData();

  const btn = document.getElementById("analysisLoadSampleBtn");
  if (btn) {
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      await loadSampleDatasetQuick(loadAnalysisData);
      btn.disabled = false;
    });
  }
});

async function loadAnalysisData() {
  const loadingEl = document.getElementById("analysisLoading");
  const emptyEl = document.getElementById("analysisEmpty");
  const contentEl = document.getElementById("analysisContent");

  loadingEl.classList.remove("d-none");
  emptyEl.classList.add("d-none");
  contentEl.classList.add("d-none");

  try {
    const data = await fetchJSON("/api/analysis");
    loadingEl.classList.add("d-none");

    if (!data.has_data) {
      emptyEl.classList.remove("d-none");
      return;
    }

    contentEl.classList.remove("d-none");
    renderAnalysis(data);
  } catch (err) {
    loadingEl.classList.add("d-none");
    showToast(err.message, "danger");
  }
}

function renderAnalysis(data) {
  const ins = data.insights;
  const s = data.summary;

  document.getElementById("insHighestPendingDept").textContent = ins.highest_pending_dept;
  document.getElementById("insHighestPendingMeta").textContent =
    `${formatNumber(ins.highest_pending_count)} pending (${ins.highest_pending_share.toFixed(1)}% of backlog)`;

  document.getElementById("insLowestCompDept").textContent = ins.lowest_completion_dept;
  document.getElementById("insLowestCompMeta").textContent =
    `${ins.lowest_completion_rate.toFixed(2)}% completion rate`;

  document.getElementById("insSlowestDept").textContent = ins.slowest_dept;
  document.getElementById("insSlowestMeta").textContent =
    `${ins.slowest_days.toFixed(1)} avg processing days (overall avg: ${s.avg_processing_days}d)`;

  document.getElementById("insBestDept").textContent = ins.highest_completion_dept;
  document.getElementById("insBestMeta").textContent =
    `${ins.highest_completion_rate.toFixed(2)}% completion rate`;

  const overloadedText =
    ins.overloaded_departments.length > 0
      ? `Overloaded department(s) identified: <strong>${ins.overloaded_departments.map(escapeHTML).join(", ")}</strong>. `
      : "No departments crossed the critical overload threshold (&ge; 70 pressure score). ";
  const moderateText =
    ins.moderate_departments.length > 0
      ? `Watchlist (Moderate): <strong>${ins.moderate_departments.map(escapeHTML).join(", ")}</strong>. `
      : "";
  document.getElementById("overloadSummaryText").innerHTML =
    `${overloadedText}${moderateText}Overall completion rate across ${s.department_count} departments is <strong>${s.completion_rate.toFixed(2)}%</strong>.`;

  renderAnalysisCharts(data);
  renderAnalysisTable(data.departments);
}

function renderAnalysisCharts(data) {
  if (compChart) compChart.destroy();
  if (pressureChart) pressureChart.destroy();

  const charts = data.charts;

  const compCtx = document.getElementById("completionRateChart").getContext("2d");
  compChart = new Chart(compCtx, {
    type: "bar",
    data: {
      labels: charts.labels,
      datasets: [
        {
          label: "Completion Rate (%)",
          data: charts.completion_rates,
          backgroundColor: charts.completion_rates.map((r) =>
            r >= 85 ? "#16a34a" : r >= 78 ? "#1d6fd6" : "#d97706"
          ),
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, max: 100 },
      },
    },
  });

  const pressureCtx = document.getElementById("pressureScoreChart").getContext("2d");
  pressureChart = new Chart(pressureCtx, {
    type: "bar",
    data: {
      labels: charts.labels,
      datasets: [
        {
          label: "Pressure Score",
          data: charts.pressure_scores,
          backgroundColor: data.departments.map((d) =>
            d.status === "Overloaded"
              ? "#dc2626"
              : d.status === "Moderate"
              ? "#f59e0b"
              : "#16a34a"
          ),
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, max: 100 },
      },
    },
  });
}

function renderAnalysisTable(departments) {
  const tbody = document.getElementById("analysisTableBody");
  tbody.innerHTML = departments
    .map(
      (d) => `
      <tr>
        <td>
          <div class="fw-semibold">${escapeHTML(d.department)}</div>
          <div class="small text-muted">${escapeHTML(d.status_reason)}</div>
        </td>
        <td class="text-end">${formatNumber(d.received)}</td>
        <td class="text-end text-success">${formatNumber(d.completed)}</td>
        <td class="text-end text-danger fw-semibold">${formatNumber(d.pending)}</td>
        <td class="text-end">${d.pending_share.toFixed(1)}%</td>
        <td class="text-end fw-semibold">${d.completion_rate.toFixed(2)}%</td>
        <td class="text-end">${d.processing_days.toFixed(1)} d</td>
        <td class="text-end fw-semibold">${d.pressure_score.toFixed(1)}</td>
        <td class="text-center">${statusPillHTML(d.status)}</td>
      </tr>
    `
    )
    .join("");
}
