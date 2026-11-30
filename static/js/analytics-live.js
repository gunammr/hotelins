(function () {
  "use strict";

  const root = document.getElementById("hi-dashboard-root") || document.getElementById("analytics-page");
  if (!root) return;
  const form = document.getElementById("analytics-filters");
  const status = document.getElementById("analytics-status");
  const model = document.getElementById("analytics-model");
  const content = document.getElementById("analytics-content");

  const ASPECT_ICONS = {
    LOKASI: "📍",
    KEBERSIHAN: "✨",
    PELAYANAN: "🛎️",
    KAMAR_FASILITAS: "🛏️",
    HARGA: "💰",
    MAKANAN_MINUMAN: "🍽️",
    FASILITAS_PENDUKUNG: "🏊",
  };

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

  function notice(message, isError) {
    status.textContent = message;
    status.classList.toggle("text-danger", Boolean(isError));
    status.setAttribute("role", isError ? "alert" : "status");
  }

  function queryFromForm() {
    const query = new URLSearchParams();
    for (const [key, value] of new FormData(form)) {
      if (String(value).trim()) query.set(key, String(value).trim());
    }
    return query;
  }

  async function get(url, query) {
    const response = await fetch(`${url}?${query}`, { credentials: "same-origin" });
    const body = await response.json();
    if (!response.ok) {
      const issue = body.error || {};
      const fields = Object.values(issue.fields || {}).flat().join(" ");
      throw new Error([issue.message || "Gagal memuat data.", fields].filter(Boolean).join(" "));
    }
    return body;
  }

  function number(value) {
    return value === null || value === undefined ? "—" : Number(value).toLocaleString("id-ID");
  }

  function percent(value) {
    return value === null || value === undefined ? "—" : `${String(Math.round(Number(value) * 10) / 10).replace(".", ",")}%`;
  }

  function cardNotice(text) {
    const box = document.createElement("div");
    box.className = "hi-card py-3 px-4";
    const p = document.createElement("p");
    p.className = "mb-0 small text-secondary";
    p.textContent = text;
    box.append(p);
    content.append(box);
  }

  function kpiGrid(cls, items) {
    const grid = document.createElement("div");
    grid.className = cls;
    for (const item of items) {
      const card = document.createElement("div");
      card.className = "hi-kpi-card";
      if (item.icon) {
        const top = document.createElement("div");
        top.className = "hi-kpi-top";
        const ic = document.createElement("span");
        ic.className = "hi-kpi-icon";
        ic.textContent = item.icon;
        top.append(ic);
        card.append(top);
      }
      const val = document.createElement("div");
      val.className = item.smallVal ? "hi-kpi-val hi-kpi-val--sm" : "hi-kpi-val";
      if (item.color) val.style.color = item.color;
      val.textContent = item.val;
      const lbl = document.createElement("div");
      lbl.className = "hi-kpi-label";
      lbl.textContent = item.label;
      const sub = document.createElement("div");
      sub.className = "hi-kpi-meta";
      sub.textContent = item.sub || "";
      card.append(val, lbl, sub);
      if (item.barPct !== undefined && item.barPct !== null) {
        const bar = document.createElement("div");
        bar.className = "hi-progress-thin";
        const fill = document.createElement("span");
        fill.style.width = `${Math.max(0, Math.min(100, Number(item.barPct)))}%`;
        fill.style.background = item.color || "#0f2044";
        bar.append(fill);
        card.append(bar);
      }
      grid.append(card);
    }
    content.append(grid);
  }

  function figmaTable(title, subtitle, headers, rows) {
    const card = document.createElement("div");
    card.className = "hi-table-card";

    const headBox = document.createElement("div");
    headBox.className = "hi-card-header";
    const left = document.createElement("div");
    const heading = document.createElement("h2");
    heading.className = "hi-card-title";
    heading.textContent = title;
    left.append(heading);
    if (subtitle) {
      const sub = document.createElement("p");
      sub.className = "hi-card-sub";
      sub.textContent = subtitle;
      left.append(sub);
    }
    headBox.append(left);
    card.append(headBox);

    const container = document.createElement("div");
    container.className = "table-responsive";
    const element = document.createElement("table");
    element.className = "hi-figma-table";
    const head = element.createTHead().insertRow();
    for (const label of headers) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = label;
      head.append(cell);
    }
    const body = element.createTBody();
    if (!rows.length) {
      const emptyRow = body.insertRow();
      const emptyCell = emptyRow.insertCell();
      emptyCell.colSpan = headers.length;
      emptyCell.className = "text-center text-secondary py-4";
      emptyCell.textContent = "Belum ada data untuk filter ini.";
    } else {
      for (const row of rows) {
        const line = body.insertRow();
        for (const value of row) {
          const td = line.insertCell();
          if (value instanceof Node) {
            td.append(value);
          } else {
            td.textContent = String(value ?? "—");
          }
        }
      }
    }
    container.append(element);
    card.append(container);
    content.append(card);
  }

  function aspectCardsSection(aspects) {
    const panel = document.createElement("div");
    panel.className = "hi-card";
    const h = document.createElement("h2");
    h.className = "hi-card-title";
    h.textContent = "Detail Setiap Aspek";
    const sub = document.createElement("p");
    sub.className = "hi-card-sub";
    sub.textContent = "Proporsi positif, netral, dan negatif pada penyebutan tujuh aspek ABSA";
    panel.append(h, sub);

    const grid = document.createElement("div");
    grid.className = "hi-aspect-grid";
    for (const row of aspects) {
      const card = document.createElement("div");
      card.className = "hi-aspect-card";

      const top = document.createElement("div");
      top.className = "hi-aspect-card-top";
      const ic = document.createElement("span");
      ic.style.fontSize = "1.25rem";
      ic.textContent = ASPECT_ICONS[row.aspect] || "📌";
      const badge = document.createElement("span");
      badge.className = "hi-pill hi-pill--navy";
      badge.textContent = number(row.mentioned);
      top.append(ic, badge);

      const title = document.createElement("div");
      title.className = "hi-aspect-card-name";
      title.textContent = aspectLabel(row.aspect);

      const bar = document.createElement("div");
      bar.className = "hi-aspect-stacked-bar";
      const pPos = Number(row.positive_pct || 0);
      const pNeu = Number(row.neutral_pct || 0);
      const pNeg = Number(row.negative_pct || 0);
      for (const [w, bg] of [[pPos, "#22c55e"], [pNeu, "#f59e0b"], [pNeg, "#ef4444"]]) {
        const seg = document.createElement("div");
        seg.style.width = `${w}%`;
        seg.style.backgroundColor = bg;
        bar.append(seg);
      }

      const stats = document.createElement("div");
      stats.className = "hi-aspect-card-stats";
      const sPos = document.createElement("span");
      sPos.style.color = "#15803d";
      sPos.textContent = row.positive_pct === null || row.positive_pct === undefined ? "—" : `+${percent(row.positive_pct)}`;
      const sNeu = document.createElement("span");
      sNeu.style.color = "#d97706";
      sNeu.textContent = percent(row.neutral_pct);
      const sNeg = document.createElement("span");
      sNeg.style.color = "#dc2626";
      sNeg.textContent = row.negative_pct === null || row.negative_pct === undefined ? "—" : `-${percent(row.negative_pct)}`;
      stats.append(sPos, sNeu, sNeg);

      card.append(top, title, bar, stats);
      grid.append(card);
    }
    panel.append(grid);
    content.append(panel);
  }

  async function load() {
    const query = queryFromForm();
    notice("Memuat data…");
    if (content) content.replaceChildren();
    try {
      if (root.id === "hi-dashboard-root") {
        const requests = [
          get(root.dataset.summaryUrl, query),
          get(root.dataset.aspectsUrl, query),
        ];
        if (root.dataset.trendsUrl) requests.push(get(root.dataset.trendsUrl, query));
        if (root.dataset.reviewsUrl) requests.push(get(root.dataset.reviewsUrl, query));
        const results = await Promise.all(requests);
        const summary = results[0];
        const aspects = results[1];
        const trends = root.dataset.trendsUrl ? results[2].data : null;
        const reviews = root.dataset.reviewsUrl ? results[root.dataset.trendsUrl ? 3 : 2] : null;
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        window.HotelinsCharts.mountDashboard(root, summary.data, aspects.data, trends, reviews);
        notice(summary.data.total_reviews ? "Ringkasan ulasan terkini." : "Belum ada ulasan untuk filter ini.");
        return;
      }

      if (root.dataset.kind === "sentiment") {
        const [summary, trends, byRating] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.trendsUrl, query),
          get(root.dataset.byRatingUrl, query),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        const data = summary.data;

        kpiGrid("hi-kpi-3", [
          {
            label: "Penyebutan Positif",
            val: percent(data.polarity_percentages.POSITIF),
            sub: `${number(data.polarity_counts.POSITIF)} penyebutan aspek`,
            color: "#15803d",
            barPct: data.polarity_percentages.POSITIF || 0,
          },
          {
            label: "Penyebutan Netral",
            val: percent(data.polarity_percentages.NETRAL),
            sub: `${number(data.polarity_counts.NETRAL)} penyebutan aspek`,
            color: "#d97706",
            barPct: data.polarity_percentages.NETRAL || 0,
          },
          {
            label: "Penyebutan Negatif",
            val: percent(data.polarity_percentages.NEGATIF),
            sub: `${number(data.polarity_counts.NEGATIF)} penyebutan aspek`,
            color: "#dc2626",
            barPct: data.polarity_percentages.NEGATIF || 0,
          },
        ]);

        // Wajib mempertahankan format 'Pending X, gagal Y' agar pemeriksaan job gagal terbaca
        cardNotice(
          `Ulasan ${number(data.total_reviews)}; dianalisis ${number(data.analyzed_reviews)} (${percent(data.coverage_pct)}). Pending ${number(data.analysis_counts.pending)}, gagal ${number(data.analysis_counts.failed)}.`
        );

        figmaTable(
          "Tren bulanan",
          `Ulasan tanpa tanggal: ${number(trends.data.unknown_date_count)}`,
          ["Bulan", "Ulasan dianalisis", "Positif", "Negatif", "Netral"],
          trends.data.months.map((row) => [
            row.month,
            number(row.analyzed_reviews),
            percent(row.polarity_percentages.POSITIF),
            percent(row.polarity_percentages.NEGATIF),
            percent(row.polarity_percentages.NETRAL),
          ])
        );

        figmaTable(
          "Sentimen menurut rating",
          "Komposisi penyebutan aspek per bintang",
          ["Rating", "Ulasan", "Dianalisis", "Positif", "Negatif", "Netral"],
          byRating.data.map((row) => [
            `${row.rating} ★`,
            number(row.review_count),
            number(row.analyzed_reviews),
            number(row.polarity_counts.POSITIF),
            number(row.polarity_counts.NEGATIF),
            number(row.polarity_counts.NETRAL),
          ])
        );
      } else if (root.dataset.kind === "aspects") {
        const [summary, aspects] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.aspectsUrl, query),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        const rows = aspects.data || [];
        const sortedByMention = [...rows].sort((a, b) => (b.mentioned || 0) - (a.mentioned || 0));
        const topAspect = sortedByMention[0];
        const sortedByPos = [...rows].sort((a, b) => (b.positive_pct || 0) - (a.positive_pct || 0));
        const topPos = sortedByPos[0];
        const sortedByNeg = [...rows].sort((a, b) => (b.negative_pct || 0) - (a.negative_pct || 0));
        const topNeg = sortedByNeg[0];

        kpiGrid("hi-kpi-4", [
          { icon: "🎯", label: "Total Aspek", val: String(rows.length), sub: "Aspek kanonik ABSA" },
          {
            icon: "🏆",
            label: "Aspek Terbanyak",
            val: topAspect ? aspectLabel(topAspect.aspect) : "—",
            sub: topAspect ? `${number(topAspect.mentioned)} penyebutan` : "",
            smallVal: true,
          },
          {
            icon: "✅",
            label: "Positif Tertinggi",
            val: topPos ? aspectLabel(topPos.aspect) : "—",
            sub: topPos ? `${percent(topPos.positive_pct)} positif` : "",
            smallVal: true,
            color: "#15803d",
          },
          {
            icon: "⚠️",
            label: "Negatif Tertinggi",
            val: topNeg ? aspectLabel(topNeg.aspect) : "—",
            sub: topNeg ? `${percent(topNeg.negative_pct)} negatif` : "",
            smallVal: true,
            color: "#dc2626",
          },
        ]);

        cardNotice(
          `Ulasan dianalisis ${number(summary.data.analyzed_reviews)} dari ${number(summary.data.total_reviews)}. Tidak disebut terpisah dari netral.`
        );

        aspectCardsSection(rows);

        figmaTable(
          "Rincian tujuh aspek",
          "Jumlah absolut penyebutan dan TIDAK_DISEBUT per aspek",
          ["Aspek", "Disebut", "Positif", "Negatif", "Netral", "Tidak disebut", "% disebut"],
          rows.map((row) => [
            aspectLabel(row.aspect),
            number(row.mentioned),
            number(row.positive),
            number(row.negative),
            number(row.neutral),
            number(row.not_mentioned),
            percent(row.mention_rate_pct),
          ])
        );
      } else if (root.dataset.kind === "complaints") {
        const complaintQuery = new URLSearchParams(query);
        complaintQuery.set("complaint", "true");
        const [summary, reviews] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.reviewsUrl, complaintQuery),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;

        const alert = document.createElement("div");
        alert.className = "hi-alert-complaint";
        const alertIcon = document.createElement("span");
        alertIcon.textContent = "⚠️";
        const alertCopy = document.createElement("div");
        const alertTitle = document.createElement("p");
        alertTitle.className = "hi-alert-complaint-title";
        alertTitle.textContent = `Ditemukan ${number(summary.data.complaint_reviews)} ulasan berindikasi keluhan (${percent(summary.data.complaint_rate_pct)} dari ulasan dianalisis)`;
        const alertSub = document.createElement("p");
        alertSub.className = "hi-alert-complaint-sub";
        alertSub.textContent = `Prioritas rating 1–2 bintang: ${number(summary.data.urgent_reviews)} ulasan perlu ditinjau segera.`;
        alertCopy.append(alertTitle, alertSub);
        alert.append(alertIcon, alertCopy);
        content.append(alert);

        kpiGrid("hi-kpi-3", [
          {
            label: "Total Indikasi Keluhan",
            val: number(summary.data.complaint_reviews),
            sub: `dari ${number(summary.data.analyzed_reviews)} dianalisis`,
            color: "#dc2626",
          },
          {
            label: "Tingkat Keluhan",
            val: percent(summary.data.complaint_rate_pct),
            sub: "persentase ulasan dengan aspek negatif",
            color: "#d97706",
          },
          {
            label: "Prioritas Mendesak (1–2★)",
            val: number(summary.data.urgent_reviews),
            sub: "ulasan berating rendah",
            color: "#7c3aed",
          },
        ]);

        const listUrl = root.dataset.reviewListUrl || "/dashboard/reviews/";
        figmaTable(
          "Daftar ulasan berindikasi keluhan",
          `Total hasil filter keluhan: ${number(reviews.meta.total)}`,
          ["Tanggal", "Rating", "Tamu", "Ulasan", "Aksi"],
          reviews.data.map((row) => {
            const link = document.createElement("a");
            link.className = "hi-btn-outline-navy";
            link.href = `${listUrl}${row.id}/`;
            link.textContent = "Detail";
            return [
              row.reviewed_at ? row.reviewed_at.slice(0, 10) : "—",
              `${row.rating} ★`,
              row.guest_name,
              row.text,
              link,
            ];
          })
        );
      }
      notice("Data analitik terkini dimuat.");
    } catch (error) {
      notice(error.message || "Gagal memuat analitik.", true);
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    load();
  });
  load();
})();
