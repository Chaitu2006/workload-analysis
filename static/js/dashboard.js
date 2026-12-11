let barChartInstance = null;
let doughnutChartInstance = null;
let daysChartInstance = null;

document.addEventListener("DOMContentLoaded", () => {
  loadDashboardData();

  const loadSampleBtn = document.getElementById("dashLoadSampleBtn");
  if (loadSampleBtn) {
    loadSampleBtn.addEventListener("click", async () => {
      loadSampleBtn.disabled = true;
      await loadSampleDatasetQuick(loadDashboardData);
      loadSampleBtn.disabled = false;
    });
  }
});

async function loadDashboardData() {
  const loadingEl = document.getElementById("dashboardLoading");
  const emptyEl = document.getElementById("dashboardEmpty");
  const contentEl = document.getElementById("dashboardContent");

  loadingEl.classList.remove("d-none");
  emptyEl.classList.add("d-none");
  contentEl.classList.add("d-none");

  try {
    const data = await fetchJSON("/api/dashboard");
    loadingEl.classList.add("d-none");

    if (!data.has_data) {
      emptyEl.classList.remove("d-none");
      return;
    }

    contentEl.classList.remove("d-none");
    renderDashboard(data);
  } catch (err) {
    loadingEl.classList.add("d-none");
    showToast(err.message, "danger");
  }
}

function renderDashboard(data) {
  const s = data.summary;
  const ins = data.insights;
  const ds = data.dataset;

  document.getElementById("dashDatasetName").textContent = ds.filename;
  document.getElementById("dashDatasetMeta").textContent =
    `Uploaded ${ds.uploaded_at} • Avg Processing: ${s.avg_processing_days} days`;

  document.getElementById("kpiReceived").textContent = formatNumber(s.total_received);
  document.getElementById("kpiDeptCount").textContent = formatNumber(s.department_count);
  document.getElementById("kpiCompleted").textContent = formatNumber(s.total_completed);
  document.getElementById("kpiPending").textContent = formatNumber(s.total_pending);
  document.getElementById("kpiHighestPendingDept").textContent =
    `${ins.highest_pending_dept} (${formatNumber(ins.highest_pending_count)})`;
  document.getElementById("kpiCompletionRate").textContent = `${s.completion_rate.toFixed(2)}%`;
  document.getElementById("kpiCompletionBar").style.width = `${Math.min(100, s.completion_rate)}%`;

  renderCharts(data.charts);
  renderDepartmentTable(data.departments);
}

function renderCharts(charts) {
  if (barChartInstance) barChartInstance.destroy();
  if (doughnutChartInstance) doughnutChartInstance.destroy();
  if (daysChartInstance) daysChartInstance.destroy();

  const barCtx = document.getElementById("workloadBarChart").getContext("2d");
  barChartInstance = new Chart(barCtx, {
    type: "bar",
    data: {
      labels: charts.labels,
      datasets: [
        {
          label: "Received",
          data: charts.received,
          backgroundColor: "#1d6fd6",
          borderRadius: 6,
        },
        {
          label: "Completed",
          data: charts.completed,
          backgroundColor: "#16a34a",
          borderRadius: 6,
        },
        {
          label: "Pending",
          data: charts.pending,
          backgroundColor: "#dc2626",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top" },
      },
      scales: {
        y: { beginAtZero: true },
      },
    },
  });

  const palette = ["#0b3a6a", "#1d6fd6", "#3b82f6", "#60a5fa", "#93c5fd", "#0284c7", "#38bdf8"];
  const doughnutCtx = document.getElementById("pendingDoughnutChart").getContext("2d");
  doughnutChartInstance = new Chart(doughnutCtx, {
    type: "doughnut",
    data: {
      labels: charts.labels,
      datasets: [
        {
          data: charts.pending,
          backgroundColor: charts.labels.map((_, idx) => palette[idx % palette.length]),
          borderWidth: 2,
          borderColor: "#ffffff",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "60%",
      plugins: {
        legend: { position: "bottom" },
      },
    },
  });

  const daysCtx = document.getElementById("processingDaysChart").getContext("2d");
  daysChartInstance = new Chart(daysCtx, {
    type: "bar",
    data: {
      labels: charts.labels,
      datasets: [
        {
          label: "Avg Processing Days",
          data: charts.processing_days,
          backgroundColor: "#0f4c81",
          borderRadius: 6,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        x: { beginAtZero: true },
      },
    },
  });
}

function renderDepartmentTable(departments) {
  const tbody = document.getElementById("dashDeptTableBody");
  tbody.innerHTML = departments
    .map(
      (d) => `
      <tr>
        <td class="fw-semibold">${escapeHTML(d.department)}</td>
        <td class="text-end">${formatNumber(d.received)}</td>
        <td class="text-end text-success fw-medium">${formatNumber(d.completed)}</td>
        <td class="text-end text-danger fw-semibold">${formatNumber(d.pending)}</td>
        <td class="text-end">${d.completion_rate.toFixed(1)}%</td>
        <td class="text-end">${d.processing_days.toFixed(1)}</td>
        <td class="text-center">${statusPillHTML(d.status)}</td>
      </tr>
    `
    )
    .join("");
}
