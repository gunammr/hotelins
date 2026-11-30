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

  function starSvg(filled, sizePx) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "hi-star-svg");
    if (sizePx) {
      svg.style.width = `${sizePx}px`;
      svg.style.height = `${sizePx}px`;
    }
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

  const ASPECT_PATHS = {
    LOKASI: "M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z M15 11a3 3 0 11-6 0 3 3 0 016 0z",
    KEBERSIHAN: "M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z",
    PELAYANAN: "M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9",
    KAMAR_FASILITAS: "M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6",
    HARGA: "M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
    MAKANAN_MINUMAN: "M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z",
    FASILITAS_PENDUKUNG: "M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4",
  };

  function aspectSvg(code) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "hi-aspect-svg");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(ns, "path");
    path.setAttribute("stroke-linecap", "round");
    path.setAttribute("stroke-linejoin", "round");
    path.setAttribute("stroke-width", "1.75");
    path.setAttribute("d", ASPECT_PATHS[code] || "M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z");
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
    if (polarity === "POSITIF") return { item: "hi-absa-item hi-absa-item--pos", pill: "hi-pill hi-pill--pos", label: "Positif", iconColor: "#15803d" };
    if (polarity === "NEGATIF") return { item: "hi-absa-item hi-absa-item--neg", pill: "hi-pill hi-pill--neg", label: "Negatif", iconColor: "#dc2626" };
    if (polarity === "NETRAL") return { item: "hi-absa-item hi-absa-item--neu", pill: "hi-pill hi-pill--neu", label: "Netral", iconColor: "#d97706" };
    return { item: "hi-absa-item hi-absa-item--none", pill: "hi-pill hi-pill--none", label: "Tidak Disebut", iconColor: "#64748b" };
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
    const aspectsTableBody = document.getElementById("review-aspects");
    const modelVersion = document.getElementById("review-model-version");
    const heroAvatar = document.getElementById("review-hero-avatar");
    const heroGuest = document.getElementById("review-hero-guest");
    const heroDate = document.getElementById("review-hero-date");
    const heroStars = document.getElementById("review-hero-stars");
    const heroText = document.getElementById("review-hero-text");
    const absaSummary = document.getElementById("review-absa-summary");
    const mentionedWrap = document.getElementById("review-mentioned-wrap");
    const mentionedLabel = document.getElementById("review-mentioned-label");
    const mentionedGrid = document.getElementById("review-mentioned-grid");
    const notMentionedWrap = document.getElementById("review-not-mentioned-wrap");
    const notMentionedLabel = document.getElementById("review-not-mentioned-label");
    const notMentionedChips = document.getElementById("review-not-mentioned-chips");
    const complaintCard = document.getElementById("review-complaint-card");
    const complaintAspects = document.getElementById("review-complaint-aspects");
    const complaintQuote = document.getElementById("review-complaint-quote-text");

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

      if (heroAvatar) heroAvatar.textContent = avatarInitials(item.guest_name);
      if (heroGuest) heroGuest.textContent = item.guest_name || "Tamu Anonim";
      if (heroDate) heroDate.textContent = formatDate(item.reviewed_at || item.created_at);
      if (heroStars) {
        heroStars.replaceChildren();
        const starRow = document.createElement("span");
        starRow.className = "hi-stars-inline";
        starRow.setAttribute("aria-label", `${item.rating} bintang`);
        for (let i = 1; i <= 5; i += 1) starRow.append(starSvg(i <= Number(item.rating), 18));
        heroStars.append(starRow);
      }
      if (heroText) heroText.textContent = `"${item.text}"`;

      analysisStatus.textContent = `Status analisis: ${item.analysis_status}${item.analysis_error_code ? ` (${item.analysis_error_code})` : ""}`;
      analysisStatus.className = statusBadge(item.analysis_status).className;
      retry.disabled = item.analysis_status !== "failed";

      const allResults = item.analysis?.aspects || [];
      const mentioned = allResults.filter((r) => r.polarity !== "TIDAK_DISEBUT");
      const notMentioned = allResults.filter((r) => r.polarity === "TIDAK_DISEBUT");
      const negAspects = allResults.filter((r) => r.polarity === "NEGATIF");
      const posCount = allResults.filter((r) => r.polarity === "POSITIF").length;
      const neuCount = allResults.filter((r) => r.polarity === "NETRAL").length;
      const negCount = negAspects.length;

      if (absaSummary) {
        absaSummary.replaceChildren();
        const chips = [
          posCount > 0 ? { cls: "hi-pill hi-pill--pos", label: `${posCount} aspek positif` } : null,
          negCount > 0 ? { cls: "hi-pill hi-pill--neg", label: `${negCount} aspek negatif` } : null,
          neuCount > 0 ? { cls: "hi-pill hi-pill--neu", label: `${neuCount} aspek netral` } : null,
        ].filter(Boolean);
        if (!chips.length) {
          chips.push({ cls: "hi-pill hi-pill--none", label: allResults.length ? "Tidak ada aspek terdeteksi" : "Menunggu analisis" });
        }
        for (const c of chips) {
          const pill = document.createElement("span");
          pill.className = c.cls;
          pill.textContent = c.label;
          absaSummary.append(pill);
        }
      }

      modelVersion.textContent = item.analysis ? `Model: ${item.analysis.model_version}` : "Hasil terkini belum tersedia.";

      if (mentionedWrap && mentionedGrid && mentionedLabel) {
        mentionedGrid.replaceChildren();
        if (mentioned.length) {
          mentionedWrap.hidden = false;
          mentionedLabel.textContent = `Aspek yang Disebutkan (${mentioned.length})`;
          for (const res of mentioned) {
            const cfg = polarityClasses(res.polarity);
            const card = document.createElement("div");
            card.className = cfg.item;
            const left = document.createElement("div");
            left.className = "d-flex align-items-center gap-2";
            const ic = aspectSvg(res.aspect);
            ic.style.color = cfg.iconColor;
            const nm = document.createElement("span");
            nm.className = "hi-absa-aspect";
            nm.textContent = aspectLabel(res.aspect);
            left.append(ic, nm);
            const pill = document.createElement("span");
            pill.className = cfg.pill;
            pill.textContent = cfg.label;
            card.append(left, pill);
            mentionedGrid.append(card);
          }
        } else {
          mentionedWrap.hidden = true;
        }
      }

      if (notMentionedWrap && notMentionedChips && notMentionedLabel) {
        notMentionedChips.replaceChildren();
        if (notMentioned.length) {
          notMentionedWrap.hidden = false;
          notMentionedLabel.textContent = `Tidak Disebutkan (${notMentioned.length})`;
          for (const res of notMentioned) {
            const chip = document.createElement("div");
            chip.className = "hi-absa-chip";
            const ic = aspectSvg(res.aspect);
            const nm = document.createElement("span");
            nm.textContent = aspectLabel(res.aspect);
            const pill = document.createElement("span");
            pill.className = "hi-pill hi-pill--none";
            pill.textContent = "Tidak Disebut";
            chip.append(ic, nm, pill);
            notMentionedChips.append(chip);
          }
        } else {
          notMentionedWrap.hidden = true;
        }
      }

      aspectsTableBody.replaceChildren();
      if (!allResults.length) {
        const emptyRow = aspectsTableBody.insertRow();
        const emptyCell = emptyRow.insertCell();
        emptyCell.colSpan = 3;
        emptyCell.className = "text-center text-secondary py-4";
        emptyCell.textContent = "Hasil tujuh aspek belum tersedia.";
      } else {
        for (const result of allResults) {
          const cfg = polarityClasses(result.polarity);
          const row = aspectsTableBody.insertRow();

          const aspectCell = row.insertCell();
          const wrap = document.createElement("div");
          wrap.className = "d-flex align-items-center gap-2";
          const ic = aspectSvg(result.aspect);
          ic.style.color = cfg.iconColor;
          const name = document.createElement("span");
          name.className = "fw-medium";
          name.textContent = aspectLabel(result.aspect);
          wrap.append(ic, name);
          aspectCell.append(wrap);

          const sentCell = row.insertCell();
          const badge = document.createElement("span");
          badge.className = cfg.pill;
          badge.textContent = cfg.label;
          sentCell.append(badge);

          const statusCell = row.insertCell();
          statusCell.className = result.polarity === "TIDAK_DISEBUT" ? "small text-muted" : "small text-secondary";
          statusCell.textContent =
            result.polarity === "TIDAK_DISEBUT"
              ? "Tidak ada penyebutan dalam ulasan"
              : "Terdeteksi dalam teks ulasan";
        }
      }

      if (complaintCard && complaintAspects && complaintQuote) {
        if (negAspects.length) {
          complaintCard.hidden = false;
          complaintAspects.textContent = negAspects.map((a) => aspectLabel(a.aspect)).join(", ");
          complaintQuote.textContent = `"${item.text}"`;
        } else {
          complaintCard.hidden = true;
        }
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
