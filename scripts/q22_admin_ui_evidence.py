#!/usr/bin/env python3
"""Q2.2 A4: bukti overflow/sidebar admin pada 360/1366 (login staff, Selenium)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(
    sys.argv[2] if len(sys.argv) > 2 else "reports/testing/q22-admin-ui-evidence.json"
)
SHOT_DIR = Path(sys.argv[3] if len(sys.argv) > 3 else "reports/testing/q22-screenshots")
USER = "q22-a4"
PASSWORD = "q22-test-pass"

ADMIN_PAGES = [
    ("/dashboard/", "dashboard"),
    ("/dashboard/hotel/", "hotel"),
    ("/dashboard/reviews/", "reviews"),
    ("/dashboard/sentiment/", "sentiment"),
    ("/dashboard/aspects/", "aspects"),
    ("/dashboard/complaints/", "complaints"),
    ("/dashboard/imports/", "imports"),
]

SIDEBAR_HREFS = [
    "/dashboard/",
    "/dashboard/hotel/",
    "/dashboard/reviews/",
    "/dashboard/sentiment/",
    "/dashboard/aspects/",
    "/dashboard/complaints/",
    "/dashboard/imports/",
]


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


def login(driver) -> None:
    driver.get(f"{BASE}/accounts/login/")
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "id_username"))
    )
    driver.find_element(By.ID, "id_username").clear()
    driver.find_element(By.ID, "id_username").send_keys(USER)
    driver.find_element(By.ID, "id_password").clear()
    driver.find_element(By.ID, "id_password").send_keys(PASSWORD)
    driver.find_element(
        By.CSS_SELECTOR, "button[type=submit],input[type=submit]"
    ).click()
    WebDriverWait(driver, 10).until(EC.url_contains("/dashboard"))


def check_page(driver, path: str, width: int) -> dict:
    driver.set_window_size(width, 900)
    driver.get(f"{BASE}{path}")
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, ".hi-sidebar"))
    )
    sidebar = driver.find_element(By.CSS_SELECTOR, ".hi-sidebar")
    links = sidebar.find_elements(By.CSS_SELECTOR, "a.hi-nav-item")
    hrefs = []
    # Cocokkan path spesifik dulu agar /dashboard/ tidak menelan /dashboard/hotel/.
    expected_sorted = sorted(SIDEBAR_HREFS, key=len, reverse=True)
    for link in links:
        href = (link.get_attribute("href") or "").rstrip("/")
        matched = None
        for expected in expected_sorted:
            if href.endswith(expected.rstrip("/")):
                matched = expected
                break
        if matched:
            hrefs.append(matched)
    disabled = sidebar.find_elements(By.CSS_SELECTOR, ".hi-nav-item.is-disabled")
    logout = sidebar.find_elements(
        By.CSS_SELECTOR, "form[action*='logout'] button[type=submit]"
    )
    shell = driver.find_elements(By.CSS_SELECTOR, ".hi-admin-shell")
    shot_name = f"{path.strip('/').replace('/', '_') or 'dashboard'}_{width}.png"
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    driver.save_screenshot(str(SHOT_DIR / shot_name))
    return {
        "path": path,
        "viewport": f"{width}x900",
        "overflow_x_px": overflow_x(driver),
        "overflow_ok": overflow_x(driver) <= 1,
        "has_admin_shell": bool(shell),
        "sidebar_link_count": len(links),
        "sidebar_hrefs_matched": sorted(set(hrefs)),
        "sidebar_all_enabled": len(disabled) == 0 and set(hrefs) >= set(SIDEBAR_HREFS),
        "logout_button_present": bool(logout),
        "screenshot": str(SHOT_DIR / shot_name),
    }


def main() -> int:
    report: dict = {"base_url": BASE, "user": USER, "pages": [], "summary": {}}
    driver = make_driver(1366)
    try:
        login(driver)
        for width in (360, 1366):
            for path, _label in ADMIN_PAGES:
                report["pages"].append(check_page(driver, path, width))
    finally:
        driver.quit()

    overflow_ok = all(p["overflow_ok"] for p in report["pages"])
    shell_ok = all(p["has_admin_shell"] for p in report["pages"])
    sidebar_ok = all(p["sidebar_all_enabled"] for p in report["pages"])
    logout_ok = all(p["logout_button_present"] for p in report["pages"])
    report["summary"] = {
        "overflow_360_1366_ok": overflow_ok,
        "admin_shell_ok": shell_ok,
        "sidebar_links_enabled_ok": sidebar_ok,
        "logout_present_ok": logout_ok,
        "screenshots_dir": str(SHOT_DIR),
        "all_pass": all([overflow_ok, shell_ok, sidebar_ok, logout_ok]),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"wrote {OUT}")
    return 0 if report["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
