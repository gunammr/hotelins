/** Chart.js dashboard from the active analytics API responses. */
(function (global) {
  "use strict";
  var ratingChart = null;
  var aspectChart = null;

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
      "kpi-rating": data.average_rating === null ? "Belum ada data" : String(data.average_rating).replace(".", ","),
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
    var aspects = (data || []).slice().sort(function (a, b) {
      return (b.mentioned || 0) - (a.mentioned || 0);
    });
    return new global.Chart(canvas, {
      type: "bar",
      data: {
        labels: aspects.map(function (row) {
          return row.aspect.replaceAll("_", " ");
        }),
        datasets: [
          {
            label: "Penyebutan",
            data: aspects.map(function (row) {
              return row.mentioned || 0;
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

  function mountDashboard(root, summary, aspects) {
    if (!root) return;
    if (ratingChart) ratingChart.destroy();
    if (aspectChart) aspectChart.destroy();
    fillKpis(root, summary);
    ratingChart = renderRatingChart(root.querySelector("#hi-chart-rating"), summary);
    aspectChart = renderAspectChart(root.querySelector("#hi-chart-aspects"), aspects);
  }

  global.HotelinsCharts = {
    mountDashboard: mountDashboard,
  };
})(typeof window !== "undefined" ? window : globalThis);
