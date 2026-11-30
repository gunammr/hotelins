(function () {
  "use strict";

  const root = document.getElementById("admin-imports");
  if (!root) return;

  const form = document.getElementById("import-form");
  const status = document.getElementById("import-status");
  const preview = document.getElementById("import-preview");
  const summary = document.getElementById("import-summary");
  const errors = document.getElementById("import-errors");
  const ignored = document.getElementById("import-ignored");
  const commit = document.getElementById("import-commit");
  const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
  let activeBatch = null;
  let activeMapping = null;

  function notice(message, isError) {
    status.textContent = message;
    status.classList.toggle("text-danger", Boolean(isError));
    status.setAttribute("role", isError ? "alert" : "status");
  }

  async function read(response) {
    const body = await response.json();
    if (!response.ok) {
      const issue = body.error || {};
      const fields = Object.values(issue.fields || {}).flat().join(" ");
      throw new Error([issue.message || "Permintaan gagal.", fields].filter(Boolean).join(" "));
    }
    return body.data;
  }

  function mappingFromForm() {
    const mapping = {
      text: document.getElementById("import-text-column").value.trim(),
      rating: document.getElementById("import-rating-column").value.trim(),
    };
    for (const [key, id] of [
      ["guest_name", "import-guest-column"],
      ["reviewed_at", "import-date-column"],
      ["source_review_id", "import-source-column"],
      ["hotel", "import-hotel-column"],
    ]) {
      const column = document.getElementById(id).value.trim();
      if (column) mapping[key] = column;
    }
    return mapping;
  }

  function showBatch(batch) {
    summary.textContent = `Total ${batch.total_rows}; valid ${batch.accepted}; duplikat ${batch.duplicate}; tidak valid ${batch.invalid}.`;
    errors.replaceChildren();
    for (const issue of batch.errors || []) {
      const entry = document.createElement("li");
      entry.textContent = `Baris ${issue.row}: ${issue.message} (${issue.code})`;
      errors.append(entry);
    }
    ignored.textContent = (batch.ignored_label_columns || []).length
      ? `Kolom label sumber diabaikan: ${batch.ignored_label_columns.join(", ")}.`
      : "";
    if (batch.analysis_counts) {
      const counts = batch.analysis_counts;
      const progress = document.createElement("li");
      progress.textContent = `Analisis: pending ${counts.pending || 0}, processing ${counts.processing || 0}, done ${counts.done || 0}, failed ${counts.failed || 0}, stale ${counts.stale || 0}.`;
      errors.append(progress);
    }
    preview.hidden = false;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    activeBatch = null;
    activeMapping = mappingFromForm();
    preview.hidden = true;
    const file = document.getElementById("import-file").files[0];
    if (!file) {
      notice("Pilih file ulasan terlebih dahulu.", true);
      return;
    }
    const payload = new FormData();
    payload.append("file", file);
    payload.append("mapping", JSON.stringify(activeMapping));
    notice("Memeriksa file…");
    try {
      activeBatch = await read(await fetch(`${root.dataset.apiRoot}preview/`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "X-CSRFToken": csrf },
        body: payload,
      }));
      showBatch(activeBatch);
      commit.disabled = !root.dataset.hotelId || activeBatch.state !== "preview";
      notice("Preview siap. Periksa ringkasan sebelum konfirmasi.");
    } catch (error) {
      notice(error.message || "Preview gagal.", true);
    }
  });

  commit.addEventListener("click", async () => {
    if (!activeBatch || !root.dataset.hotelId) return;
    if (!window.confirm("Impor baris valid dari preview ini?")) return;
    commit.disabled = true;
    notice("Menyimpan ulasan…");
    let committed = false;
    try {
      const batchUrl = `${root.dataset.apiRoot}${activeBatch.batch_id}/`;
      const saved = await read(await fetch(`${batchUrl}commit/`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({
          commit_token: activeBatch.commit_token,
          mapping: activeMapping,
          hotel_id: root.dataset.hotelId,
        }),
      }));
      committed = true;
      showBatch(saved);
      notice("Impor tersimpan. Analisis ulasan diproses di latar belakang.");
      const progress = await read(await fetch(batchUrl, { credentials: "same-origin" }));
      showBatch(progress);
    } catch (error) {
      commit.disabled = committed;
      notice(
        committed ? "Impor tersimpan; progres belum dapat dimuat." : (error.message || "Impor gagal."),
        !committed
      );
    }
  });
})();
