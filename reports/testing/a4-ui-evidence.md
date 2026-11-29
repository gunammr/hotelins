# Bukti UI A4 (F3 / U1) — 2026-11-30

## Command

```bash
.venv/bin/python scripts/a4_ui_evidence.py http://127.0.0.1:8000 reports/testing/a4-ui-evidence.json
```

Exit code: **0** (`all_pass: true`)

## Ringkasan

| Pemeriksaan | Hasil |
|---|---|
| Overflow horizontal 360 & 1366 | Lulus |
| Skip link Tab + Enter ke `#main` | Lulus |
| Tanpa jebakan fokus | Lulus |
| Outline fokus terlihat | Lulus |
| Urutan Tab login username→password | Lulus |
| Urutan Tab form ulasan guest_name→text | Lulus |

Detail per halaman: `reports/testing/a4-ui-evidence.json`.

## Cakupan halaman

`/`, `/hotel/`, `/rooms/`, `/reviews/`, `/reviews/new/`, `/accounts/login/`
