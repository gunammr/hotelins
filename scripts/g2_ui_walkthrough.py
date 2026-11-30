"""Run an internal browser smoke through the Sprint 2 admin and analytics UI."""

from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("HOTELINS_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
OUT = ROOT / "reports" / "testing" / "g2-ui-walkthrough.json"
COMPOSE_EXEC = [
    "docker",
    "compose",
    "-f",
    "compose.yaml",
    "-f",
    "compose.dev.yaml",
    "exec",
    "-T",
    "web",
    "python",
    "manage.py",
    "shell",
    "-c",
]


def django_shell(code: str) -> str:
    result = subprocess.run(
        [*COMPOSE_EXEC, code],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def create_staff(username: str, password: str) -> None:
    django_shell(
        "from django.contrib.auth import get_user_model; "
        "get_user_model().objects.create_user("
        f"username={username!r}, password={password!r}, "
        "is_active=True, is_staff=True)"
    )


def mark_job_failed(review_text: str) -> None:
    django_shell(
        "from apps.analysis.models import AnalysisJob; "
        "job = AnalysisJob.objects.get(review__review_text="
        f"{review_text!r}); "
        "job.status = AnalysisJob.Status.FAILED; job.attempts = 1; "
        "job.error_code = 'g2_ui_smoke'; "
        "job.save(update_fields=('status', 'attempts', 'error_code'))"
    )


def cleanup_test_data(username: str, review_text: str) -> None:
    django_shell(
        "from django.contrib.auth import get_user_model; "
        "from apps.reviews.models import ImportBatch, Review; "
        f"user = get_user_model().objects.filter(username={username!r}).first(); "
        "ImportBatch.objects.filter(uploader=user).delete() if user else None; "
        f"Review.objects.filter(review_text={review_text!r}).delete(); "
        "user.delete() if user else None"
    )


def make_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1366,1000")
    options.set_capability(
        "goog:loggingPrefs", {"browser": "ALL", "performance": "ALL"}
    )
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)
    return driver


def clear_performance_log(driver: webdriver.Chrome) -> None:
    driver.get_log("performance")


def collect_api_responses(driver: webdriver.Chrome) -> list[dict[str, int | str]]:
    responses: list[dict[str, int | str]] = []
    for entry in driver.get_log("performance"):
        try:
            message = json.loads(entry["message"])["message"]
        except (KeyError, json.JSONDecodeError):
            continue
        if message.get("method") != "Network.responseReceived":
            continue
        response = message.get("params", {}).get("response", {})
        path = urlparse(response.get("url", "")).path
        if path.startswith("/api/v1/"):
            path = re.sub(
                r"(/api/v1/admin/reviews)/[0-9a-f-]{36}(?=/|$)",
                r"\1/{id}",
                path,
                flags=re.IGNORECASE,
            )
            responses.append({"path": path, "status": int(response["status"])})
    return responses


def record_api_responses(
    driver: webdriver.Chrome,
    report: dict,
) -> list[dict[str, int | str]]:
    responses = collect_api_responses(driver)
    report["api_responses"].extend(responses)
    return responses


def apply_analytics_rating_filter(
    driver: webdriver.Chrome,
    report: dict,
    expected_api: tuple[str, ...],
) -> str:
    clear_performance_log(driver)
    Select(driver.find_element(By.ID, "analytics-rating")).select_by_value("5")
    driver.find_element(
        By.CSS_SELECTOR, "#analytics-filters button[type='submit']"
    ).click()
    status = wait_for_status(driver, "#analytics-status")
    responses = record_api_responses(driver, report)
    for endpoint in expected_api:
        require_api_response(responses, endpoint)
    ratings = driver.execute_script(
        "return performance.getEntriesByType('resource')"
        ".filter((entry) => entry.name.includes('/api/v1/'))"
        ".map((entry) => new URL(entry.name).searchParams.get('rating'))"
    )
    if "5" not in ratings:
        raise AssertionError("Filter rating tidak dikirim dari UI ke API.")
    return status


def require_api_response(
    responses: list[dict[str, int | str]],
    path_prefix: str,
    accepted_statuses: tuple[int, ...] = (200,),
) -> None:
    matches = [
        response
        for response in responses
        if str(response["path"]).startswith(path_prefix)
    ]
    if not any(response["status"] in accepted_statuses for response in matches):
        raise AssertionError(f"API {path_prefix} tidak merespons sukses di browser.")


def wait_for_status(driver: webdriver.Chrome, selector: str) -> str:
    element = WebDriverWait(driver, 15).until(
        lambda current: (
            current.find_element(By.CSS_SELECTOR, selector)
            if current.find_element(By.CSS_SELECTOR, selector).text.strip()
            and not current.find_element(By.CSS_SELECTOR, selector)
            .text.strip()
            .startswith("Memuat")
            else False
        )
    )
    if element.get_attribute("role") == "alert":
        raise AssertionError("Halaman menampilkan status error.")
    return element.text.strip()


def open_data_page(
    driver: webdriver.Chrome,
    report: dict,
    *,
    name: str,
    path: str,
    root_selector: str,
    expected_api: tuple[str, ...],
) -> dict:
    clear_performance_log(driver)
    driver.get(f"{BASE}{path}")
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, root_selector))
    )
    status = wait_for_status(driver, "#analytics-status")
    responses = record_api_responses(driver, report)
    for endpoint in expected_api:
        require_api_response(responses, endpoint)
    result = {
        "name": name,
        "path": path,
        "status": "pass",
        "page_status": status,
        "api_paths": [
            response["path"] for response in responses if response["status"] < 400
        ],
    }
    result["filtered_status"] = apply_analytics_rating_filter(
        driver,
        report,
        expected_api,
    )
    result["rating_filter"] = "pass"
    report["pages"].append(result)
    return result


