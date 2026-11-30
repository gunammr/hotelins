# M4.2 — Lembar keputusan model HOTELINS

**Freeze 1 Desember 2026: indobert-m23 dipilih untuk deployment. Tag: m4.2-freeze-indobert-m23.**

| Bukti | baseline-v1 | indobert-m23 |
|---|---:|---:|
| Mean macro-F1 validation, 100 ulasan | 0,541716 | 0,603769 |
| P95 CPU, satu ulasan | 1.687,07 ms | 403,20 ms |
| Peak RSS proses benchmark mandiri | 132,82 MiB | 1.339,70 MiB |
| Peak RSS worker Django pada beban pengujian | Belum tercatat | 1.429.401.600 byte termasuk startup |

Selisih validation +0,062053 memenuhi ambang +0,02. Kedua P95 memenuhi batas 2 detik. Benchmark A5 menggunakan 95 ulasan yang sama setelah 5 warm-up. Smoke integrasi dengan worker nyata membuktikan fungsi inferensi; PR #53 (4aacc05) membuktikan 95/95 job valid dan peak worker di bawah 2 GB.

Sumber: [perbandingan validation](validation-comparison.md), [hasil benchmark A5 di PR #50](https://github.com/gunammr/hotelins/pull/50), [bukti integrasi](../testing/integration.md).

## Artefak privat untuk A5

Baseline sudah diserahkan menurut A2. SHA-256 diverifikasi kembali pada laptop A2:

| Berkas | SHA-256 |
|---|---|
| baseline-v1.zip | f7e29cb0b5120cf01e3c98028abd096faa18adfe65222b6d6320427b7dd5c1bc |
| baseline-v1/manifest.json | 2188943e8d0cea9570b6fc443d284dc1d8633e3481568346d87375dcdad17327 |
| baseline-v1/baseline.joblib | 2d1503105b348e4fa3f189f7a0f46955aeada81c319f1386e309a408fed40139 |

ZIP IndoBERT yang dikonfirmasi A2/A5: 6e79d8529b8f22b8ff24de4e884340c366a63d9bf9236d945bc93c59e87182fa. Panduan pemasangan baseline: [handoff A2](baseline-v1-handoff.md).

## Identitas konfigurasi beku

SHA-256 experiment.json: a90d43cc5920ec4d342c9355e4327e305f9993d48cb979733680307661acf5e7. SHA-256 config.json: 64aca523fd3bc9acbbea0f11231a51af2757a512d7b0104159686230344faeb4. LR 3e-5, epoch 5, seed 42. Kedua ZIP dan file model lokal dicocokkan sebelum evaluasi. [Bukti worker A5](https://github.com/gunammr/hotelins/pull/53).
