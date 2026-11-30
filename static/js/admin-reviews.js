(function () {
  "use strict";

  async function api(url, options) {
    const response = await fetch(url, { credentials: "same-origin", ...options });
    if (response.status === 204) return null;
    const body = await response.json();
    if (!response.ok) {
      const error = body.error || {};
      const fields = Object.values(error.fields || {}).flat().join(" ");
      throw new Error([error.message || "Permintaan gagal.", fields].filter(Boolean).join(" "));
    }
    return body.data;
  }

  function setStatus(element, message, isError) {
    element.textContent = message;
    element.classList.toggle("text-danger", Boolean(isError));
    element.setAttribute("role", isError ? "alert" : "status");
  }

  function formatDate(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("id-ID", {
      dateStyle: "medium",
      timeZone: "Asia/Makassar",
    }).format(date);
  }

  const list = document.getElementById("admin-reviews");
  if (list) {
    const form = document.getElementById("review-filters");
    const body = document.getElementById("review-list-body");
    const status = document.getElementById("review-list-status");
    const pageLabel = document.getElementById("review-page");
    const prev = document.getElementById("review-prev");
    const next = document.getElementById("review-next");
    const exportLink = document.getElementById("review-export");
    const exportBase = exportLink.href.split("?")[0];
    let page = 1;
    let total = 0;

    async function load() {
      setStatus(status, "Memuat ulasan…");
      const query = new URLSearchParams();
      for (const [key, value] of new FormData(form)) {
        if (String(value).trim()) query.set(key, String(value).trim());
      }
      const exportQuery = new URLSearchParams(query);
      exportQuery.set("format", "csv");
      exportLink.href = `${exportBase}?${exportQuery}`;
      query.set("page", String(page));
      try {
        const response = await fetch(`${list.dataset.apiUrl}?${query}`, {
          credentials: "same-origin",
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error?.message || "Gagal memuat ulasan.");
        total = payload.meta.total;
        body.replaceChildren();
        for (const item of payload.data) {
          const row = body.insertRow();
          for (const value of [
            formatDate(item.reviewed_at || item.created_at),
            item.guest_name,
            String(item.rating),
            item.text.length > 120 ? `${item.text.slice(0, 120)}…` : item.text,
            item.analysis_status,
          ]) {
            row.insertCell().textContent = value;
          }
          const link = document.createElement("a");
          link.href = `${window.location.pathname}${item.id}/`;
          link.textContent = "Detail";
          row.insertCell().append(link);
        }
        const lastPage = Math.max(1, Math.ceil(total / payload.meta.page_size));
        prev.disabled = page <= 1;
        next.disabled = page >= lastPage;
        pageLabel.textContent = `Halaman ${page} dari ${lastPage}`;
        setStatus(status, total ? `${total} ulasan ditemukan.` : "Belum ada ulasan untuk filter ini.");
      } catch (error) {
        body.replaceChildren();
        setStatus(status, error.message || "Gagal memuat ulasan.", true);
      }
    }

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      page = 1;
      load();
    });
    prev.addEventListener("click", () => { page -= 1; load(); });
    next.addEventListener("click", () => { page += 1; load(); });
    load();
  }

  const detail = document.getElementById("admin-review-detail");
  if (detail) {
    const form = document.getElementById("review-edit");
    const status = document.getElementById("review-detail-status");
    const analysisStatus = document.getElementById("review-analysis-status");
    const aspects = document.getElementById("review-aspects");
    const modelVersion = document.getElementById("review-model-version");
    const guest = document.getElementById("review-guest");
    const rating = document.getElementById("review-rating");
    const text = document.getElementById("review-text");
    const retry = document.getElementById("review-retry");
    const remove = document.getElementById("review-delete");
    const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
    let version;
    let originalGuest;

    function show(item) {
      version = item.version;
      originalGuest = item.guest_name;
      guest.value = item.guest_name;
      rating.value = String(item.rating);
      text.value = item.text;
      analysisStatus.textContent = `Status analisis: ${item.analysis_status}${item.analysis_error_code ? ` (${item.analysis_error_code})` : ""}`;
      retry.disabled = item.analysis_status !== "failed";
      aspects.replaceChildren();
      modelVersion.textContent = item.analysis ? `Model: ${item.analysis.model_version}` : "Hasil terkini belum tersedia.";
      for (const result of item.analysis?.aspects || []) {
        const entry = document.createElement("li");
        entry.textContent = `${result.aspect}: ${result.polarity}`;
        aspects.append(entry);
      }
      form.hidden = false;
    }

    async function reload() {
      try {
        show(await api(detail.dataset.apiUrl));
        setStatus(status, "Data ulasan terkini dimuat.");
      } catch (error) {
        setStatus(status, error.message || "Gagal memuat ulasan.", true);
      }
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const payload = { version, rating: Number(rating.value), text: text.value };
      if (guest.value !== originalGuest) payload.guest_name = guest.value;
      try {
        show(await api(detail.dataset.apiUrl, {
          method: "PATCH",
          headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
          body: JSON.stringify(payload),
        }));
        setStatus(status, "Perubahan tersimpan. Analisis dijadwalkan ulang jika diperlukan.");
      } catch (error) {
        setStatus(status, error.message || "Gagal menyimpan ulasan.", true);
      }
    });

    retry.addEventListener("click", async () => {
      try {
        show(await api(detail.dataset.retryUrl, {
          method: "POST",
          headers: { "X-CSRFToken": csrf },
        }));
        setStatus(status, "Analisis dijadwalkan ulang.");
      } catch (error) {
        setStatus(status, error.message || "Gagal mengulang analisis.", true);
      }
    });

    remove.addEventListener("click", async () => {
      if (!window.confirm("Hapus ulasan ini? Tindakan ini tidak dapat dibatalkan.")) return;
      try {
        await api(detail.dataset.apiUrl, {
          method: "DELETE",
          headers: { "X-CSRFToken": csrf },
        });
        window.location.assign(detail.dataset.listUrl);
      } catch (error) {
        setStatus(status, error.message || "Gagal menghapus ulasan.", true);
      }
    });
    reload();
  }
})();
