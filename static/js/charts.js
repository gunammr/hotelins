/**
 * U3.1 (A4) — Chart.js dashboard dengan fixture JSON berlabel DEMO.
 * Field mengikuti RULES bagian 6–7. Nonaktifkan DEMO di U3.2 saat endpoint nyata siap.
 */
(function (global) {
  "use strict";

  var DEMO_SUMMARY = {
    label: "fixture",
    total_reviews: 1200,
    analyzed_reviews: 1080,
    analysis_counts: {
      done: 1080,
      pending: 80,
      processing: 20,
      failed: 10,
      stale: 10,
    },
    coverage_pct: 90.0,
    average_rating: 4.3,
    rating_counts: { "1": 35, "2": 55, "3": 120, "4": 310, "5": 680 },
    mention_count: 3480,
    polarity_counts: { POSITIF: 2158, NEGATIF: 1079, NETRAL: 243 },
    polarity_percentages: { POSITIF: 62.0, NEGATIF: 31.0, NETRAL: 7.0 },
    satisfaction_pct: 62.0,
    complaint_reviews: 210,
    complaint_rate_pct: 19.4,
    urgent_reviews: 42,
    aspects: [
      { aspect: "KAMAR_FASILITAS", label: "Kamar & Fasilitas", mention_count: 960 },
      { aspect: "PELAYANAN", label: "Pelayanan", mention_count: 880 },
      { aspect: "KEBERSIHAN", label: "Kebersihan", mention_count: 740 },
      { aspect: "HARGA", label: "Harga", mention_count: 480 },
      { aspect: "LOKASI", label: "Lokasi", mention_count: 420 },
      { aspect: "MAKANAN_MINUMAN", label: "Makanan & Minuman", mention_count: 360 },
      {
        aspect: "FASILITAS_PENDUKUNG",
        label: "Fasilitas Pendukung",
        mention_count: 280,
      },
    ],
  };

  function formatPct(value) {
    if (value === null || value === undefined) return "Belum ada data";
    return String(value).replace(".", ",") + "%";
  }

  function formatNumber(value) {
    if (value === null || value === undefined) return "Belum ada data";
    return Number(value).toLocaleString("id-ID");
  }

  function fillKpis(root, data) {
    var map = {
      "kpi-total": formatNumber(data.total_reviews),
      "kpi-rating": String(data.average_rating).replace(".", ","),
      "kpi-pos": formatPct(data.polarity_percentages.POSITIF),
      "kpi-neg": formatPct(data.polarity_percentages.NEGATIF),
      "kpi-neu": formatPct(data.polarity_percentages.NETRAL),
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
            backgroundColor: "#9a6b19",
            borderRadius: 4,
          },
        ],
      },
      options: chartDefaults(),
    });
  }

  function renderAspectChart(canvas, data) {
    if (!canvas || !global.Chart) return null;
    var aspects = (data.aspects || []).slice().sort(function (a, b) {
      return (b.mention_count || 0) - (a.mention_count || 0);
    });
    return new global.Chart(canvas, {
      type: "bar",
      data: {
        labels: aspects.map(function (row) {
          return row.label || row.aspect;
        }),
        datasets: [
          {
            label: "Penyebutan",
            data: aspects.map(function (row) {
              return row.mention_count || 0;
            }),
            backgroundColor: "#0f2342",
            borderRadius: 4,
          },
        ],
      },
      options: Object.assign(chartDefaults(), {
        indexAxis: "y",
      }),
    });
  }

  function mountDashboard(root, data) {
    if (!root) return;
    var payload = data || DEMO_SUMMARY;
    fillKpis(root, payload);
    renderRatingChart(root.querySelector("#hi-chart-rating"), payload);
    renderAspectChart(root.querySelector("#hi-chart-aspects"), payload);
    var loading = root.querySelector(".hi-loading");
    if (loading) loading.hidden = true;
  }

  global.HotelinsCharts = {
    DEMO_SUMMARY: DEMO_SUMMARY,
    mountDashboard: mountDashboard,
  };
})(typeof window !== "undefined" ? window : globalThis);
