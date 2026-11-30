(function () {
  "use strict";

  const root = document.getElementById("hi-dashboard-root") || document.getElementById("analytics-page");
  if (!root) return;
  const form = document.getElementById("analytics-filters");
  const status = document.getElementById("analytics-status");
  const model = document.getElementById("analytics-model");
  const content = document.getElementById("analytics-content");

  const NAVY = "#0f2044";
  const GOLD = "#c9a96e";
  const POS = "#22c55e";
  const NEU = "#f59e0b";
  const NEG = "#ef4444";

  let activeCharts = [];

  function clearCharts() {
    for (const c of activeCharts) {
      if (c && typeof c.destroy === "function") c.destroy();
    }
    activeCharts = [];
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

  const SVG_PATHS = {
    LOKASI: "M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z M15 11a3 3 0 11-6 0 3 3 0 016 0z",
    KEBERSIHAN: "M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z",
    PELAYANAN: "M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9",
    KAMAR_FASILITAS: "M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6",
    HARGA: "M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
    MAKANAN_MINUMAN: "M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z",
    FASILITAS_PENDUKUNG: "M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4",
    TARGET: "M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z",
    TROPHY: "M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z",
    CHECK: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
    ALERT: "M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z",
    STAR: "M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z",
    TREND: "M13 7h8m0 0v8m0-8l-8 8-4-4-6 6",
    SEARCH: "M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z",
  };

  function svgEl(key, cls) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", cls || "hi-aspect-svg");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(ns, "path");
    path.setAttribute("stroke-linecap", "round");
    path.setAttribute("stroke-linejoin", "round");
    path.setAttribute("stroke-width", "1.8");
    path.setAttribute("d", SVG_PATHS[key] || SVG_PATHS.TARGET);
    svg.append(path);
    return svg;
  }

  function svgStar(filled) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "hi-star-svg");
    svg.setAttribute("viewBox", "0 0 20 20");
    svg.setAttribute("fill", filled ? GOLD : "#e5e7eb");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(ns, "path");
    path.setAttribute(
      "d",
      "M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z"
    );
    svg.append(path);
    return svg;
  }

  function iconBox(svgKey, variant) {
    const box = document.createElement("span");
    box.className = `hi-kpi-svg-box hi-kpi-svg-box--${variant || "navy"}`;
    box.setAttribute("aria-hidden", "true");
    box.append(svgEl(svgKey, "hi-kpi-svg"));
    return box;
  }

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
    return value === null || value === undefined
      ? "—"
      : `${String(Math.round(Number(value) * 10) / 10).replace(".", ",")}%`;
  }

  function avatarInitials(name) {
    const text = String(name || "TA").trim();
    const parts = text.split(/\s+/);
    if (parts.length >= 2) return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase();
    return text.slice(0, 2).toUpperCase();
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

  function makeCardShell(title, subtitle) {
    const card = document.createElement("div");
    card.className = "hi-card";
    const h = document.createElement("h3");
    h.className = "hi-card-title";
    h.textContent = title;
    card.append(h);
    if (subtitle) {
      const sub = document.createElement("p");
      sub.className = "hi-card-sub";
      sub.textContent = subtitle;
      card.append(sub);
    }
    return card;
  }

  function chartCard(title, subtitle, heightPx) {
    const card = makeCardShell(title, subtitle);
    const wrap = document.createElement("div");
    wrap.className = "hi-chart-wrap";
    if (heightPx) wrap.style.height = `${heightPx}px`;
    const canvas = document.createElement("canvas");
    wrap.append(canvas);
    card.append(wrap);
    return { card, canvas };
  }

  function kpiGrid(cls, items) {
    const grid = document.createElement("div");
    grid.className = cls;
    for (const item of items) {
      const card = document.createElement("div");
      card.className = "hi-kpi-card";
      if (item.svgKey) {
        const top = document.createElement("div");
        top.className = "hi-kpi-top";
        top.append(iconBox(item.svgKey, item.variant || "navy"));
        if (item.topRight) top.append(item.topRight);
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
        fill.style.background = item.color || NAVY;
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
          if (value instanceof Node) td.append(value);
          else td.textContent = String(value ?? "—");
        }
      }
    }
    container.append(element);
    card.append(container);
    content.append(card);
  }

  function stackedMiniBar(posPct, neuPct, negPct) {
    const bar = document.createElement("div");
    bar.className = "hi-aspect-stacked-bar";
    for (const [w, bg] of [
      [Number(posPct || 0), POS],
      [Number(neuPct || 0), NEU],
      [Number(negPct || 0), NEG],
    ]) {
      const seg = document.createElement("div");
      seg.style.width = `${w}%`;
      seg.style.backgroundColor = bg;
      bar.append(seg);
    }
    return bar;
  }

  /* =========================================================================
     SENTIMENT ANALYSIS PAGE (Figma SentimentAnalysis.tsx)
     ========================================================================= */
  function renderSentimentPage(summary, trends, byRating) {
    const data = summary.data;
    const pcts = data.polarity_percentages || {};
    const counts = data.polarity_counts || {};

    // 1. 3 Summary KPI cards with colored SVG badge + progress bar
    kpiGrid("hi-kpi-3", [
      {
        svgKey: "CHECK",
        variant: "pos",
        label: "Penyebutan Positif",
        val: percent(pcts.POSITIF),
        sub: `${number(counts.POSITIF)} penyebutan aspek`,
        color: "#15803d",
        barPct: pcts.POSITIF || 0,
      },
      {
        svgKey: "TREND",
        variant: "neu",
        label: "Penyebutan Netral",
        val: percent(pcts.NETRAL),
        sub: `${number(counts.NETRAL)} penyebutan aspek`,
        color: "#d97706",
        barPct: pcts.NETRAL || 0,
      },
      {
        svgKey: "ALERT",
        variant: "neg",
        label: "Penyebutan Negatif",
        val: percent(pcts.NEGATIF),
        sub: `${number(counts.NEGATIF)} penyebutan aspek`,
        color: "#dc2626",
        barPct: pcts.NEGATIF || 0,
      },
    ]);

    // Required contract note including 'Pending X, gagal Y'
    cardNotice(
      `Ulasan ${number(data.total_reviews)}; dianalisis ${number(data.analyzed_reviews)} (${percent(data.coverage_pct)}). Pending ${number(data.analysis_counts.pending)}, gagal ${number(data.analysis_counts.failed)}.`
    );

    // 2. Row 1: Overall Sentiment Donut + Sentiment by Rating Stacked Bar
    if (window.Chart) {
      const row1 = document.createElement("div");
      row1.className = "hi-grid-2";

      // Donut Card with side breakdown
      const donutCard = makeCardShell(
        "Distribusi Sentimen Keseluruhan",
        `Proporsi dari ${number(data.mention_count)} penyebutan aspek`
      );
      const donutLayout = document.createElement("div");
      donutLayout.className = "row g-3 align-items-center";
      const colCanvas = document.createElement("div");
      colCanvas.className = "col-12 col-sm-6";
      const wrapDonut = document.createElement("div");
      wrapDonut.className = "hi-chart-wrap hi-chart-wrap--donut";
      const cDonut = document.createElement("canvas");
      wrapDonut.append(cDonut);
      colCanvas.append(wrapDonut);

      const colBreakdown = document.createElement("div");
      colBreakdown.className = "col-12 col-sm-6 d-flex flex-column gap-3";
      for (const s of [
        { name: "Positif", pct: pcts.POSITIF || 0, count: counts.POSITIF || 0, color: POS },
        { name: "Netral", pct: pcts.NETRAL || 0, count: counts.NETRAL || 0, color: NEU },
        { name: "Negatif", pct: pcts.NEGATIF || 0, count: counts.NEGATIF || 0, color: NEG },
      ]) {
        const blk = document.createElement("div");
        const top = document.createElement("div");
        top.className = "d-flex justify-content-between small mb-1";
        const left = document.createElement("span");
        left.className = "d-inline-flex align-items-center gap-2";
        const dot = document.createElement("span");
        dot.className = "hi-donut-dot";
        dot.style.background = s.color;
        left.append(dot, s.name);
        const right = document.createElement("strong");
        right.style.color = s.color;
        right.textContent = percent(s.pct);
        top.append(left, right);
        const track = document.createElement("div");
        track.className = "hi-progress-thin mt-0";
        const fill = document.createElement("span");
        fill.style.width = `${s.pct}%`;
        fill.style.background = s.color;
        track.append(fill);
        const sub = document.createElement("div");
        sub.className = "text-secondary mt-1";
        sub.style.fontSize = "0.72rem";
        sub.textContent = `${number(s.count)} penyebutan`;
        blk.append(top, track, sub);
        colBreakdown.append(blk);
      }
      donutLayout.append(colCanvas, colBreakdown);
      donutCard.append(donutLayout);

      const hasVals = (pcts.POSITIF || 0) + (pcts.NETRAL || 0) + (pcts.NEGATIF || 0) > 0;
      activeCharts.push(
        new window.Chart(cDonut, {
          type: "doughnut",
          data: {
            labels: hasVals ? ["Positif", "Netral", "Negatif"] : ["Belum ada data"],
            datasets: [{
              data: hasVals ? [pcts.POSITIF || 0, pcts.NETRAL || 0, pcts.NEGATIF || 0] : [1],
              backgroundColor: hasVals ? [POS, NEU, NEG] : ["#e5e7eb"],
              borderWidth: 2,
              borderColor: "#ffffff",
            }],
          },
          options: { responsive: true, maintainAspectRatio: false, cutout: "62%", plugins: { legend: { display: false } } },
        })
      );

      // Stacked Vertical Bar by Rating
      const byRatingSorted = [...(byRating.data || [])].sort((a, b) => b.rating - a.rating);
      const { card: ratingSentCard, canvas: cRatingSent } = chartCard(
        "Sentimen Berdasarkan Rating",
        "Komposisi sentimen per kelompok bintang",
        215
      );
      activeCharts.push(
        new window.Chart(cRatingSent, {
          type: "bar",
          data: {
            labels: byRatingSorted.map((r) => `${r.rating} ★`),
            datasets: [
              { label: "Positif", data: byRatingSorted.map((r) => r.polarity_percentages?.POSITIF || 0), backgroundColor: POS, stack: "s" },
              { label: "Netral", data: byRatingSorted.map((r) => r.polarity_percentages?.NETRAL || 0), backgroundColor: NEU, stack: "s" },
              { label: "Negatif", data: byRatingSorted.map((r) => r.polarity_percentages?.NEGATIF || 0), backgroundColor: NEG, stack: "s", borderRadius: 4 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: true, position: "bottom", labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } } },
            scales: {
              x: { stacked: true, grid: { display: false } },
              y: { stacked: true, max: 100, grid: { display: false }, ticks: { callback: (v) => `${v}%` } },
            },
          },
        })
      );

      row1.append(donutCard, ratingSentCard);
      content.append(row1);

      // 3. Row 2: Monthly Trend Line + Positive vs Negative Grouped Bar
      const months = trends.data?.months || [];
      const row2 = document.createElement("div");
      row2.className = "hi-grid-2";

      const { card: lineCard, canvas: cLine } = chartCard(
        "Tren Sentimen Bulanan",
        "Perubahan proporsi sentimen dari bulan ke bulan (%)",
        220
      );
      activeCharts.push(
        new window.Chart(cLine, {
          type: "line",
          data: {
            labels: months.map((m) => m.month),
            datasets: [
              { label: "Positif", data: months.map((m) => m.polarity_percentages.POSITIF || 0), borderColor: POS, backgroundColor: POS, borderWidth: 2.5, tension: 0.3, pointRadius: 3 },
              { label: "Netral", data: months.map((m) => m.polarity_percentages.NETRAL || 0), borderColor: NEU, backgroundColor: NEU, borderWidth: 2.5, tension: 0.3, pointRadius: 3 },
              { label: "Negatif", data: months.map((m) => m.polarity_percentages.NEGATIF || 0), borderColor: NEG, backgroundColor: NEG, borderWidth: 2.5, tension: 0.3, pointRadius: 3 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: true, position: "bottom", labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } } },
            scales: {
              x: { grid: { color: "#f1f5f9" } },
              y: { min: 0, max: 100, grid: { color: "#f1f5f9" }, ticks: { callback: (v) => `${v}%` } },
            },
          },
        })
      );

      const { card: grpCard, canvas: cGrp } = chartCard(
        "Perbandingan Penyebutan Positif vs Negatif per Bulan",
        "Jumlah penyebutan positif dan negatif absolut per bulan",
        220
      );
      activeCharts.push(
        new window.Chart(cGrp, {
          type: "bar",
          data: {
            labels: months.map((m) => m.month),
            datasets: [
              { label: "Positif", data: months.map((m) => m.polarity_counts.POSITIF || 0), backgroundColor: POS, borderRadius: 4 },
              { label: "Negatif", data: months.map((m) => m.polarity_counts.NEGATIF || 0), backgroundColor: NEG, borderRadius: 4 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: true, position: "bottom", labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } } },
            scales: {
              x: { grid: { display: false } },
              y: { grid: { color: "#f1f5f9" }, ticks: { precision: 0 } },
            },
          },
        })
      );

      row2.append(lineCard, grpCard);
      content.append(row2);
    }

    // 4. Distribusi Rating Tamu horizontal progress bars (Figma SentimentAnalysis.tsx bottom card)
    const ratingCard = makeCardShell("Distribusi Rating Tamu", "Jumlah ulasan per kategori bintang");
    const rList = document.createElement("div");
    rList.className = "hi-rating-bars";
    const totalRev = Number(data.total_reviews || 0);
    const rCounts = data.rating_counts || {};
    for (const stars of [5, 4, 3, 2, 1]) {
      const cnt = Number(rCounts[String(stars)] || 0);
      const pct = totalRev > 0 ? Math.round((cnt / totalRev) * 100) : 0;
      const row = document.createElement("div");
      row.className = "hi-rating-bar-row";
      const lbl = document.createElement("span");
      lbl.className = "small text-secondary text-end fw-medium";
      lbl.textContent = `${stars} ★`;
      const track = document.createElement("div");
      track.className = "hi-rating-bar-track";
      const fill = document.createElement("div");
      fill.className = "hi-rating-bar-fill";
      fill.style.width = `${pct}%`;
      fill.style.background = stars >= 4 ? GOLD : stars === 3 ? "#d97706" : NEG;
      if (pct > 10) fill.textContent = `${pct}%`;
      track.append(fill);
      const countEl = document.createElement("span");
      countEl.className = "small text-secondary";
      countEl.textContent = `${number(cnt)} ulasan`;
      row.append(lbl, track, countEl);
      rList.append(row);
    }
    ratingCard.append(rList);
    content.append(ratingCard);

    // 5. Detail Tables
    figmaTable(
      "Tren bulanan",
      `Ulasan tanpa tanggal: ${number(trends.data.unknown_date_count)}`,
      ["Bulan", "Ulasan dianalisis", "Positif", "Negatif", "Netral"],
      (trends.data.months || []).map((row) => [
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
      (byRating.data || []).map((row) => [
        `${row.rating} ★`,
        number(row.review_count),
        number(row.analyzed_reviews),
        number(row.polarity_counts.POSITIF),
        number(row.polarity_counts.NEGATIF),
        number(row.polarity_counts.NETRAL),
      ])
    );
  }

  /* =========================================================================
     ASPECT ANALYSIS PAGE (Figma AspectAnalysis.tsx)
     ========================================================================= */
  function renderAspectsPage(summary, aspectsResp) {
    const rows = aspectsResp.data || [];
    const sortedByMention = [...rows].sort((a, b) => (b.mentioned || 0) - (a.mentioned || 0));
    const topAspect = sortedByMention[0];
    const sortedByPos = [...rows].sort((a, b) => (b.positive_pct || 0) - (a.positive_pct || 0));
    const topPos = sortedByPos[0];
    const sortedByNeg = [...rows].sort((a, b) => (b.negative_pct || 0) - (a.negative_pct || 0));
    const topNeg = sortedByNeg[0];

    // 1. 4 KPI Cards with SVG icons (NO emojis!)
    kpiGrid("hi-kpi-4", [
      { svgKey: "TARGET", variant: "navy", label: "Total Aspek", val: String(rows.length), sub: "Aspek kanonik ABSA" },
      {
        svgKey: "TROPHY",
        variant: "gold",
        label: "Aspek Terbanyak",
        val: topAspect ? aspectLabel(topAspect.aspect) : "—",
        sub: topAspect ? `${number(topAspect.mentioned)} penyebutan` : "",
        smallVal: true,
      },
      {
        svgKey: "CHECK",
        variant: "pos",
        label: "Positif Tertinggi",
        val: topPos ? aspectLabel(topPos.aspect) : "—",
        sub: topPos ? `${percent(topPos.positive_pct)} positif` : "",
        smallVal: true,
        color: "#15803d",
      },
      {
        svgKey: "ALERT",
        variant: "neg",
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

    // 2. Interactive Sortable Aspect Cards + Expandable Detail Drawer
    const panel = document.createElement("div");
    panel.className = "hi-card";
    const hdr = document.createElement("div");
    hdr.className = "d-flex flex-wrap align-items-center justify-content-between gap-3 mb-4";
    const hdrLeft = document.createElement("div");
    const hTitle = document.createElement("h2");
    hTitle.className = "hi-card-title";
    hTitle.textContent = "Detail Setiap Aspek";
    const hSub = document.createElement("p");
    hSub.className = "hi-card-sub mb-0";
    hSub.textContent = "Klik kartu aspek untuk melihat rincian jumlah & persentase";
    hdrLeft.append(hTitle, hSub);

    const sortGroup = document.createElement("div");
    sortGroup.className = "hi-sort-group";
    const sortLbl = document.createElement("span");
    sortLbl.className = "small text-secondary me-1";
    sortLbl.textContent = "Urutkan:";
    sortGroup.append(sortLbl);

    let sortBy = "total";
    let selectedCode = null;
    const gridEl = document.createElement("div");
    gridEl.className = "hi-aspect-grid";
    const drawerEl = document.createElement("div");
    drawerEl.className = "hi-aspect-detail-drawer";
    drawerEl.hidden = true;

    const sortBtns = {};
    for (const [key, label] of [
      ["total", "Total"],
      ["positif", "Positif"],
      ["negatif", "Negatif"],
    ]) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `hi-sort-btn${key === sortBy ? " is-active" : ""}`;
      btn.textContent = label;
      btn.addEventListener("click", () => {
        sortBy = key;
        for (const [k, b] of Object.entries(sortBtns)) {
          b.classList.toggle("is-active", k === sortBy);
        }
        renderGrid();
      });
      sortBtns[key] = btn;
      sortGroup.append(btn);
    }

    hdr.append(hdrLeft, sortGroup);
    panel.append(hdr, gridEl, drawerEl);

    function renderDrawer() {
      const selected = rows.find((r) => r.aspect === selectedCode);
      if (!selected) {
        drawerEl.hidden = true;
        drawerEl.replaceChildren();
        return;
      }
      drawerEl.hidden = false;
      drawerEl.replaceChildren();

      const dHead = document.createElement("div");
      dHead.className = "d-flex align-items-center justify-content-between gap-2 mb-3";
      const dLeft = document.createElement("div");
      dLeft.className = "d-flex align-items-center gap-3";
      dLeft.append(iconBox(selected.aspect, "gold"));
      const dMeta = document.createElement("div");
      const dName = document.createElement("h4");
      dName.className = "hi-card-title mb-0";
      dName.textContent = aspectLabel(selected.aspect);
      const dSub = document.createElement("p");
      dSub.className = "small text-secondary mb-0";
      dSub.textContent = `Total ${number(selected.mentioned)} penyebutan (${percent(selected.mention_rate_pct)} dari ulasan dianalisis)`;
      dMeta.append(dName, dSub);
      dLeft.append(dMeta);
      const closeBtn = document.createElement("button");
      closeBtn.type = "button";
      closeBtn.className = "btn btn-sm btn-outline-secondary rounded-3";
      closeBtn.textContent = "Tutup";
      closeBtn.addEventListener("click", () => {
        selectedCode = null;
        renderGrid();
        renderDrawer();
      });
      dHead.append(dLeft, closeBtn);

      const boxes = document.createElement("div");
      boxes.className = "hi-aspect-detail-boxes";
      for (const b of [
        { lbl: "Positif", val: percent(selected.positive_pct), cnt: selected.positive, bg: "#dcfce7", color: "#166534" },
        { lbl: "Netral", val: percent(selected.neutral_pct), cnt: selected.neutral, bg: "#fef9c3", color: "#854d0e" },
        { lbl: "Negatif", val: percent(selected.negative_pct), cnt: selected.negative, bg: "#fee2e2", color: "#991b1b" },
        { lbl: "Tidak Disebut", val: number(selected.not_mentioned), cnt: null, bg: "#f1f5f9", color: "#475569" },
      ]) {
        const box = document.createElement("div");
        box.className = "hi-aspect-stat-box";
        box.style.background = b.bg;
        const v = document.createElement("div");
        v.className = "hi-aspect-stat-val";
        v.style.color = b.color;
        v.textContent = b.val;
        const l = document.createElement("div");
        l.className = "small fw-medium text-secondary";
        l.textContent = b.lbl;
        const c = document.createElement("div");
        c.className = "text-secondary";
        c.style.fontSize = "0.72rem";
        c.textContent = b.cnt !== null ? `${number(b.cnt)} penyebutan` : "terpisah dari netral";
        box.append(v, l, c);
        boxes.append(box);
      }

      drawerEl.append(dHead, boxes);
    }

    function renderGrid() {
      const sorted = [...rows].sort((a, b) => {
        if (sortBy === "positif") return (b.positive_pct || 0) - (a.positive_pct || 0);
        if (sortBy === "negatif") return (b.negative_pct || 0) - (a.negative_pct || 0);
        return (b.mentioned || 0) - (a.mentioned || 0);
      });
      gridEl.replaceChildren();
      for (const row of sorted) {
        const card = document.createElement("button");
        card.type = "button";
        card.className = `hi-aspect-card is-clickable${selectedCode === row.aspect ? " is-selected" : ""}`;
        card.addEventListener("click", () => {
          selectedCode = selectedCode === row.aspect ? null : row.aspect;
          renderGrid();
          renderDrawer();
        });

        const top = document.createElement("div");
        top.className = "hi-aspect-card-top";
        top.append(iconBox(row.aspect, "navy"));
        const badge = document.createElement("span");
        badge.className = "hi-pill hi-pill--navy";
        badge.textContent = number(row.mentioned);
        top.append(badge);

        const title = document.createElement("div");
        title.className = "hi-aspect-card-name";
        title.textContent = aspectLabel(row.aspect);

        const bar = stackedMiniBar(row.positive_pct, row.neutral_pct, row.negative_pct);

        const stats = document.createElement("div");
        stats.className = "hi-aspect-card-stats";
        const sPos = document.createElement("span");
        sPos.style.color = "#15803d";
        sPos.textContent = row.positive_pct === null ? "—" : `+${percent(row.positive_pct)}`;
        const sNeu = document.createElement("span");
        sNeu.style.color = "#d97706";
        sNeu.textContent = percent(row.neutral_pct);
        const sNeg = document.createElement("span");
        sNeg.style.color = "#dc2626";
        sNeg.textContent = row.negative_pct === null ? "—" : `-${percent(row.negative_pct)}`;
        stats.append(sPos, sNeu, sNeg);

        card.append(top, title, bar, stats);
        gridEl.append(card);
      }
    }

    renderGrid();
    content.append(panel);

    // 3. Charts Row (Bar total + Stacked % + Radar Chart)
    if (window.Chart) {
      const chartsRow = document.createElement("div");
      chartsRow.className = "hi-grid-2";

      const { card: barCard, canvas: cBar } = chartCard(
        "Jumlah Penyebutan per Aspek",
        "Total penyebutan aspek dalam seluruh ulasan",
        240
      );
      activeCharts.push(
        new window.Chart(cBar, {
          type: "bar",
          data: {
            labels: sortedByMention.map((r) => aspectLabel(r.aspect)),
            datasets: [{
              label: "Penyebutan",
              data: sortedByMention.map((r) => r.mentioned || 0),
              backgroundColor: [NAVY, "#1e3a6e", "#2d5299", "#3d6bc2", "#4e7cd1", "#6590dc", "#84a8e6"],
              borderRadius: 6,
              barThickness: 16,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: "y",
            plugins: { legend: { display: false } },
            scales: { x: { grid: { display: false }, ticks: { precision: 0 } }, y: { grid: { display: false } } },
          },
        })
      );

      const { card: stkCard, canvas: cStk } = chartCard(
        "Sentimen per Aspek (%)",
        "Perbandingan positif, netral, negatif per aspek",
        240
      );
      activeCharts.push(
        new window.Chart(cStk, {
          type: "bar",
          data: {
            labels: rows.map((r) => aspectLabel(r.aspect)),
            datasets: [
              { label: "Positif", data: rows.map((r) => r.positive_pct || 0), backgroundColor: POS, stack: "a", barThickness: 12 },
              { label: "Netral", data: rows.map((r) => r.neutral_pct || 0), backgroundColor: NEU, stack: "a", barThickness: 12 },
              { label: "Negatif", data: rows.map((r) => r.negative_pct || 0), backgroundColor: NEG, stack: "a", borderRadius: 4, barThickness: 12 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: "y",
            plugins: { legend: { display: true, position: "bottom", labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } } },
            scales: {
              x: { stacked: true, max: 100, grid: { display: false }, ticks: { callback: (v) => `${v}%` } },
              y: { stacked: true, grid: { display: false } },
            },
          },
        })
      );

      chartsRow.append(barCard, stkCard);
      content.append(chartsRow);

      // Radar Chart
      const { card: radarCard, canvas: cRadar } = chartCard(
        "Radar Sentimen per Aspek",
        "Perbandingan profil positif, netral, dan negatif tujuh aspek dalam bentuk radar",
        280
      );
      activeCharts.push(
        new window.Chart(cRadar, {
          type: "radar",
          data: {
            labels: rows.map((r) => aspectLabel(r.aspect)),
            datasets: [
              { label: "Positif", data: rows.map((r) => r.positive_pct || 0), borderColor: POS, backgroundColor: "rgba(34, 197, 94, 0.18)", borderWidth: 2 },
              { label: "Netral", data: rows.map((r) => r.neutral_pct || 0), borderColor: NEU, backgroundColor: "rgba(245, 158, 11, 0.14)", borderWidth: 2 },
              { label: "Negatif", data: rows.map((r) => r.negative_pct || 0), borderColor: NEG, backgroundColor: "rgba(239, 68, 68, 0.18)", borderWidth: 2 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: true, position: "bottom", labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } } },
            scales: { r: { beginAtZero: true, max: 100, ticks: { stepSize: 25, backdropColor: "transparent" } } },
          },
        })
      );
      content.append(radarCard);
    }

    // 4. Summary Table with inline distribution bar
    figmaTable(
      "Tabel Ringkasan Aspek",
      "Jumlah absolut penyebutan dan TIDAK_DISEBUT per aspek",
      ["Aspek", "Disebut", "Positif", "Netral", "Negatif", "Tidak disebut", "% disebut", "Distribusi"],
      rows.map((row) => {
        const labelWrap = document.createElement("div");
        labelWrap.className = "d-flex align-items-center gap-2";
        const ic = svgEl(row.aspect, "hi-aspect-svg");
        ic.style.color = NAVY;
        const nm = document.createElement("span");
        nm.className = "fw-medium";
        nm.textContent = aspectLabel(row.aspect);
        labelWrap.append(ic, nm);

        const distWrap = document.createElement("div");
        distWrap.style.width = "7rem";
        distWrap.append(stackedMiniBar(row.positive_pct, row.neutral_pct, row.negative_pct));

        return [
          labelWrap,
          number(row.mentioned),
          number(row.positive),
          number(row.neutral),
          number(row.negative),
          number(row.not_mentioned),
          percent(row.mention_rate_pct),
          distWrap,
        ];
      })
    );
  }

  /* =========================================================================
     COMPLAINTS PAGE (Figma Complaints.tsx)
     ========================================================================= */
  function renderComplaintsPage(summary, aspectsResp, reviewsResp) {
    const data = summary.data;
    const aspectRows = (aspectsResp ? aspectsResp.data : []) || [];
    const negRanked = [...aspectRows]
      .filter((r) => (r.negative || 0) > 0)
      .sort((a, b) => (b.negative || 0) - (a.negative || 0));
    const topComplaintAspect = negRanked[0];
    const totalNegMentions = negRanked.reduce((acc, r) => acc + (r.negative || 0), 0);

    // 1. Alert Banner
    const alert = document.createElement("div");
    alert.className = "hi-alert-complaint";
    alert.append(svgEl("ALERT", "hi-alert-svg"));
    const alertCopy = document.createElement("div");
    const alertTitle = document.createElement("p");
    alertTitle.className = "hi-alert-complaint-title";
    alertTitle.textContent = `Ditemukan ${number(data.complaint_reviews)} indikasi keluhan dari ${number(data.analyzed_reviews)} ulasan dianalisis (${percent(data.complaint_rate_pct)})`;
    const alertSub = document.createElement("p");
    alertSub.className = "hi-alert-complaint-sub";
    alertSub.textContent = `Prioritas rating 1–2 bintang: ${number(data.urgent_reviews)} ulasan memerlukan peninjauan dan tindak lanjut segera.`;
    alertCopy.append(alertTitle, alertSub);
    alert.append(alertCopy);
    content.append(alert);

    // 2. 4 KPI Cards (Figma Complaints.tsx)
    kpiGrid("hi-kpi-4", [
      {
        svgKey: "ALERT",
        variant: "neg",
        label: "Total Keluhan",
        val: number(data.complaint_reviews),
        sub: `dari ${number(data.analyzed_reviews)} dianalisis`,
        color: "#dc2626",
      },
      {
        svgKey: topComplaintAspect ? topComplaintAspect.aspect : "TARGET",
        variant: "neu",
        label: "Aspek Terbanyak",
        val: topComplaintAspect ? aspectLabel(topComplaintAspect.aspect) : "—",
        sub: topComplaintAspect ? `${number(topComplaintAspect.negative)} keluhan aspek` : "Belum ada keluhan",
        smallVal: true,
        color: "#d97706",
      },
      {
        svgKey: "STAR",
        variant: "navy",
        label: "Tingkat Keluhan",
        val: percent(data.complaint_rate_pct),
        sub: "dari ulasan dianalisis",
      },
      {
        svgKey: "TREND",
        variant: "purple",
        label: "Perlu Tindakan",
        val: number(data.urgent_reviews),
        sub: "rating ≤ 2 bintang",
        color: "#7c3aed",
      },
    ]);

    // 3. Ranked Horizontal Aspect Complaint Bars
    const rankCard = makeCardShell(
      "Aspek Paling Banyak Dikeluhkan",
      "Jumlah penyebutan negatif per aspek dari seluruh ulasan teranalisis"
    );
    if (!negRanked.length) {
      const p = document.createElement("p");
      p.className = "text-secondary small mb-0";
      p.textContent = "Belum ada aspek negatif terdeteksi pada filter ini.";
      rankCard.append(p);
    } else {
      const rankList = document.createElement("div");
      rankList.className = "hi-rank-list";
      negRanked.forEach((row, idx) => {
        const pct = totalNegMentions > 0 ? Math.round((row.negative / totalNegMentions) * 100) : 0;
        const item = document.createElement("div");
        item.className = "hi-rank-row";

        const num = document.createElement("span");
        num.className = "hi-rank-num";
        num.textContent = String(idx + 1);

        const lbl = document.createElement("div");
        lbl.className = "hi-rank-label";
        const ic = svgEl(row.aspect, "hi-aspect-svg");
        ic.style.color = idx === 0 ? "#dc2626" : "#6b7280";
        const nm = document.createElement("span");
        nm.className = "text-truncate";
        nm.textContent = aspectLabel(row.aspect);
        lbl.append(ic, nm);

        const track = document.createElement("div");
        track.className = "hi-rank-track";
        const fill = document.createElement("div");
        fill.className = "hi-rank-fill";
        fill.style.width = `${pct}%`;
        fill.style.background = idx === 0 ? "#dc2626" : idx === 1 ? "#ef4444" : "#fca5a5";
        if (pct > 15) fill.textContent = number(row.negative);
        track.append(fill);

        const cnt = document.createElement("span");
        cnt.className = "small fw-semibold text-dark text-end";
        cnt.textContent = number(row.negative);

        item.append(num, lbl, track, cnt);
        rankList.append(item);
      });
      rankCard.append(rankList);
    }
    content.append(rankCard);

    // 4. Complaint Feed Cards (Figma Complaints.tsx)
    const feedHeader = document.createElement("div");
    feedHeader.className = "d-flex align-items-center justify-content-between flex-wrap gap-2";
    const fTitle = document.createElement("h3");
    fTitle.className = "hi-card-title mb-0";
    fTitle.textContent = "Daftar Ulasan Berindikasi Keluhan";
    const fCount = document.createElement("span");
    fCount.className = "small text-secondary";
    fCount.textContent = `Total hasil filter keluhan: ${number(reviewsResp.meta.total)}`;
    feedHeader.append(fTitle, fCount);
    content.append(feedHeader);

    const feed = document.createElement("div");
    feed.className = "hi-complaint-feed";
    const listUrl = root.dataset.reviewListUrl || "/dashboard/reviews/";
    const items = reviewsResp.data || [];

    if (!items.length) {
      const empty = document.createElement("div");
      empty.className = "hi-card text-center py-5 text-secondary";
      const emptyIcon = svgEl("SEARCH", "hi-kpi-svg mb-2");
      emptyIcon.style.width = "2rem";
      emptyIcon.style.height = "2rem";
      const msg = document.createElement("p");
      msg.className = "mb-0 fw-medium";
      msg.textContent = "Tidak ada ulasan berindikasi keluhan yang sesuai filter.";
      empty.append(emptyIcon, msg);
      feed.append(empty);
    } else {
      for (const item of items) {
        const card = document.createElement("div");
        card.className = "hi-complaint-card";

        const negList = (item.analysis?.aspects || [])
          .filter((a) => a.polarity === "NEGATIF")
          .map((a) => aspectLabel(a.aspect));

        const head = document.createElement("div");
        head.className = "hi-complaint-card-head";
        head.append(svgEl("ALERT", "hi-aspect-svg"));
        const hText = document.createElement("span");
        hText.textContent = negList.length
          ? `Indikasi Keluhan — ${negList.join(", ")}`
          : "Indikasi Keluhan Terdeteksi";
        head.append(hText);

        const body = document.createElement("div");
        body.className = "hi-complaint-card-body";

        const topRow = document.createElement("div");
        topRow.className = "d-flex align-items-start gap-3 mb-3";
        const av = document.createElement("span");
        av.className = "hi-guest-avatar";
        av.style.width = "2.5rem";
        av.style.height = "2.5rem";
        av.textContent = avatarInitials(item.guest_name);

        const info = document.createElement("div");
        info.className = "flex-grow-1 d-flex align-items-start justify-content-between flex-wrap gap-2";
        const metaLeft = document.createElement("div");
        const gName = document.createElement("div");
        gName.className = "fw-semibold text-dark";
        gName.style.fontFamily = "var(--hi-font-display)";
        gName.textContent = item.guest_name || "Tamu Anonim";
        const gDate = document.createElement("div");
        gDate.className = "small text-secondary";
        gDate.textContent = item.reviewed_at ? item.reviewed_at.slice(0, 10) : "—";
        metaLeft.append(gName, gDate);

        const stars = document.createElement("span");
        stars.className = "hi-stars-inline";
        stars.setAttribute("aria-label", `${item.rating} bintang`);
        for (let i = 1; i <= 5; i += 1) stars.append(svgStar(i <= Number(item.rating)));
        info.append(metaLeft, stars);
        topRow.append(av, info);

        const quote = document.createElement("p");
        quote.className = "text-secondary small mb-3";
        quote.style.lineHeight = "1.6";
        quote.textContent = `"${item.text}"`;

        const actions = document.createElement("div");
        actions.className = "d-flex align-items-center justify-content-between flex-wrap gap-2";
        const btn = document.createElement("a");
        btn.className = "btn hi-btn-navy btn-sm";
        btn.href = `${listUrl}${item.id}/`;
        btn.textContent = "Lihat Detail ABSA";
        const idTag = document.createElement("code");
        idTag.className = "small text-secondary";
        idTag.textContent = String(item.id).slice(0, 8);
        actions.append(btn, idTag);

        body.append(topRow, quote, actions);
        card.append(head, body);
        feed.append(card);
      }
    }
    content.append(feed);
  }

  async function load() {
    const query = queryFromForm();
    notice("Memuat data…");
    clearCharts();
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
        renderSentimentPage(summary, trends, byRating);
      } else if (root.dataset.kind === "aspects") {
        const [summary, aspects] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.aspectsUrl, query),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        renderAspectsPage(summary, aspects);
      } else if (root.dataset.kind === "complaints") {
        const complaintQuery = new URLSearchParams(query);
        complaintQuery.set("complaint", "true");
        const requests = [
          get(root.dataset.summaryUrl, query),
          get(root.dataset.reviewsUrl, complaintQuery),
        ];
        if (root.dataset.aspectsUrl) requests.push(get(root.dataset.aspectsUrl, query));
        const [summary, reviews, aspects] = await Promise.all(requests);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        renderComplaintsPage(summary, aspects, reviews);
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