def login(driver: webdriver.Chrome, username: str, password: str) -> None:
    driver.get(f"{BASE}/accounts/login/")
    driver.find_element(By.ID, "id_username").send_keys(username)
    driver.find_element(By.ID, "id_password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "form button[type='submit']").click()
    WebDriverWait(driver, 15).until(
        lambda current: urlparse(current.current_url).path.startswith("/dashboard/")
    )


def submit_synthetic_review(
    driver: webdriver.Chrome,
    report: dict,
    review_text: str,
) -> None:
    clear_performance_log(driver)
    driver.get(f"{BASE}/reviews/new/")
    driver.find_element(By.ID, "id_text").send_keys(review_text)
    driver.find_element(By.CSS_SELECTOR, "button[data-value='5']").click()
    driver.find_element(
        By.CSS_SELECTOR, "#hi-review-form button[type='submit']"
    ).click()
    status = WebDriverWait(driver, 15).until(
        lambda current: (
            current.find_element(By.ID, "hi-review-status").text
            if current.find_element(By.ID, "hi-review-status")
            .text.strip()
            .startswith("Ulasan tersimpan.")
            else False
        )
    )
    if "pending" not in status:
        raise AssertionError("Ulasan sintetik tidak berstatus pending.")
    responses = record_api_responses(driver, report)
    require_api_response(responses, "/api/v1/reviews/", (201,))
    report["review_flow"] = {"public_submit": "pass", "initial_status": "pending"}


def walkthrough_admin_reviews(
    driver: webdriver.Chrome,
    report: dict,
    review_text: str,
) -> None:
    clear_performance_log(driver)
    driver.get(f"{BASE}/dashboard/reviews/")
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.ID, "admin-reviews"))
    )
    wait_for_status(driver, "#review-list-status")
    responses = record_api_responses(driver, report)
    require_api_response(responses, "/api/v1/admin/reviews/")
    if len(driver.find_elements(By.CSS_SELECTOR, "#review-list-body tr")) != 1:
        raise AssertionError("Ulasan sintetik tidak muncul pada daftar admin.")

    driver.find_element(By.ID, "filter-q").send_keys(review_text)
    Select(driver.find_element(By.ID, "filter-rating")).select_by_value("5")
    driver.find_element(
        By.CSS_SELECTOR, "#review-filters button[type='submit']"
    ).click()
    wait_for_status(driver, "#review-list-status")
    filtered = record_api_responses(driver, report)
    require_api_response(filtered, "/api/v1/admin/reviews/")
    row = driver.find_element(By.CSS_SELECTOR, "#review-list-body tr")
    row.find_element(By.LINK_TEXT, "Detail").click()
    WebDriverWait(driver, 15).until(
        EC.visibility_of_element_located((By.ID, "review-edit"))
    )
    detail_status = wait_for_status(driver, "#review-detail-status")
    analysis_status = driver.find_element(By.ID, "review-analysis-status").text
    if "failed" not in analysis_status:
        raise AssertionError("Detail admin tidak menampilkan status gagal sintetik.")
    record_api_responses(driver, report)

    retry = driver.find_element(By.ID, "review-retry")
    if not retry.is_enabled():
        raise AssertionError("Tombol ulang analisis tidak aktif untuk job gagal.")
    clear_performance_log(driver)
    retry.click()
    WebDriverWait(driver, 15).until(
        lambda current: (
            "pending" in current.find_element(By.ID, "review-analysis-status").text
        )
    )
    retried = record_api_responses(driver, report)
    require_api_response(retried, "/api/v1/admin/reviews/", (200, 202))

    Select(driver.find_element(By.ID, "review-rating")).select_by_value("4")
    driver.find_element(By.CSS_SELECTOR, "#review-edit button[type='submit']").click()
    WebDriverWait(driver, 15).until(
        lambda current: (
            current.find_element(By.ID, "review-detail-status")
            .text.strip()
            .startswith("Perubahan tersimpan.")
        )
    )
    updated = record_api_responses(driver, report)
    require_api_response(updated, "/api/v1/admin/reviews/")

    clear_performance_log(driver)
    driver.find_element(By.ID, "review-delete").click()
    WebDriverWait(driver, 5).until(EC.alert_is_present()).accept()
    WebDriverWait(driver, 15).until(
        lambda current: urlparse(current.current_url).path == "/dashboard/reviews/"
    )
    wait_for_status(driver, "#review-list-status")
    deleted = record_api_responses(driver, report)
    require_api_response(deleted, "/api/v1/admin/reviews/")
    if any(
        review_text in row.text
        for row in driver.find_elements(By.CSS_SELECTOR, "#review-list-body tr")
    ):
        raise AssertionError("Ulasan sintetik masih terlihat setelah penghapusan UI.")
    report["review_flow"].update(
        {
            "list_filter_detail": "pass",
            "retry_failed_job": "pass",
            "edit": "pass",
            "delete": "pass",
            "detail_status_before_retry": detail_status,
        }
    )


