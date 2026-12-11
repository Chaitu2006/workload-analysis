let latestExecutiveText = "";

document.addEventListener("DOMContentLoaded", () => {
  initEngineSelector();
  checkDatasetAndGenerateInitial();

  const sampleBtn = document.getElementById("narrativeLoadSampleBtn");
  if (sampleBtn) {
    sampleBtn.addEventListener("click", async () => {
      sampleBtn.disabled = true;
      await loadSampleDatasetQuick(checkDatasetAndGenerateInitial);
      sampleBtn.disabled = false;
    });
  }

  document.getElementById("narrativeForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await generateNarrative(true);
  });

  document.getElementById("copyNarrativeBtn").addEventListener("click", async () => {
    if (!latestExecutiveText) return;
    try {
      await navigator.clipboard.writeText(latestExecutiveText);
      showToast("Narrative copied to clipboard!", "success");
    } catch {
      showToast("Could not copy automatically. Please select and copy.", "warning");
    }
  });
});

function initEngineSelector() {
  const engineSelect = document.getElementById("engineSelect");
  const externalBox = document.getElementById("externalModelFields");
  const apiKeyGroup = document.getElementById("apiKeyGroup");
  const modelInput = document.getElementById("modelIdInput");

  engineSelect.addEventListener("change", () => {
    const val = engineSelect.value;
    if (val === "local_nlg") {
      externalBox.classList.add("d-none");
    } else {
      externalBox.classList.remove("d-none");
      apiKeyGroup.classList.toggle("d-none", val === "hf_local");
      if (val === "hf_local" || val === "hf_api") {
        modelInput.placeholder = "google/flan-t5-base";
      } else if (val === "openai") {
        modelInput.placeholder = "gpt-4o-mini";
      } else if (val === "gemini") {
        modelInput.placeholder = "gemini-2.0-flash";
      }
    }
  });
}

async function checkDatasetAndGenerateInitial() {
  const loadingEl = document.getElementById("narrativeLoading");
  const emptyEl = document.getElementById("narrativeEmpty");
  const contentEl = document.getElementById("narrativeContent");

  loadingEl.classList.remove("d-none");
  emptyEl.classList.add("d-none");
  contentEl.classList.add("d-none");

  try {
    const status = await fetchJSON("/api/status");
    loadingEl.classList.add("d-none");

    if (!status.has_active_dataset) {
      emptyEl.classList.remove("d-none");
      return;
    }

    contentEl.classList.remove("d-none");
    const titleInput = document.getElementById("reportTitleInput");
    if (!titleInput.value.trim() && status.active_dataset) {
      titleInput.value = `Workload Narrative Report — ${status.active_dataset.filename}`;
    }

    // Generate preview automatically without duplicating history on initial page view
    await generateNarrative(false);
  } catch (err) {
    loadingEl.classList.add("d-none");
    showToast(err.message, "danger");
  }
}

async function generateNarrative(saveReport = true) {
  const btn = document.getElementById("generateNarrativeBtn");
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Generating...';

  const payload = {
    title: document.getElementById("reportTitleInput").value.trim(),
    tone: document.getElementById("toneSelect").value,
    engine: document.getElementById("engineSelect").value,
    api_key: document.getElementById("apiKeyInput").value.trim(),
    model_id: document.getElementById("modelIdInput").value.trim(),
    custom_focus: document.getElementById("customFocusInput").value.trim(),
    save_report: saveReport,
  };

  try {
    const res = await fetchJSON("/api/narrative", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    renderNarrativeOutput(res);
    if (saveReport && res.report_id) {
      showToast("AI narrative generated and saved to Report History!", "success");
    }
  } catch (err) {
    showToast(err.message, "danger");
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="bi bi-stars me-2"></i>Generate AI Narrative';
  }
}

function renderNarrativeOutput(res) {
  const n = res.narrative;
  const s = res.analysis.summary;
  const ins = res.analysis.insights;

  latestExecutiveText = n.executive_summary;
  document.getElementById("narrativeExecutiveBox").textContent = n.executive_summary;
  document.getElementById("narrativeEngineBadge").textContent = `Engine: ${n.engine_used}`;

  const noticeBox = document.getElementById("aiNoticeAlert");
  if (n.ai_notice) {
    noticeBox.textContent = n.ai_notice;
    noticeBox.classList.remove("d-none");
  } else {
    noticeBox.classList.add("d-none");
  }

  const enhBox = document.getElementById("aiEnhancementBox");
  if (n.ai_enhancement) {
    enhBox.innerHTML = `<strong>AI Model Summary:</strong> ${escapeHTML(n.ai_enhancement)}`;
    enhBox.classList.remove("d-none");
  } else {
    enhBox.classList.add("d-none");
  }

  const pdfBtn = document.getElementById("downloadGeneratedPdfBtn");
  if (res.report_id) {
    pdfBtn.href = `/api/reports/${res.report_id}/pdf`;
    pdfBtn.classList.remove("disabled");
  } else {
    pdfBtn.href = "/api/reports/active/pdf";
    pdfBtn.classList.remove("disabled");
  }

  // Verified stats strip
  document.getElementById("verifiedStatsStrip").innerHTML = `
    <div class="col-6 col-md-3">
      <div class="bg-white border rounded p-2">
        <div class="text-muted">Received</div>
        <div class="fw-bold text-primary">${formatNumber(s.total_received)}</div>
      </div>
    </div>
    <div class="col-6 col-md-3">
      <div class="bg-white border rounded p-2">
        <div class="text-muted">Completed</div>
        <div class="fw-bold text-success">${formatNumber(s.total_completed)}</div>
      </div>
    </div>
    <div class="col-6 col-md-3">
      <div class="bg-white border rounded p-2">
        <div class="text-muted">Pending</div>
        <div class="fw-bold text-danger">${formatNumber(s.total_pending)}</div>
      </div>
    </div>
    <div class="col-6 col-md-3">
      <div class="bg-white border rounded p-2">
        <div class="text-muted">Highest Pending</div>
        <div class="fw-bold text-dark">${escapeHTML(ins.highest_pending_dept)}</div>
      </div>
    </div>
  `;

  fillList("deptPerfList", n.department_performance);
  fillList("problemsList", n.workload_problems);
  fillList("pendingList", n.pending_highlights);
  fillList("recommendationsList", n.recommendations);
}

function fillList(elementId, items) {
  const el = document.getElementById(elementId);
  el.innerHTML = (items || []).map((item) => `<li>${escapeHTML(item)}</li>`).join("");
}
