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

  function avatarInitials(name) {
    const text = String(name || "TA").trim();
    const parts = text.split(/\s+/);
    if (parts.length >= 2) return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase();
    return text.slice(0, 2).toUpperCase();
  }

  function starSvg(filled) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "hi-star-svg");
    svg.setAttribute("viewBox", "0 0 20 20");
    svg.setAttribute("fill", filled ? "#c9a96e" : "#e5e7eb");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(ns, "path");
    path.setAttribute(
      "d",
      "M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z"
    );
    svg.append(path);
    return svg;
  }

  function statusBadge(status) {
    const span = document.createElement("span");
    const map = {
      done: { cls: "hi-pill hi-pill--pos", label: "done" },
      pending: { cls: "hi-pill hi-pill--pending", label: "pending" },
      processing: { cls: "hi-pill hi-pill--processing", label: "processing" },
      failed: { cls: "hi-pill hi-pill--neg", label: "failed" },
      stale: { cls: "hi-pill hi-pill--neu", label: "stale" },
    };
    const cfg = map[status] || { cls: "hi-pill hi-pill--none", label: String(status || "—") };
    span.className = cfg.cls;
    span.textContent = cfg.label;
    return span;
  }

  const ASPECT_LABELS = {
    LOKASI: "Lokasi",
    KEBERSIHAN: "Kebersihan",
    PELAYANAN: "Pelayanan",
    KAMAR_FASILITAS: "Kamar & Fasilitas",
    HARGA: "Harga",
    MAKANAN_MINUMAN: "Makanan & Minuman",
    FASILITAS_PENDUKUNG: "Fasilitas Pendukung",
  };

  function aspectLabel(code) {
    return ASPECT_LABELS[code] || String(code || "").replaceAll("_", " ");
  }

  function polarityClasses(polarity) {
    if (polarity === "POSITIF") return { item: "hi-absa-item hi-absa-item--pos", pill: "hi-pill hi-pill--pos", label: "Positif" };
    if (polarity === "NEGATIF") return { item: "hi-absa-item hi-absa-item--neg", pill: "hi-pill hi-pill--neg", label: "Negatif" };
    if (polarity === "NETRAL") return { item: "hi-absa-item hi-absa-item--neu", pill: "hi-pill hi-pill--neu", label: "Netral" };
    return { item: "hi-absa-item hi-absa-item--none", pill: "hi-pill hi-pill--none", label: "Tidak Disebut" };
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

          const guestCell = row.insertCell();
          const wrap = document.createElement("div");
          wrap.className = "hi-guest-cell";
          const av = document.createElement("span");
          av.className = "hi-guest-avatar";
          av.textContent = avatarInitials(item.guest_name);
          const nm = document.createElement("span");
          nm.className = "fw-medium";
          nm.textContent = item.guest_name;
          wrap.append(av, nm);
          guestCell.append(wrap);

          const ratingCell = row.insertCell();
          const stars = document.createElement("span");
          stars.className = "hi-stars-inline";
          stars.setAttribute("aria-label", `${item.rating} bintang`);
          for (let i = 1; i <= 5; i += 1) stars.append(starSvg(i <= Number(item.rating)));
          ratingCell.append(stars);

          const textCell = row.insertCell();
          textCell.style.maxWidth = "260px";
          const excerpt = document.createElement("div");
          excerpt.className = "text-secondary";
          excerpt.textContent = item.text.length > 120 ? `${item.text.slice(0, 120)}…` : item.text;
          textCell.append(excerpt);

          row.insertCell().append(statusBadge(item.analysis_status));

          const dateCell = row.insertCell();
          dateCell.className = "text-nowrap text-secondary";
          dateCell.textContent = formatDate(item.reviewed_at || item.created_at);

          const link = document.createElement("a");
          link.className = "hi-btn-outline-navy";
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
      analysisStatus.className = statusBadge(item.analysis_status).className;
      retry.disabled = item.analysis_status !== "failed";
      aspects.replaceChildren();
      modelVersion.textContent = item.analysis ? `Model: ${item.analysis.model_version}` : "Hasil terkini belum tersedia.";
      for (const result of item.analysis?.aspects || []) {
        const cfg = polarityClasses(result.polarity);
        const entry = document.createElement("li");
        entry.className = cfg.item;
        const name = document.createElement("span");
        name.className = "hi-absa-aspect";
        name.textContent = aspectLabel(result.aspect);
        const badge = document.createElement("span");
        badge.className = cfg.pill;
        badge.textContent = cfg.label;
        entry.append(name, badge);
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