def preview_synthetic_import(driver: webdriver.Chrome, report: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".csv",
        prefix="g2-ui-preview-",
        dir=ROOT / "reports" / "testing",
        delete=False,
        newline="",
    ) as file:
        file.write("text,rating\nSynthetic UI preview only,4\n")
        test_file = Path(file.name)
    try:
        clear_performance_log(driver)
        driver.get(f"{BASE}/dashboard/imports/")
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "admin-imports"))
        )
        driver.find_element(By.ID, "import-file").send_keys(str(test_file.resolve()))
        driver.find_element(
            By.CSS_SELECTOR, "#import-form button[type='submit']"
        ).click()
        status = WebDriverWait(driver, 15).until(
            lambda current: (
                current.find_element(By.ID, "import-status").text
                if current.find_element(By.ID, "import-status")
                .text.strip()
                .startswith("Preview siap.")
                else False
            )
        )
        summary = driver.find_element(By.ID, "import-summary").text
        if "valid 1" not in summary:
            raise AssertionError("Preview impor tidak menerima satu baris sintetis.")
        responses = record_api_responses(driver, report)
        require_api_response(
            responses,
            "/api/v1/admin/imports/preview/",
            (200, 201),
        )
        report["import_preview"] = {
            "status": "pass",
            "page_status": status,
            "accepted_rows": 1,
            "committed": False,
        }
    finally:
        test_file.unlink(missing_ok=True)


