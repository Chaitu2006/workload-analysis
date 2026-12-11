/**
 * Shared client utilities for Public Service Workload Narrative Assistant
 */

document.addEventListener("DOMContentLoaded", () => {
  initSidebarToggle();
  refreshGlobalStatus();
});

function initSidebarToggle() {
  const sidebar = document.getElementById("appSidebar");
  const backdrop = document.getElementById("sidebarBackdrop");
  const openBtn = document.getElementById("openSidebarBtn");
  const closeBtn = document.getElementById("closeSidebarBtn");

  if (!sidebar) return;

  const closeSidebar = () => {
    sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("show");
  };

  if (openBtn) {
    openBtn.addEventListener("click", () => {
      sidebar.classList.add("open");
      if (backdrop) backdrop.classList.add("show");
    });
  }

  if (closeBtn) closeBtn.addEventListener("click", closeSidebar);
  if (backdrop) backdrop.addEventListener("click", closeSidebar);
}

async function fetchJSON(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const errMsg =
      (Array.isArray(data.errors) && data.errors.join(" ")) ||
      data.error ||
      data.message ||
      `Request failed (${response.status})`;
    const error = new Error(errMsg);
    error.payload = data;
    throw error;
  }
  return data;
}

async function refreshGlobalStatus() {
  try {
    const status = await fetchJSON("/api/status");
    const dot = document.getElementById("sidebarStatusDot");
    const nameEl = document.getElementById("sidebarDatasetName");
    const metaEl = document.getElementById("sidebarDatasetMeta");
    const topBadgeText = document.getElementById("topbarDatasetText");

    if (status.has_active_dataset && status.active_dataset) {
      const ds = status.active_dataset;
      if (dot) {
        dot.classList.remove("offline");
        dot.classList.add("online");
      }
      if (nameEl) nameEl.textContent = ds.filename;
      if (metaEl) metaEl.textContent = `${ds.row_count} departments • ${ds.uploaded_at}`;
      if (topBadgeText) topBadgeText.textContent = `${ds.filename} (${ds.row_count} depts)`;
    } else {
      if (dot) {
        dot.classList.remove("online");
        dot.classList.add("offline");
      }
      if (nameEl) nameEl.textContent = "No dataset loaded";
      if (metaEl) metaEl.textContent = "Upload CSV/Excel or load sample";
      if (topBadgeText) topBadgeText.textContent = "No Dataset Loaded";
    }
    return status;
  } catch (err) {
    console.error("Failed to fetch status:", err);
    return null;
  }
}

async function loadSampleDatasetQuick(onSuccessCallback) {
  try {
    const data = await fetchJSON("/api/load-sample", { method: "POST" });
    showToast(data.message || "Sample dataset loaded!", "success");
    await refreshGlobalStatus();
    if (typeof onSuccessCallback === "function") {
      await onSuccessCallback(data);
    }
  } catch (err) {
    showToast(err.message, "danger");
  }
}

function showToast(message, variant = "primary") {
  const container = document.getElementById("toastContainer");
  if (!container) return;

  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center text-bg-${variant} border-0`;
  toastEl.setAttribute("role", "alert");
  toastEl.setAttribute("aria-live", "assertive");
  toastEl.setAttribute("aria-atomic", "true");

  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${escapeHTML(message)}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
    </div>
  `;

  container.appendChild(toastEl);
  const toast = new bootstrap.Toast(toastEl, { delay: 3800 });
  toast.show();
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
}

function formatNumber(num) {
  if (num === null || num === undefined || Number.isNaN(Number(num))) return "0";
  return Number(num).toLocaleString("en-US");
}

function escapeHTML(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function statusPillHTML(status) {
  const cls =
    status === "Overloaded"
      ? "overloaded"
      : status === "Moderate"
      ? "moderate"
      : "optimal";
  const icon =
    status === "Overloaded"
      ? "bi-exclamation-triangle-fill"
      : status === "Moderate"
      ? "bi-clock-history"
      : "bi-check-circle-fill";
  return `<span class="status-pill ${cls}"><i class="bi ${icon}"></i>${escapeHTML(status)}</span>`;
}
