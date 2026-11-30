#!/usr/bin/env python3
"""Bukti UI A4: keyboard Tab/Enter + overflow 360/1366 (Selenium + Chrome)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from selenium import webdriver
from selenium.webdriver import ActionChains, Keys
from selenium.webdriver.chrome.options import Options

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "reports/testing/a4-ui-evidence.json")


def make_driver(width: int, height: int = 900) -> webdriver.Chrome:
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument(f"--window-size={width},{height}")
    return webdriver.Chrome(options=opts)


def overflow_x(driver) -> float:
    return float(
        driver.execute_script(
            "return document.documentElement.scrollWidth"
            " - document.documentElement.clientWidth;"
        )
    )


def reset_focus(driver) -> None:
    driver.execute_script("document.body.tabIndex = -1; document.body.focus();")


def active_info(driver) -> dict:
    return driver.execute_script(
        """
        const el = document.activeElement;
        if (!el) return {};
        return {
          tag: el.tagName || '',
          id: el.id || '',
          href: el.getAttribute('href') || '',
          text: (el.textContent || '').trim().slice(0, 60),
          className: el.className || ''
        };
        """
    )


def press_tab(driver) -> None:
    ActionChains(driver).send_keys(Keys.TAB).perform()


def press_enter(driver) -> None:
    ActionChains(driver).send_keys(Keys.ENTER).perform()


def first_focusable_is_skip(driver) -> bool:
    reset_focus(driver)
    press_tab(driver)
    info = active_info(driver)
    return info.get("href") == "#main" or "Lewati" in (info.get("text") or "")


def skip_enters_main(driver) -> bool:
    press_enter(driver)
    info = active_info(driver)
    return info.get("id") == "main"


def focus_outline_visible(driver) -> bool:
    return bool(
        driver.execute_script(
            """
            const el = document.activeElement;
            if (!el) return false;
            const cs = getComputedStyle(el);
            const outline = cs.outlineStyle !== 'none' && cs.outlineWidth !== '0px';
            const shadow = (cs.boxShadow || '') !== 'none' && (cs.boxShadow || '') !== '';
            return outline || shadow || (el.className || '').includes('hi-skip-link');
            """
        )
    )


def tab_trap_free(driver, max_tabs: int = 24) -> bool:
    """Deteksi jebakan fokus sejati: Tab berulang tanpa pindah ke elemen lain.

    Siklus wrap-around (kembali ke skip link setelah menu) diizinkan selama
    sudah melewati beberapa elemen unik.
    """
    reset_focus(driver)
    seen: list[str] = []
    for _ in range(max_tabs):
        press_tab(driver)
        info = active_info(driver)
        key = (
            f"{info.get('tag')}|{info.get('id')}|{info.get('href')}|{info.get('text')}"
        )
        seen.append(key)
        if len(seen) >= 5 and len(set(seen[-5:])) == 1 and len(set(seen)) <= 3:
            return False
    return True


def collect_tab_ids(driver, path: str, tabs: int = 16) -> list[str]:
    driver.get(f"{BASE}{path}")
    reset_focus(driver)
    ids: list[str] = []
    for _ in range(tabs):
        press_tab(driver)
        ids.append(active_info(driver).get("id") or "")
    return ids


def check_page(driver, path: str, width: int) -> dict:
    driver.set_window_size(width, 900)
    driver.get(f"{BASE}{path}")
    row = {
        "path": path,
        "viewport": f"{width}x900",
        "overflow_x_px": overflow_x(driver),
        "skip_first_tab": first_focusable_is_skip(driver),
        "skip_enter_main": False,
        "focus_outline": False,
        "no_focus_trap": False,
    }
    if row["skip_first_tab"]:
        row["skip_enter_main"] = skip_enters_main(driver)
    press_tab(driver)
    row["focus_outline"] = focus_outline_visible(driver)
    row["no_focus_trap"] = tab_trap_free(driver)
    row["overflow_ok"] = row["overflow_x_px"] <= 1
    return row


def main() -> int:
    pages = [
        "/",
        "/hotel/",
        "/rooms/",
        "/reviews/",
        "/reviews/new/",
        "/accounts/login/",
    ]
    report: dict = {
        "base_url": BASE,
        "pages": [],
        "login_tab_ids": [],
        "review_tab_ids": [],
        "login_tab_order": False,
        "review_form_tab_order": False,
        "summary": {},
    }

    driver = make_driver(1366)
    try:
        for width in (360, 1366):
            for path in pages:
                report["pages"].append(check_page(driver, path, width))

        login_ids = collect_tab_ids(driver, "/accounts/login/", tabs=14)
        review_ids = collect_tab_ids(driver, "/reviews/new/", tabs=18)
        report["login_tab_ids"] = login_ids
        report["review_tab_ids"] = review_ids
        report["login_tab_order"] = (
            "id_username" in login_ids
            and "id_password" in login_ids
            and login_ids.index("id_username") < login_ids.index("id_password")
        )
        report["review_form_tab_order"] = (
            "id_guest_name" in review_ids
            and "id_text" in review_ids
            and review_ids.index("id_guest_name") < review_ids.index("id_text")
        )
    finally:
        driver.quit()

    overflow_ok = all(row["overflow_ok"] for row in report["pages"])
    skip_ok = all(
        row["skip_first_tab"] and row["skip_enter_main"] for row in report["pages"]
    )
    trap_ok = all(row["no_focus_trap"] for row in report["pages"])
    outline_ok = any(row["focus_outline"] for row in report["pages"])

    report["summary"] = {
        "overflow_360_1366_ok": overflow_ok,
        "skip_link_ok": skip_ok,
        "no_focus_trap_ok": trap_ok,
        "focus_outline_seen": outline_ok,
        "login_tab_order_ok": report["login_tab_order"],
        "review_form_tab_order_ok": report["review_form_tab_order"],
        "all_pass": all(
            [
                overflow_ok,
                skip_ok,
                trap_ok,
                outline_ok,
                report["login_tab_order"],
                report["review_form_tab_order"],
            ]
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"wrote {OUT}")
    return 0 if report["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
