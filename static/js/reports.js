document.addEventListener("DOMContentLoaded", () => {
  initReportsPage();

  const sampleBtn = document.getElementById("reportsLoadSampleBtn");
  if (sampleBtn) {
    sampleBtn.addEventListener("click", async () => {
      sampleBtn.disabled = true;
      await loadSampleDatasetQuick(initReportsPage);
      sampleBtn.disabled = false;
    });
  }

  document.getElementById("createReportForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await createAndSaveReport();
  });
});

async function initReportsPage() {
  try {
    const status = await fetchJSON("/api/status");
    const noDsNotice = document.getElementById("reportNoDatasetNotice");
    const createBtn = document.getElementById("createReportBtn");
    const directPdfBtn = document.getElementById("directActivePdfBtn");
    const titleInput = document.getElementById("newReportTitle");

    if (!status.has_active_dataset) {
      noDsNotice.classList.remove("d-none");
      createBtn.disabled = true;
      directPdfBtn.classList.add("disabled");
    } else {
      noDsNotice.classList.add("d-none");
      createBtn.disabled = false;
      directPdfBtn.classList.remove("disabled");
      if (!titleInput.value.trim() && status.active_dataset) {
        titleInput.value = `Workload Report — ${status.active_dataset.filename}`;
      }
    }

    await loadReportHistory(true);
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function createAndSaveReport() {
  const btn = document.getElementById("createReportBtn");
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Generating...';

  try {
    const res = await fetchJSON("/api/narrative", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: document.getElementById("newReportTitle").value.trim(),
        tone: document.getElementById("newReportTone").value,
        engine: "local_nlg",
        save_report: true,
      }),
    });
    showToast("Report generated and saved to SQLite!", "success");
    await loadReportHistory(false);
    if (res.report_id) {
      await previewReport(res.report_id);
    }
  } catch (err) {
    showToast(err.message, "danger");
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-journal-check me-2"></i>Generate &amp; Save Report';
  }
}

async function loadReportHistory(autoSelectFirst = false) {
  const emptyEl = document.getElementById("reportHistoryEmpty");
  const listEl = document.getElementById("reportHistoryList");
  const countBadge = document.getElementById("reportCountBadge");

  try {
    const data = await fetchJSON("/api/reports");
    const reports = data.reports || [];
    countBadge.textContent = `${reports.length} report${reports.length === 1 ? "" : "s"}`;

    if (reports.length === 0) {
      emptyEl.classList.remove("d-none");
      listEl.innerHTML = "";
      return;
    }

    emptyEl.classList.add("d-none");
    listEl.innerHTML = reports
      .map(
        (r) => `
        <div class="border rounded-3 p-3 bg-light">
          <div class="d-flex justify-content-between align-items-start gap-2">
            <div>
              <div class="fw-semibold small">${escapeHTML(r.title)}</div>
              <div class="text-muted" style="font-size: 0.74rem;">
                ${escapeHTML(r.dataset_name)} &bull; ${escapeHTML(r.tone)} &bull; ${r.created_at}
              </div>
            </div>
            <div class="d-flex gap-1 flex-shrink-0">
              <button class="btn btn-sm btn-outline-primary" onclick="previewReport(${r.id})" title="Preview">
                <i class="bi bi-eye"></i>
              </button>
              <a class="btn btn-sm btn-primary" href="/api/reports/${r.id}/pdf" title="Download PDF">
                <i class="bi bi-file-earmark-pdf"></i>
              </a>
              <button class="btn btn-sm btn-outline-danger" onclick="removeReport(${r.id})" title="Delete">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </div>
        </div>
      `
      )
      .join("");

    if (autoSelectFirst && reports.length > 0) {
      await previewReport(reports[0].id);
    }
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function previewReport(reportId) {
  try {
    const res = await fetchJSON(`/api/reports/${reportId}`);
    const r = res.report;
    const s = r.metrics.summary;
    const depts = r.metrics.departments;
    const n = r.narrative;

    document.getElementById("reportPreviewEmpty").classList.add("d-none");
    document.getElementById("reportPreviewBody").classList.remove("d-none");

    document.getElementById("previewReportTitle").textContent = r.title;
    document.getElementById("previewReportMeta").textContent =
      `Dataset: ${r.dataset_name} • Generated: ${r.created_at} • Engine: ${r.ai_engine}`;

    const pdfBtn = document.getElementById("previewDownloadPdfBtn");
    pdfBtn.href = `/api/reports/${r.id}/pdf`;
    pdfBtn.classList.remove("disabled");

    document.getElementById("previewKpiStrip").innerHTML = `
      <div class="col-6 col-sm-3">
        <div class="border rounded p-2 bg-light">
          <div class="small text-muted">Received</div>
          <div class="fw-bold text-primary">${formatNumber(s.total_received)}</div>
        </div>
      </div>
      <div class="col-6 col-sm-3">
        <div class="border rounded p-2 bg-light">
          <div class="small text-muted">Completed</div>
          <div class="fw-bold text-success">${formatNumber(s.total_completed)}</div>
        </div>
      </div>
      <div class="col-6 col-sm-3">
        <div class="border rounded p-2 bg-light">
          <div class="small text-muted">Pending</div>
          <div class="fw-bold text-danger">${formatNumber(s.total_pending)}</div>
        </div>
      </div>
      <div class="col-6 col-sm-3">
        <div class="border rounded p-2 bg-light">
          <div class="small text-muted">Completion</div>
          <div class="fw-bold text-dark">${s.completion_rate.toFixed(2)}%</div>
        </div>
      </div>
    `;

    document.getElementById("previewNarrativeBox").textContent = n.executive_summary;

    document.getElementById("previewDeptTable").innerHTML = depts
      .map(
        (d) => `
        <tr>
          <td class="fw-semibold">${escapeHTML(d.department)}</td>
          <td class="text-end">${formatNumber(d.received)}</td>
          <td class="text-end">${formatNumber(d.completed)}</td>
          <td class="text-end text-danger fw-semibold">${formatNumber(d.pending)}</td>
          <td class="text-end">${d.completion_rate.toFixed(1)}%</td>
          <td class="text-end">${d.processing_days.toFixed(1)}</td>
          <td class="text-center">${statusPillHTML(d.status)}</td>
        </tr>
      `
      )
      .join("");

    document.getElementById("previewRecsList").innerHTML = (n.recommendations || [])
      .map((item) => `<li>${escapeHTML(item)}</li>`)
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function removeReport(reportId) {
  try {
    await fetchJSON(`/api/reports/${reportId}`, { method: "DELETE" });
    showToast("Report deleted from history.", "info");
    await loadReportHistory(true);
  } catch (err) {
    showToast(err.message, "danger");
  }
}
