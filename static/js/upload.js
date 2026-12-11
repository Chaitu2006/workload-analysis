let selectedFile = null;

document.addEventListener("DOMContentLoaded", () => {
  initDropzone();
  loadActivePreview();
  loadDatasetHistory();

  const sampleBtn = document.getElementById("uploadLoadSampleBtn");
  if (sampleBtn) {
    sampleBtn.addEventListener("click", async () => {
      sampleBtn.disabled = true;
      await loadSampleDatasetQuick(async (data) => {
        showSuccessBox(data.message);
        renderPreviewTable(data.filename, data.records);
        await loadDatasetHistory();
      });
      sampleBtn.disabled = false;
    });
  }
});

function initDropzone() {
  const dropZone = document.getElementById("dropZone");
  const fileInput = document.getElementById("fileInput");
  const browseBtn = document.getElementById("browseFileBtn");
  const uploadForm = document.getElementById("uploadForm");

  browseBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
  });

  dropZone.addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
      setSelectedFile(fileInput.files[0]);
    }
  });

  ["dragenter", "dragover"].forEach((evt) => {
    dropZone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropZone.classList.add("drag-over");
    });
  });

  ["dragleave", "drop"].forEach((evt) => {
    dropZone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropZone.classList.remove("drag-over");
    });
  });

  dropZone.addEventListener("drop", (e) => {
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      setSelectedFile(files[0]);
    }
  });

  uploadForm.addEventListener("submit", handleUploadSubmit);
}

function setSelectedFile(file) {
  selectedFile = file;
  const label = document.getElementById("selectedFileLabel");
  const submitBtn = document.getElementById("uploadSubmitBtn");

  label.textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  label.classList.remove("d-none");
  submitBtn.disabled = false;

  hideAlerts();
}

function hideAlerts() {
  document.getElementById("validationErrorBox").classList.add("d-none");
  document.getElementById("validationSuccessBox").classList.add("d-none");
}

function showErrorsBox(errors) {
  const box = document.getElementById("validationErrorBox");
  const list = document.getElementById("validationErrorList");
  document.getElementById("validationSuccessBox").classList.add("d-none");
  list.innerHTML = errors.map((e) => `<li>${escapeHTML(e)}</li>`).join("");
  box.classList.remove("d-none");
}

function showSuccessBox(message) {
  const box = document.getElementById("validationSuccessBox");
  const msg = document.getElementById("validationSuccessMsg");
  document.getElementById("validationErrorBox").classList.add("d-none");
  msg.textContent = message;
  box.classList.remove("d-none");
}

async function handleUploadSubmit(e) {
  e.preventDefault();
  if (!selectedFile) {
    showErrorsBox(["Please select a CSV or Excel file first."]);
    return;
  }

  const submitBtn = document.getElementById("uploadSubmitBtn");
  submitBtn.disabled = true;
  submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Validating...';

  const formData = new FormData();
  formData.append("file", selectedFile);

  try {
    const data = await fetchJSON("/api/upload", {
      method: "POST",
      body: formData,
    });
    showSuccessBox(data.message);
    showToast("Dataset validated and uploaded!", "success");
    renderPreviewTable(data.filename, data.records);
    await refreshGlobalStatus();
    await loadDatasetHistory();
  } catch (err) {
    const errors = (err.payload && err.payload.errors) || [err.message];
    showErrorsBox(errors);
    showToast("Validation failed. See error details.", "danger");
  } finally {
    submitBtn.disabled = false;
    submitBtn.innerHTML = '<i class="bi bi-check2-circle me-1"></i>Validate &amp; Upload Dataset';
  }
}

async function loadActivePreview() {
  try {
    const data = await fetchJSON("/api/dashboard");
    if (data.has_data && data.records) {
      renderPreviewTable(data.dataset.filename, data.records);
    }
  } catch (err) {
    console.error(err);
  }
}

function renderPreviewTable(filename, records) {
  document.getElementById("previewSubtitle").textContent = `Showing data from ${filename}`;
  document.getElementById("previewRowBadge").textContent = `${records.length} departments`;
  document.getElementById("previewEmpty").classList.add("d-none");
  document.getElementById("previewTableWrapper").classList.remove("d-none");

  const tbody = document.getElementById("previewTableBody");
  tbody.innerHTML = records
    .map(
      (r, idx) => `
      <tr>
        <td class="text-muted">${idx + 1}</td>
        <td class="fw-semibold">${escapeHTML(r.Department)}</td>
        <td class="text-end">${formatNumber(r.Received)}</td>
        <td class="text-end text-success">${formatNumber(r.Completed)}</td>
        <td class="text-end text-danger">${formatNumber(r.Pending)}</td>
        <td class="text-end">${Number(r.Processing_Days).toFixed(1)}</td>
      </tr>
    `
    )
    .join("");
}

async function loadDatasetHistory() {
  const emptyEl = document.getElementById("datasetHistoryEmpty");
  const listEl = document.getElementById("datasetHistoryList");

  try {
    const data = await fetchJSON("/api/datasets");
    const datasets = data.datasets || [];
    if (datasets.length === 0) {
      emptyEl.classList.remove("d-none");
      listEl.innerHTML = "";
      return;
    }

    emptyEl.classList.add("d-none");
    listEl.innerHTML = datasets
      .map(
        (ds) => `
        <div class="border rounded-3 p-3 ${ds.is_active ? "border-primary bg-primary bg-opacity-10" : "bg-light"}">
          <div class="d-flex justify-content-between align-items-start gap-2">
            <div>
              <div class="fw-semibold small">
                ${escapeHTML(ds.filename)}
                ${ds.is_active ? '<span class="badge text-bg-primary ms-1">Active</span>' : ""}
              </div>
              <div class="text-muted" style="font-size: 0.75rem;">
                ${ds.row_count} depts &bull; ${formatNumber(ds.total_received)} apps &bull; ${ds.uploaded_at}
              </div>
            </div>
            <div class="d-flex gap-1">
              ${
                !ds.is_active
                  ? `<button class="btn btn-sm btn-outline-primary" onclick="activateDataset(${ds.id})">Use</button>`
                  : ""
              }
              <button class="btn btn-sm btn-outline-danger" onclick="removeDataset(${ds.id})" title="Delete">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </div>
        </div>
      `
      )
      .join("");
  } catch (err) {
    console.error(err);
  }
}

async function activateDataset(datasetId) {
  try {
    await fetchJSON(`/api/datasets/${datasetId}/activate`, { method: "POST" });
    showToast("Active dataset switched.", "success");
    await refreshGlobalStatus();
    await loadActivePreview();
    await loadDatasetHistory();
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function removeDataset(datasetId) {
  try {
    await fetchJSON(`/api/datasets/${datasetId}`, { method: "DELETE" });
    showToast("Dataset removed.", "info");
    await refreshGlobalStatus();
    await loadDatasetHistory();
    const dash = await fetchJSON("/api/dashboard");
    if (dash.has_data) {
      renderPreviewTable(dash.dataset.filename, dash.records);
    } else {
      document.getElementById("previewEmpty").classList.remove("d-none");
      document.getElementById("previewTableWrapper").classList.add("d-none");
      document.getElementById("previewRowBadge").textContent = "0 rows";
      document.getElementById("previewSubtitle").textContent = "Upload or select a dataset to preview rows";
    }
  } catch (err) {
    showToast(err.message, "danger");
  }
}
