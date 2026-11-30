/**
 * U1 (A4) — submit ulasan publik via fetch + Idempotency-Key + CSRF.
 * Validasi bisnis tetap di server (A3); JS hanya UX client.
 */
(function () {
  "use strict";

  function csrfToken() {
    var match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function fieldError(el, message) {
    var id = el.getAttribute("id");
    var box = id ? document.getElementById(id + "_error") : null;
    if (!box) {
      box = document.createElement("div");
      box.className = "invalid-feedback d-block";
      box.id = id ? id + "_error" : "";
      el.insertAdjacentElement("afterend", box);
    }
    box.textContent = message || "";
    el.classList.toggle("is-invalid", Boolean(message));
    el.setAttribute("aria-invalid", message ? "true" : "false");
  }

  function clearErrors(form) {
    form.querySelectorAll(".is-invalid").forEach(function (el) {
      el.classList.remove("is-invalid");
      el.removeAttribute("aria-invalid");
    });
    form.querySelectorAll("[id$='_error']").forEach(function (el) {
      el.textContent = "";
    });
  }

  function showStatus(node, kind, message) {
    if (!node) return;
    node.hidden = !message;
    node.className =
      kind === "error"
        ? "hi-error"
        : kind === "success"
          ? "hi-status hi-status--success"
          : "hi-loading";
    node.setAttribute("role", kind === "error" ? "alert" : "status");
    node.textContent = message || "";
  }

  function clientValidate(form) {
    var ratingEl = form.querySelector("#id_rating");
    var textEl = form.querySelector("#id_text");
    var nameEl = form.querySelector("#id_guest_name");
    var ok = true;

    var rating = ratingEl.value;
    if (!["1", "2", "3", "4", "5"].includes(rating)) {
      fieldError(ratingEl, "Gunakan bilangan bulat 1–5.");
      ok = false;
    } else {
      fieldError(ratingEl, "");
    }

    var text = (textEl.value || "").trim();
    if (text.length < 10 || text.length > 5000) {
      fieldError(textEl, "Ulasan harus 10–5.000 karakter setelah trim.");
      ok = false;
    } else {
      fieldError(textEl, "");
    }

    var guest = (nameEl.value || "").trim();
    if (guest.length > 100) {
      fieldError(nameEl, "Nama tamu maksimal 100 karakter.");
      ok = false;
    } else {
      fieldError(nameEl, "");
    }

    return ok;
  }

  function applyServerFields(form, fields) {
    if (!fields || typeof fields !== "object") return;
    Object.keys(fields).forEach(function (name) {
      var el =
        form.querySelector('[name="' + name + '"]') ||
        form.querySelector("#id_" + name);
      if (!el) return;
      var messages = fields[name];
      fieldError(
        el,
        Array.isArray(messages) ? messages.join(" ") : String(messages),
      );
    });
  }

  var ratingLabels = {
    1: "1 Bintang — Kurang memuaskan",
    2: "2 Bintang — Cukup",
    3: "3 Bintang — Baik",
    4: "4 Bintang — Sangat baik",
    5: "5 Bintang — Luar biasa",
  };

  function paintStars(form, activeCount) {
    form.querySelectorAll(".hi-star-pick-btn").forEach(function (btn) {
      var val = Number(btn.getAttribute("data-value"));
      btn.classList.toggle("is-lit", val <= activeCount);
    });
  }

  function setRating(form, value) {
    var ratingEl = form.querySelector("#id_rating");
    var hint = document.getElementById("star-rating-hint");
    var helper = document.getElementById("review_submit_helper");
    if (ratingEl) ratingEl.value = String(value);
    paintStars(form, value);
    if (hint) hint.textContent = ratingLabels[value] || "Klik bintang untuk memberikan penilaian";
    if (helper) {
      helper.textContent =
        value > 0
          ? "Rating terpilih: " + value + " dari 5 bintang"
          : "Pilih rating terlebih dahulu";
    }
  }

  function initForm(form) {
    var apiUrl = form.getAttribute("data-api-url");
    var statusNode = document.getElementById("hi-review-status");
    var submitBtn = form.querySelector('[type="submit"]');
    var textEl = form.querySelector("#id_text");
    var counter = document.getElementById("review_char_count");
    if (!apiUrl) return;

    form.querySelectorAll(".hi-star-pick-btn").forEach(function (btn) {
      btn.addEventListener("mouseenter", function () {
        paintStars(form, Number(btn.getAttribute("data-value")));
      });
      btn.addEventListener("click", function () {
        setRating(form, Number(btn.getAttribute("data-value")));
      });
    });
    form.querySelector(".hi-star-picker") &&
      form.querySelector(".hi-star-picker").addEventListener("mouseleave", function () {
        var current = Number((form.querySelector("#id_rating") || {}).value || 0);
        paintStars(form, current);
      });

    if (textEl && counter) {
      var updateCount = function () {
        counter.textContent = textEl.value.length + "/5000 karakter";
      };
      textEl.addEventListener("input", updateCount);
      updateCount();
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      clearErrors(form);
      showStatus(statusNode, "loading", "");

      if (!clientValidate(form)) {
        showStatus(statusNode, "error", "Periksa isian yang ditandai.");
        return;
      }

      var payload = {
        rating: Number(form.querySelector("#id_rating").value),
        text: form.querySelector("#id_text").value.trim(),
      };
      var guest = form.querySelector("#id_guest_name").value.trim();
      if (guest) payload.guest_name = guest;

      var idempotencyKey =
        form.dataset.idempotencyKey ||
        (window.crypto && crypto.randomUUID
          ? crypto.randomUUID()
          : "00000000-0000-4000-8000-" + String(Date.now()).padStart(12, "0"));
      form.dataset.idempotencyKey = idempotencyKey;

      if (submitBtn) submitBtn.disabled = true;
      showStatus(statusNode, "loading", "Mengirim ulasan…");

      fetch(apiUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-CSRFToken": csrfToken(),
          "Idempotency-Key": idempotencyKey,
        },
        body: JSON.stringify(payload),
      })
        .then(function (response) {
          return response.json().then(function (body) {
            return { ok: response.ok, status: response.status, body: body };
          });
        })
        .then(function (result) {
          if (result.ok) {
            delete form.dataset.idempotencyKey;
            form.reset();
            clearErrors(form);
            var analysis =
              result.body &&
              result.body.data &&
              result.body.data.analysis_status
                ? result.body.data.analysis_status
                : "pending";
            showStatus(
              statusNode,
              "success",
              "Ulasan tersimpan. Status analisis: " +
                analysis +
                " (tidak menunggu model).",
            );
            return;
          }

          var err = (result.body && result.body.error) || {};
          if (err.fields) applyServerFields(form, err.fields);
          if (result.status === 409) {
            delete form.dataset.idempotencyKey;
          }
          showStatus(
            statusNode,
            "error",
            err.message || "Pengiriman gagal. Coba lagi.",
          );
        })
        .catch(function () {
          showStatus(
            statusNode,
            "error",
            "Tidak dapat menghubungi server. Coba lagi.",
          );
        })
        .finally(function () {
          if (submitBtn) submitBtn.disabled = false;
        });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var form = document.getElementById("hi-review-form");
    if (form) initForm(form);
  });
})();
