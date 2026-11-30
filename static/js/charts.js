/** Chart.js dashboard from the active analytics API responses (Figma Admin style). */
(function (global) {
  "use strict";
  var ratingChart = null;
  var sentimentChart = null;
  var aspectChart = null;
  var aspectSentimentChart = null;
  var trendChart = null;

  var NAVY = "#0f2044";
  var POS = "#22c55e";
  var NEU = "#f59e0b";
  var NEG = "#ef4444";

  function formatPct(value) {
    if (value === null || value === undefined) return "Belum ada data";
    return String(Math.round(Number(value) * 10) / 10).replace(".", ",") + "%";
  }

  function formatNumber(value) {
    if (value === null || value === undefined) return "Belum ada data";
    return Number(value).toLocaleString("id-ID");
  }

  function fillKpis(root, data) {
    var counts = data.polarity_counts || {};
    var map = {
      "kpi-total": formatNumber(data.total_reviews),
      "kpi-rating":
        data.average_rating === null || data.average_rating === undefined
          ? "Belum ada data"
          : Number(data.average_rating).toFixed(1).replace(".", ","),
      "kpi-pos": formatPct(data.polarity_percentages.POSITIF),
      "kpi-neg": formatPct(data.polarity_percentages.NEGATIF),
      "kpi-neu": formatPct(data.polarity_percentages.NETRAL),
      "kpi-donut-pos": formatPct(data.polarity_percentages.POSITIF),
      "kpi-donut-neu": formatPct(data.polarity_percentages.NETRAL),
      "kpi-donut-neg": formatPct(data.polarity_percentages.NEGATIF),
    };
    Object.keys(map).forEach(function (id) {
      var el = root.querySelector("#" + id);
      if (el) el.textContent = map[id];
    });
    var coverage = root.querySelector("#kpi-coverage");
    if (coverage) {
      coverage.textContent =
        "Coverage " +
        formatPct(data.coverage_pct) +
        " (" +
        formatNumber(data.analyzed_reviews) +
        "/" +
        formatNumber(data.total_reviews) +
        ")";
    }
    var posMeta = root.querySelector("#kpi-pos-meta");
    if (posMeta && counts.POSITIF !== undefined) {
      posMeta.textContent = formatNumber(counts.POSITIF) + " penyebutan";
    }
    var negMeta = root.querySelector("#kpi-neg-meta");
    if (negMeta && counts.NEGATIF !== undefined) {
      negMeta.textContent = formatNumber(counts.NEGATIF) + " penyebutan";
    }
    var donutSub = root.querySelector("#kpi-donut-sub");
    if (donutSub) {
      donutSub.textContent =
        "Dari " + formatNumber(data.mention_count) + " penyebutan aspek";
    }
  }

  function chartDefaults() {
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        title: { display: false },
      },
    };
  }

  function renderRatingChart(canvas, data) {
    if (!canvas || !global.Chart) return null;
    var counts = data.rating_counts || {};
    return new global.Chart(canvas, {
      type: "bar",
      data: {
        labels: ["5 ★", "4 ★", "3 ★", "2 ★", "1 ★"],
        datasets: [
          {
            label: "Ulasan",
            data: [
              counts["5"] || 0,
              counts["4"] || 0,
              counts["3"] || 0,
              counts["2"] || 0,
              counts["1"] || 0,
            ],
            backgroundColor: [
              "#c9a96e",
              "#dbbe8d",
              "#c4a87a",
              "#a88a50",
              "#8a6d32",
            ],
            borderRadius: 6,
            barThickness: 18,
          },
        ],
      },
      options: Object.assign(chartDefaults(), {
        indexAxis: "y",
        scales: {
          x: { grid: { display: false }, ticks: { precision: 0, color: "#6b7280" } },
          y: { grid: { display: false }, ticks: { color: "#6b7280" } },
        },
      }),
    });
  }

  function renderSentimentDonut(canvas, data) {
    if (!canvas || !global.Chart) return null;
    var pcts = data.polarity_percentages || {};
    var pos = pcts.POSITIF || 0;
    var neu = pcts.NETRAL || 0;
    var neg = pcts.NEGATIF || 0;
    var hasValues = pos + neu + neg > 0;
    return new global.Chart(canvas, {
      type: "doughnut",
      data: {
        labels: hasValues ? ["Positif", "Netral", "Negatif"] : ["Belum ada data"],
        datasets: [
          {
            data: hasValues ? [pos, neu, neg] : [1],
            backgroundColor: hasValues ? [POS, NEU, NEG] : ["#e5e7eb"],
            borderWidth: 2,
            borderColor: "#ffffff",
          },
        ],
      },
      options: Object.assign(chartDefaults(), {
        cutout: "62%",
      }),
    });
  }

  var ASPECT_LABELS = {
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

  function renderAspectChart(canvas, data) {
    if (!canvas || !global.Chart) return null;
    var aspects = (data || []).slice().sort(function (a, b) {
      return (b.mentioned || 0) - (a.mentioned || 0);
    });
    return new global.Chart(canvas, {
      type: "bar",
      data: {
        labels: aspects.map(function (row) {
          return aspectLabel(row.aspect);
        }),
        datasets: [
          {
            label: "Penyebutan",
            data: aspects.map(function (row) {
              return row.mentioned || 0;
            }),
            backgroundColor: NAVY,
            borderRadius: 6,
            barThickness: 14,
          },
        ],
      },
      options: Object.assign(chartDefaults(), {
        indexAxis: "y",
        scales: {
          x: { grid: { display: false }, ticks: { precision: 0, color: "#6b7280" } },
          y: { grid: { display: false }, ticks: { color: "#6b7280", font: { size: 11 } } },
        },
      }),
    });
  }

  function renderAspectSentimentChart(canvas, data) {
    if (!canvas || !global.Chart) return null;
    var aspects = (data || []).slice();
    return new global.Chart(canvas, {
      type: "bar",
      data: {
        labels: aspects.map(function (row) {
          return aspectLabel(row.aspect);
        }),
        datasets: [
          {
            label: "Positif",
            data: aspects.map(function (row) {
              return row.positive_pct || 0;
            }),
            backgroundColor: POS,
            stack: "a",
            barThickness: 14,
          },
          {
            label: "Netral",
            data: aspects.map(function (row) {
              return row.neutral_pct || 0;
            }),
            backgroundColor: NEU,
            stack: "a",
            barThickness: 14,
          },
          {
            label: "Negatif",
            data: aspects.map(function (row) {
              return row.negative_pct || 0;
            }),
            backgroundColor: NEG,
            stack: "a",
            borderRadius: 4,
            barThickness: 14,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: "y",
        plugins: {
          legend: {
            display: true,
            position: "bottom",
            labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } },
          },
        },
        scales: {
          x: {
            stacked: true,
            max: 100,
            grid: { display: false },
            ticks: { callback: function (v) { return v + "%"; }, color: "#6b7280" },
          },
          y: {
            stacked: true,
            grid: { display: false },
            ticks: { color: "#6b7280", font: { size: 11 } },
          },
        },
      },
    });
  }

  function renderTrendChart(canvas, trends) {
    if (!canvas || !global.Chart || !trends || !trends.months) return null;
    var months = trends.months;
    return new global.Chart(canvas, {
      type: "line",
      data: {
        labels: months.map(function (m) { return m.month; }),
        datasets: [
          {
            label: "Positif",
            data: months.map(function (m) { return m.polarity_percentages.POSITIF || 0; }),
            borderColor: POS,
            backgroundColor: POS,
            borderWidth: 2.5,
            tension: 0.3,
            pointRadius: 3,
          },
          {
            label: "Netral",
            data: months.map(function (m) { return m.polarity_percentages.NETRAL || 0; }),
            borderColor: NEU,
            backgroundColor: NEU,
            borderWidth: 2.5,
            tension: 0.3,
            pointRadius: 3,
          },
          {
            label: "Negatif",
            data: months.map(function (m) { return m.polarity_percentages.NEGATIF || 0; }),
            borderColor: NEG,
            backgroundColor: NEG,
            borderWidth: 2.5,
            tension: 0.3,
            pointRadius: 3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: true,
            position: "bottom",
            labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } },
          },
        },
        scales: {
          x: { grid: { color: "#f1f5f9" }, ticks: { color: "#6b7280" } },
          y: {
            min: 0,
            max: 100,
            grid: { color: "#f1f5f9" },
            ticks: { callback: function (v) { return v + "%"; }, color: "#6b7280" },
          },
        },
      },
    });
  }

  function starSvg(filled) {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "hi-star-svg");
    svg.setAttribute("viewBox", "0 0 20 20");
    svg.setAttribute("fill", filled ? "#c9a96e" : "#e5e7eb");
    svg.setAttribute("aria-hidden", "true");
    var path = document.createElementNS(ns, "path");
    path.setAttribute(
      "d",
      "M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z"
    );
    svg.appendChild(path);
    return svg;
  }

  function avatarInitials(name) {
    var text = String(name || "TA").trim();
    var parts = text.split(/\s+/);
    if (parts.length >= 2) {
      return (parts[0].charAt(0) + parts[1].charAt(0)).toUpperCase();
    }
    return text.slice(0, 2).toUpperCase();
  }

  function statusBadge(status) {
    var span = document.createElement("span");
    var map = {
      done: { cls: "hi-pill hi-pill--pos", label: "Selesai" },
      pending: { cls: "hi-pill hi-pill--pending", label: "Pending" },
      processing: { cls: "hi-pill hi-pill--processing", label: "Diproses" },
      failed: { cls: "hi-pill hi-pill--neg", label: "Gagal" },
      stale: { cls: "hi-pill hi-pill--neu", label: "Stale" },
    };
    var cfg = map[status] || { cls: "hi-pill hi-pill--none", label: String(status || "—") };
    span.className = cfg.cls;
    span.textContent = cfg.label;
    return span;
  }

  function renderRecentReviews(root, reviewsData) {
    var body = root.querySelector("#hi-recent-reviews-body");
    if (!body) return;
    var listUrl = root.dataset.reviewListUrl || "/dashboard/reviews/";
    var items = (reviewsData && reviewsData.data ? reviewsData.data : []).slice(0, 6);
    body.replaceChildren();
    if (!items.length) {
      var emptyRow = body.insertRow();
      var cell = emptyRow.insertCell();
      cell.colSpan = 6;
      cell.className = "text-center text-secondary py-4";
      cell.textContent = "Belum ada ulasan untuk filter ini.";
      return;
    }
    items.forEach(function (item) {
      var row = body.insertRow();

      var guestCell = row.insertCell();
      var wrap = document.createElement("div");
      wrap.className = "hi-guest-cell";
      var av = document.createElement("span");
      av.className = "hi-guest-avatar";
      av.textContent = avatarInitials(item.guest_name);
      var nm = document.createElement("span");
      nm.className = "fw-medium";
      nm.textContent = item.guest_name || "Tamu Anonim";
      wrap.append(av, nm);
      guestCell.append(wrap);

      var ratingCell = row.insertCell();
      var stars = document.createElement("span");
      stars.className = "hi-stars-inline";
      stars.setAttribute("aria-label", item.rating + " bintang");
      for (var i = 1; i <= 5; i += 1) {
        stars.appendChild(starSvg(i <= Number(item.rating)));
      }
      ratingCell.append(stars);

      var textCell = row.insertCell();
      textCell.style.maxWidth = "260px";
      var excerpt = document.createElement("div");
      excerpt.className = "text-truncate text-secondary";
      excerpt.textContent = item.text || "";
      textCell.append(excerpt);

      row.insertCell().append(statusBadge(item.analysis_status));

      var dateCell = row.insertCell();
      dateCell.className = "text-nowrap text-secondary";
      var rawDate = item.reviewed_at || item.created_at;
      dateCell.textContent = rawDate ? String(rawDate).slice(0, 10) : "—";

      var actionCell = row.insertCell();
      var link = document.createElement("a");
      link.className = "hi-btn-outline-navy";
      link.href = listUrl + item.id + "/";
      link.textContent = "Detail";
      actionCell.append(link);
    });
  }

  function mountDashboard(root, summary, aspects, trends, reviews) {
    if (!root) return;
    if (ratingChart) ratingChart.destroy();
    if (sentimentChart) sentimentChart.destroy();
    if (aspectChart) aspectChart.destroy();
    if (aspectSentimentChart) aspectSentimentChart.destroy();
    if (trendChart) trendChart.destroy();

    fillKpis(root, summary);
    ratingChart = renderRatingChart(root.querySelector("#hi-chart-rating"), summary);
    sentimentChart = renderSentimentDonut(root.querySelector("#hi-chart-sentiment"), summary);
    aspectChart = renderAspectChart(root.querySelector("#hi-chart-aspects"), aspects);
    aspectSentimentChart = renderAspectSentimentChart(
      root.querySelector("#hi-chart-aspect-sentiment"),
      aspects
    );
    trendChart = renderTrendChart(root.querySelector("#hi-chart-trend"), trends);
    if (reviews) {
      renderRecentReviews(root, reviews);
    }
  }

  global.HotelinsCharts = {
    mountDashboard: mountDashboard,
    starSvg: starSvg,
    avatarInitials: avatarInitials,
    statusBadge: statusBadge,
  };
})(typeof window !== "undefined" ? window : globalThis);