def main() -> int:
    username = f"junie-g2-{uuid.uuid4().hex}"
    password = secrets.token_urlsafe(24)
    review_text = f"Synthetic G2 browser walkthrough {uuid.uuid4()}"
    report: dict = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "base_url": BASE,
        "scope": "internal browser smoke; not UAT or benchmark",
        "retry_test_note": "failed state forced for UI retry coverage; not a worker failure",
        "pages": [],
        "api_responses": [],
        "review_flow": {},
        "import_preview": {},
        "cleanup": "not_run",
    }
    driver = None
    created_staff = False
    succeeded = False
    try:
        create_staff(username, password)
        created_staff = True
        driver = make_driver()
        login(driver, username, password)
        submit_synthetic_review(driver, report, review_text)
        mark_job_failed(review_text)

        open_data_page(
            driver,
            report,
            name="dashboard",
            path="/dashboard/",
            root_selector="#hi-dashboard-root",
            expected_api=(
                "/api/v1/admin/analytics/summary/",
                "/api/v1/admin/analytics/aspects/",
            ),
        )
        sentiment = open_data_page(
            driver,
            report,
            name="sentiment",
            path="/dashboard/sentiment/",
            root_selector="#analytics-page[data-kind='sentiment']",
            expected_api=(
                "/api/v1/admin/analytics/summary/",
                "/api/v1/admin/analytics/trends/",
                "/api/v1/admin/analytics/by-rating/",
            ),
        )
        if "gagal 1" not in driver.find_element(By.ID, "analytics-content").text:
            raise AssertionError("Ringkasan analitik tidak menampilkan job gagal.")
        sentiment["failed_count_visible"] = True
        open_data_page(
            driver,
            report,
            name="aspects",
            path="/dashboard/aspects/",
            root_selector="#analytics-page[data-kind='aspects']",
            expected_api=(
                "/api/v1/admin/analytics/summary/",
                "/api/v1/admin/analytics/aspects/",
            ),
        )
        open_data_page(
            driver,
            report,
            name="complaints",
            path="/dashboard/complaints/",
            root_selector="#analytics-page[data-kind='complaints']",
            expected_api=(
                "/api/v1/admin/analytics/summary/",
                "/api/v1/admin/reviews/",
            ),
        )
        walkthrough_admin_reviews(driver, report, review_text)
        preview_synthetic_import(driver, report)

        report["browser_errors"] = []
        report["browser_nonblocking"] = []
        for entry in driver.get_log("browser"):
            if entry.get("level") != "SEVERE":
                continue
            message = entry["message"]
            if "favicon.ico" in message and "404" in message:
                report["browser_nonblocking"].append("favicon missing (404)")
            else:
                report["browser_errors"].append(message[:160])
        if report["browser_errors"]:
            raise AssertionError("Browser mencatat JavaScript error tingkat severe.")
        succeeded = True
    except Exception as exc:
        report["error_type"] = type(exc).__name__
        report["error"] = str(exc)[:240]
    finally:
        if driver is not None:
            driver.quit()
        if created_staff:
            try:
                cleanup_test_data(username, review_text)
                report["cleanup"] = "pass"
            except Exception as exc:
                report["cleanup"] = "failed"
                report["cleanup_error_type"] = type(exc).__name__
                succeeded = False

    report["summary"] = {
        "all_pass": succeeded and report["cleanup"] == "pass",
        "admin_analytics_pages": len(report["pages"]),
        "review_flow": report["review_flow"].get("delete") == "pass",
        "import_preview": report["import_preview"].get("status") == "pass",
        "cleanup": report["cleanup"] == "pass",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"wrote {OUT}")
    return 0 if report["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
