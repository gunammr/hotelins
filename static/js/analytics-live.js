(function () {
  "use strict";

  const root = document.getElementById("hi-dashboard-root") || document.getElementById("analytics-page");
  if (!root) return;
  const form = document.getElementById("analytics-filters");
  const status = document.getElementById("analytics-status");
  const model = document.getElementById("analytics-model");
  const content = document.getElementById("analytics-content");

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
    return value === null || value === undefined ? "—" : `${number(value)}%`;
  }

  function paragraph(text) {
    const element = document.createElement("p");
    element.textContent = text;
    content.append(element);
  }

  function table(title, headers, rows) {
    const heading = document.createElement("h2");
    heading.className = "h4 mt-4";
    heading.textContent = title;
    content.append(heading);
    const container = document.createElement("div");
    container.className = "table-responsive";
    const element = document.createElement("table");
    element.className = "table table-striped";
    const head = element.createTHead().insertRow();
    for (const label of headers) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = label;
      head.append(cell);
    }
    const body = element.createTBody();
    for (const row of rows) {
      const line = body.insertRow();
      for (const value of row) line.insertCell().textContent = String(value ?? "—");
    }
    container.append(element);
    content.append(container);
  }

  async function load() {
    const query = queryFromForm();
    notice("Memuat data…");
    if (content) content.replaceChildren();
    try {
      if (root.id === "hi-dashboard-root") {
        const [summary, aspects] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.aspectsUrl, query),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        window.HotelinsCharts.mountDashboard(root, summary.data, aspects.data);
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
        paragraph(`Ulasan ${number(data.total_reviews)}; dianalisis ${number(data.analyzed_reviews)} (${percent(data.coverage_pct)}). Pending ${number(data.analysis_counts.pending)}, gagal ${number(data.analysis_counts.failed)}.`);
        table("Polaritas penyebutan aspek", ["Positif", "Negatif", "Netral", "Total penyebutan"], [[
          percent(data.polarity_percentages.POSITIF),
          percent(data.polarity_percentages.NEGATIF),
          percent(data.polarity_percentages.NETRAL),
          number(data.mention_count),
        ]]);
        table("Tren bulanan", ["Bulan", "Ulasan dianalisis", "Positif", "Negatif", "Netral"],
          trends.data.months.map((row) => [row.month, number(row.analyzed_reviews), percent(row.polarity_percentages.POSITIF), percent(row.polarity_percentages.NEGATIF), percent(row.polarity_percentages.NETRAL)]));
        paragraph(`Ulasan tanpa tanggal: ${number(trends.data.unknown_date_count)}.`);
        table("Menurut rating", ["Rating", "Ulasan", "Dianalisis", "Positif", "Negatif", "Netral"],
          byRating.data.map((row) => [row.rating, number(row.review_count), number(row.analyzed_reviews), number(row.polarity_counts.POSITIF), number(row.polarity_counts.NEGATIF), number(row.polarity_counts.NETRAL)]));
      } else if (root.dataset.kind === "aspects") {
        const [summary, aspects] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.aspectsUrl, query),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        paragraph(`Ulasan dianalisis ${number(summary.data.analyzed_reviews)} dari ${number(summary.data.total_reviews)}. Tidak disebut terpisah dari netral.`);
        table("Tujuh aspek", ["Aspek", "Disebut", "Positif", "Negatif", "Netral", "Tidak disebut", "% disebut"],
          aspects.data.map((row) => [row.aspect.replaceAll("_", " "), number(row.mentioned), number(row.positive), number(row.negative), number(row.neutral), number(row.not_mentioned), percent(row.mention_rate_pct)]));
      } else if (root.dataset.kind === "complaints") {
        const complaintQuery = new URLSearchParams(query);
        complaintQuery.set("complaint", "true");
        const [summary, reviews] = await Promise.all([
          get(root.dataset.summaryUrl, query),
          get(root.dataset.reviewsUrl, complaintQuery),
        ]);
        model.textContent = `Model aktif: ${summary.meta.model_version}`;
        paragraph(`Ulasan berindikasi keluhan ${number(summary.data.complaint_reviews)} (${percent(summary.data.complaint_rate_pct)} dari ulasan dianalisis); prioritas rating 1–2: ${number(summary.data.urgent_reviews)}.`);
        table("Ulasan berindikasi keluhan (20 pertama)", ["Tanggal", "Rating", "Tamu", "Ulasan"],
          reviews.data.map((row) => [row.reviewed_at ? row.reviewed_at.slice(0, 10) : "—", row.rating, row.guest_name, row.text]));
        paragraph(`Total hasil filter keluhan: ${number(reviews.meta.total)}.`);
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
