(function () {
  "use strict";

  const grids = document.querySelectorAll(".hi-picker-grid[data-target-select]");
  for (const grid of grids) {
    const select = document.getElementById(grid.dataset.targetSelect);
    if (!select) continue;
    const buttons = Array.from(grid.querySelectorAll("[data-picker-value]"));

    function syncFromSelect() {
      const current = select.value || "";
      for (const btn of buttons) {
        const active = btn.dataset.pickerValue === current;
        btn.classList.toggle("is-selected", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      }
    }

    for (const btn of buttons) {
      btn.addEventListener("click", () => {
        select.value = btn.dataset.pickerValue;
        select.dispatchEvent(new Event("change", { bubbles: true }));
        syncFromSelect();
      });
    }

    select.addEventListener("change", syncFromSelect);
    syncFromSelect();
  }
})();
