# PLE — Physical-Engineering's Last Exam: Riset Kompetisi

**Tanggal riset:** 26 Nov 2026 · **Sumber utama:** halaman resmi Kaggle, repo `google-research/ple` (kit + docs, dibaca 26 Nov), paper arXiv 2610.30537, catatan lapangan Norwin Yu.
**Status:** riset saja — belum join, belum buat akun/tim/repo, belum submit apa pun.

---

## 1. Ringkasan kompetisi

| | |
|---|---|
| **Nama resmi** | Google – Agent Harness on Physical-Engineering's Last Exam |
| **Halaman** | https://www.kaggle.com/competitions/physical-engineerings-last-exam/ |
| **Penyelenggara** | Google (Kaggle); benchmark oleh Google Cloud AI Research + Mercor (+ Stanford, NYU, UW, UNC Chapel Hill, Harvard, Columbia) |
| **Periode** | 9 Nov 2026 – **5 Jan 2027, 23:59 UTC** (tutup submit) |
| **Hadiah** | **$400.000** total — Juara 1 **$250.000**, Juara 2 **$100.000**, Juara 3 **$50.000** |
| **Peserta** | ~101 tim per 25 Nov 2026; solo atau tim maks 5 orang; hadiah tim dibagi rata kecuali disepakati lain |
| **Biaya** | Gratis ikut; tanpa billing GCP/Vertex untuk dev lokal maupun evaluasi |
| **Lisensi wajib** | Kode Apache-2.0 atau MIT; writeup CC BY 4.0; repo harus publik saat kompetisi tutup |

**Apa itu PLE:** benchmark 85 tugas engineering dunia nyata (bukan kuis) — agen harus menghasilkan *deliverable* yang bisa ditagih ke klien: paket perhitungan, review desain, revisi gambar, memo teknis, model CAD, spreadsheet biaya. Setiap tugas = satu folder proyek asli (sampai 50 file): gambar PDF multi-sheet, model IFC4/DXF, jadwal beban & kabel, log bor geoteknik, kutipan kode/standar, plus layanan MCP lokal (mail, kalender, dokumen, CAD).

**Pembagian tugas:** 29 tugas publik (dev set) + 56 tugas tersembunyi (test set: 6 Struktural, 9 Sipil, 18 Elektrikal, 23 Mekanikal).

**Acuan skor (paper):** konfigurasi terbaik sejauh ini **Claude Opus 5.5 + Claude Code = 50,6%** (rata-rata 27 juta token, 63 menit, **$17,18 per tugas**). Berikutnya: GPT 6 Astra + Codex 48,3%, **Gemini 4 Argon + Antigravity 41,7%**, Claude Fable 5 34,9%, Grok 4,7 32,0%. Yang penting: **selisih antar model ~50 poin, selisih antar harness hanya 0,7–12,1 poin (median 3,0)** — pilihan model jauh lebih menentukan daripada harness.

---

## 2. Cara penilaian — 2 tahap

### Stage 1 — Writeup + gerbang kualifikasi (skor 100 poin, Top 100 lolos)

Syarat minimum (keempatnya wajib lolos sebelum dinilai):

1. **Kaggle Writeup ≤ 2.000 kata**, mencakup 5 kriteria rubrik + **3 gambar wajib**: (1) diagram arsitektur, (2) plot skor-vs-biaya, (3) breakdown kegagalan di dev set. Draf yang tidak di-submit tidak dinilai.
2. **Link repo GitHub + SHA commit 40 karakter** di Project Links. Root repo wajib berisi: `submission.yaml`, `serve.py`/`harness.py`, lisensi Apache-2.0/MIT, dan direktori `artifacts/` (hasil dev set, tanpa Git LFS/symlink, maks 512 MiB, maks 10.000 file). Repo boleh privat selama kompetisi asalkan pasang **ple-submission GitHub App**, dan wajib dipublikkan saat tutup.
3. **`model_api` di `submission.yaml` = salah satu dari 11 model resmi `google-cloud/<id>`** (saat submit Stage 2). Dev lokal boleh pakai model apa pun (open-weight atau API key pribadi).
4. **Lolos `uv run python -m kit check` dan `uv run python -m kit artifacts`** dari PLE Competition Kit. `artifacts/` harus hasil `uv run python eval/run.py` (dilarang bikin/edit manual, dilarang pakai harness/model lain). Ganti `model_api` ke target `google-cloud/<id>` setelah generate artifacts **tidak** mendiskualifikasi.

**Rubrik Writeup (100 poin):**

| Kriteria | Poin | Inti yang dinilai |
|---|---|---|
| 1. Insight & Failure Analysis | 25 | Temuan non-obvious tentang agen engineering; kegagalan dev-set nyata (salah baca callout gambar, salah pasal kode, salah satuan, berhenti prematur); ablasi terkontrol ("tambah X, skor A→B"); ide yang gagal |
| 2. Engineering Reasoning | 25 | Bedah 1 tugas dev konkret: bandingkan jejak agen vs workflow insinyur berlisensi; di mana penalarannya kuat, di mana shortcut, skill domain apa yang membedakan lolos/gagal |
| 3. Cross-Model Generalizability | 15 | Uji 29 tugas dev dengan **minimal 2 model** (boleh lokal/open-weight/API pribadi), idealnya beda family; tabel perbandingan; perubahan apa yang membantu semua model vs satu model |
| 4. Efficiency & Scaling | 20 | Plot skor vs budget komputasi (call, token, runtime, verifikasi paralel); tandai titik plateau; estimasi headroom tersisa |
| 5. Clarity & Visuals | 15 | Ditulis untuk peneliti ML tanpa latar teknik sipil/mesin/elektrikal; temuan utama di atas; 3 gambar wajib; di bawah 2.000 kata |

**Top 100** lolos ke Stage 2. Entri juga bisa di-pre-screen di subset kecil tugas tersembunyi. Stage 1 murni gerbang kualifikasi — tidak menentukan juara.

### Stage 2 — Eksekusi tugas tersembunyi (penentu juara)

1. Evaluator clone commit → `install` sekali di container `debian:bookworm` (timeout 30 mnt, `/opt/harness` maks 2 GiB terkompresi) → smoke test (`serve` bind `0.0.0.0:$PORT` dalam 120 detik, tulis file tes, kirim `done`).
2. `artifacts/` (dev set) dinilai ulang + sampel dev acak di-run live. Gagal cek reproduksibilitas atau hard-code output = diskualifikasi.
3. Tiap finalis jalan **3× independen di semua 56 tugas tersembunyi** (168 run tugas). Per tugas: container terisolasi **2 CPU, 4 GB RAM**, read-only `/opt/harness`, writable 1 GB `/tmp` + `$HOME`, **batas 6 jam per tugas**, via WebSocket.
4. Penilaian: **checks** (grader Python deterministik: hitungan kuantitatif, geometri CAD/IFC, constraint), **rubric** (LLM judge **Claude Opus 5.5**, skala 0,0–1,0), **checks-judge** (keduanya). Tugas tanpa `done`/`error` (timeout/crash) = 0,0.
5. **Rumus skor tugas constraint:** `s = 0,4·p + 0,6·G·O'` — `p` = fraksi constraint terpenuhi; `G` = 1 hanya jika semua hard constraint (safety/feasibility) lolos (kalau tidak, skor mentok 0,4); `O'` = objektif desain vs baseline naive (1 hanya di certified bound).
6. **Juara = 3 teratas di Pareto frontier performa-biaya** (mean skor vs rata-rata biaya), dengan syarat **mean skor ≥ 0,138**. Ranking akhir ditentukan mean skor Stage 2. Seri: skor Writeup Stage 1 dulu, lalu timestamp submit Kaggle lebih awal.
7. Evaluator fault (Docker error, proxy mati, rate limit/outage endpoint sponsor) di-retry otomatis tanpa penalti. HTTP 400, crash agen yang tak pulih, dan timeout dihitung ke skor.

**Catatan penting:** semua skor + biaya finalis dipublikasikan. Registrasi/submit langsung di ple-bench.com sudah **ditutup** — semua entri resmi hanya lewat **Kaggle Writeups**.

---

## 3. Harness — cara kerja

### Arsitektur

```
serve.py (server WebSocket, container sendiri)
   <-- websocket --> evaluator --> mengeksekusi request --> task container (file proyek, tanpa internet)
   +-- egress proxy --> hanya API model (tidak ada host lain)
```

Yang di-submit **bukan file prediksi**, melainkan **repo**: `submission.yaml` (deklarasi model + perintah start) + `serve.py` (server WebSocket) + `artifacts/` (hasil 29 tugas dev).

### Protokol serve v1 (JSON frame, maks 16 MiB/frame)

Evaluator membuka koneksi, kirim pesan `task`: instruksi verbatim, `workdir` (`/app`), limit (`agent_timeout_sec` = 21.600 = 6 jam, `exec_timeout_sec` = 600, `max_output_bytes` = 100 KB, `max_write_bytes` = 10 MB), dan daftar `mcp_servers` (biasanya kosong).

Harness membalas dengan request (maks **8 bersamaan**):

| Request | Fungsi |
|---|---|
| `exec` | Jalankan `bash -c <perintah>` di task container (subshell baru tiap call; `cd`/env tidak terbawa). Timeout default 120 dtk, maks 600 dtk; timeout → `exit_code` 124 |
| `read_file` / `write_file` | Transfer file base64, maks 10 MB per call (write besar = beberapa call `append: true`); `write_file` bikin parent dir otomatis |
| `http` | Request HTTP ke MCP server lokal task (Streamable HTTP, JSON-RPC: `initialize`, `tools/list`, `tools/call`); katalog tool bisa ~500 KB; redirect tidak diikuti |
| `log` / `usage` | Satu arah: log baris + laporan token per model call |
| `done` / `error` | Akhiri tugas; `final_message` dibaca grader rubric — tulis ringkasan jelas apa yang dihasilkan dan di mana filenya |

**Aturan keras:** >20 frame malformed per tugas = tugas berakhir; frame >16 MiB = berakhir; server tidak terima koneksi dalam 120 detik = gagal; koneksi egress idle 30 menit ditutup (stream call model yang panjang!); proses background `env -i` tidak ikut dimatikan saat grading — matikan sendiri sebelum `done`. Saat timeout habis, evaluator kirim `cancel` + beri 10 detik untuk kirim `done` terakhir.

**Format deliverable yang grader baca langsung:** `.txt/.md/.csv/.json/.yaml/.py/.html/.xml`, Office (`.docx/.xlsx/.pptx`), `.pdf`. Format biner lain (`.odt` dsb.) hanya tercatat nama + ukuran.

### submission.yaml (maks 16 KiB)

```yaml
name: my-harness            # 2–39 karakter [a-z0-9-]
model_api: google-cloud/claude-opus-5-5
install: |-                # opsional, sekali saat build sebagai root + internet, 30 mnt
  uv venv --python 3.12 /opt/harness/venv && uv pip install -r {src}/requirements.txt
serve: /opt/harness/venv/bin/python {src}/serve.py   # wajib, {src} + {port}/$PORT
env:                        # opsional, string non-secret; TIDAK boleh ada key
  LOG_LEVEL: "info"
```

`install` wajib pasang semua di bawah `/opt/harness` (apt-get tidak terbawa ke container serve; jangan `python3 -m venv`, pakai `uv venv`). Repo di-clone anonim (tanpa LFS/kredensial); submodule harus `https://` publik.

### Model yang disponsori (11, semua via proxy evaluator)

| `model_api` | Model |
|---|---|
| `google-cloud/gemini-4-argon` | Gemini 4 Argon |
| `google-cloud/gemini-4-carbon` | Gemini 4 Carbon *(tambah pasca-launch)* |
| `google-cloud/gemini-4-neon` | Gemini 4 Neon *(tambah pasca-launch)* |
| `google-cloud/gemini-4-hydrogen` | Gemini 4 Hydrogen *(tambah pasca-launch)* |
| `google-cloud/gemini-3.8-flash` | Gemini 3.8 Flash |
| `google-cloud/gemini-3.1-pro-preview` | Gemini 3.1 Pro (preview) |
| `google-cloud/gemma-4-26b` | Gemma 4 26B A4B |
| `google-cloud/claude-opus-5-5` | Claude Opus 5.5 |
| `google-cloud/gpt-oss-120b` | gpt-oss 120B |
| `google-cloud/glm-5.2` | GLM 5.2 |
| `google-cloud/llama-4-maverick` | Llama 4 Maverick 17B 128E |

Semua dukung tool calling + streaming, semua pakai nama variabel env yang sama (`MODEL_BASE_URL`/`OPENAI_BASE_URL`, `ANTHROPIC_BASE_URL`, `GOOGLE_GEMINI_BASE_URL` + key) sehingga ganti model tidak butuh ubah kode. Di evaluasi, key hanya berlaku untuk model yang dideklarasi (model lain → 403). **Dev lokal:** rute resmi `google-cloud` butuh proxy LiteLLM + proyek GCP sendiri (berbayar) — ATAU proxy LiteLLM/OpenAI-compatible apa pun yang melayani nama model itu (mis. arahkan `claude-opus-5-5` ke key Anthropic sendiri, `gemini-4-*` ke key Gemini sendiri). Dev lokal juga boleh `openai/<model>`, `anthropic/<model>`, `gemini/<model>`, `openai-compatible/<model>` (model sendiri via vLLM/dll.) — tapi entri begitu tidak diterima untuk submit.

**Perilaku model yang wajib diketahui (dari docs):** default reasoning = tertinggi (Claude/GLM `max`, Gemini/gpt-oss `high`); atur `reasoning_effort` eksplisit untuk level lebih rendah. Gemini 4 Argon: thinking level `low/medium/high` via `reasoning_effort`; JANGAN kirim `thinkingBudget` (400). Claude Opus 5.5: JANGAN set `temperature/top_p/top_k/budget_tokens`, `thinking: disabled`, atau forced `tool_choice` (400); `max_tokens` 32000 disarankan; cache prompt butuh breakpoint eksplisit (`cache_control` di system prompt + pesan terbaru). Provider-hosted tools (web search, code execution, dsb.) ditolak 400. Retry 429/timeout/5xx dengan backoff; JANGAN retry 400 tanpa ubah request.

### Kit & perintah (repo `google-research/ple`, lisensi Apache-2.0)

- `uv run python -m kit check <entry>` — validasi penuh lokal (submission.yaml → model → files → build → model → listen → smoke → MCP → cancel-opsional → artifacts). Cetak `ready to submit` hanya jika semua lolos + `model_api` google-cloud + repo Git bersih. **Butuh Docker daemon lokal** (remote `DOCKER_HOST` tidak didukung).
- `uv run python -m kit validate <entry>` — cek submission.yaml saja (**tanpa Docker**).
- `uv run python -m kit build / up / artifacts / models` — build bundle, jalankan server (cetak alamat `ws://`), review artifacts (**artifacts tanpa Docker**).
- `uv run python eval/run.py <entry> [--tasks id,id] [--trials N]` — jalankan + nilai 29 tugas dev, tulis `artifacts/`. Butuh Docker + Harbor 0.20.0 (+websockets) + token HF (dataset gated) + judge (`JUDGE_BASE_URL/KEY`, atau `MODEL_PROXY_*`, atau model entry sendiri; default judge `claude-opus-5-5`). `--regrade` untuk nilai ulang tanpa run ulang; `--no-export` untuk tidak menyentuh `artifacts/`.
- **Sample submissions (8 starter, semua di repo):** `minimal`, `plan-verify`, `node-protocol` (Node.js) — starter custom ringkas; `custom-openai`, `local-model` — harness full; `hermes-opus` (adapter Hermes Agent), `pi-opus` (adapter Pi), `agy-gemini` (adapter Antigravity CLI). Ada juga `sample_submissions/taskbridge.py` (implementasi protokol Python siap pakai).

### Fair play (pelanggaran = diskualifikasi)

Dilarang: hard-code jawaban / deteksi tugas spesifik; membaca grader atau `artifacts/` sendiri (disk, git history, network); bikin/edit `artifacts/` manual atau dengan harness/model lain; bypass egress proxy; web search (termasuk search tool provider) dan API eksternal; mengintip script grading; mengutak-atik container evaluasi; membocorkan prompt/file tugas test. `model_api` harus sama dengan model yang benar-benar dipanggil.

---

## 4. Dev set — 29 tugas (semua 360 menit)

**Per disiplin:** Mekanikal 7 · Struktural 4 · Sipil 9 · Elektrikal 9.
**Per jenis grading:** `checks` (deterministik) 12 · `rubric` (LLM judge) 14 · `checks-judge` 3.

| Tugas | Disiplin | Grading | Inti |
|---|---|---|---|
| data-hall-mep-routing | Mekanikal | checks | Routing MEP (cable tray, busway, chilled-water) bebas clash di data hall, output model IFC4 (`solution.py`) |
| data-hall-mep-routing-offset | Mekanikal | checks | Sama, grid struktural offset + 104 sprinkler head |
| fire-test-validation-memo | Mekanikal | rubric | Memo validasi simulasi ketahanan api vs data furnace test (Word) |
| fire-solve-convergence | Mekanikal | rubric | Disposisi atas simulasi api non-converging |
| les-mesh-resolution | Mekanikal | rubric | Basis resolusi mesh simulasi LES fire (tutup peer-review) |
| heat-rejection-life-cycle-cost | Mekanikal | checks | Pengganti heat rejection condenser-water + life-cycle cost |
| cooling-water-flush-plan | Mekanikal | checks | Rencana cleaning/flushing/passivation cooling-water |
| eor-review-corrections | Struktural | checks-judge | Revisi gambar dari markup engineer-of-record, 2 bid package |
| wind-diaphragm-shear | Struktural | checks | Hitung wind roof-diaphragm shear + shear-wall |
| seismic-diaphragm-shear | Struktural | checks | Hitung seismic diaphragm shear sepanjang load path |
| roof-deck-design | Struktural | checks | Desain steel roof deck (gage, fastener, kapasitas diafragma) |
| foundation-strategy | Sipil | checks-judge | Spread footing vs aggregate pier, 6 pad + design basis + schedule |
| landscape-sheet-revision | Sipil | rubric | Revisi gambar landscape (street-tree) untuk resubmittal |
| data-center-site-model | Sipil | checks | Layout kampus data center 2 fase sebagai model IFC |
| engineers-estimate-check | Sipil | rubric | Audit estimasi engineer sebelum ke surety broker |
| footing-settlement-verification | Sipil | rubric | Verifikasi settlement footing di tanah liat (memo) |
| frame-extension-method | Sipil | checks | Paket method steel frame extension di atas lantai hunian |
| fill-compaction-acceptance | Sipil | rubric | Keputusan terima/tolak compaction testing fill |
| shoring-design-verification | Sipil | rubric | Verifikasi desain shoring revisi vs groundwater |
| emergency-spillway-check | Sipil | rubric | Cek emergency spillway basin vs plan-check comment |
| solar-supplemental-review | Elektrikal | rubric | Memo supplemental interconnection review solar |
| solar-witness-test-package | Elektrikal | rubric | Scope + jadwal witness-test solar municipal |
| mv-conveyance-study | Elektrikal | checks | Studi conveyance + cost workbook 7 sirkuit 13,8 kV |
| data-hall-device-takeoff | Elektrikal | checks | Takeoff perangkat listrik + priced BoM |
| division-26-specifications | Elektrikal | checks | Spesifikasi Division 26 untuk fasilitas Army |
| pre-application-capacity-response | Elektrikal | rubric | Respons utilitas atas kapasitas feeder |
| permission-to-operate-memo | Elektrikal | rubric | Memo permission-to-operate PV site |
| backfeed-energization-reply | Elektrikal | rubric | Balasan soal energization backfeed solar |
| lv-cable-sizing | Elektrikal | checks-judge | Cable schedule LV (voltage drop, ampacity, cost) |

Dataset: `google/physical-engineerings-last-exam` di Hugging Face (**gated** — butuh akun + accept terms + read token), revisi `b3857a3f…`. Deliverable tiap tugas didefinisikan di `eval/dev_set.yaml`. 12 tugas rubric jalan di "world environment" (image Docker ~17 GB, build pertama lama).

**Catatan lapangan (Norwin Yu, 5 tugas dev, mean 0,38, ¥0,49/tugas):** (1) memangkas budget per tugas ke 1/3 **tidak** menurunkan skor; (2) menulis ulang dokumen proyek jadi ringkasan terstruktur yang bisa dibaca model (**`digest.py`**) menaikkan partial score ~20%; (3) semua varian self-check model **tidak membantu** (0 / negatif). Tool kuncinya: `digest.py` (scan workdir → 1 ringkasan terstruktur) + `lookup.py` (BM25 per paragraf atas semua PDF/DOCX/MD, di-cache). Struktur skor `0,4·partial + 0,6·[semua hard gate lolos]·objective` — artinya **hard gate yang gagal memangkas skor jadi maks 0,4 per item**, jadi cek constraint itu segalanya.

---

## 5. Perbandingan dengan Gemma (ponai)

### Yang bisa dipakai ulang dari ponai

- **Disiplin agent loop:** baca → pikir → aksi → verifikasi; edit gate (cek sebelum retry, deteksi "sudah diterapkan"); probe gate (cek murah sebelum call mahal); scrubber/check deterministik; budget call/token/waktu ketat; verifikasi independen 2×.
- **Kontrol biaya:** budget token per tugas, backoff 429/503, retry disiplin, pelacakan usage (PLE punya frame `usage` eksplisit — pemetaan langsung).
- **Harness-first, tanpa graph tools:** filosofi yang sama dengan yang PLE nilai (verification loop + integrasi tool, bukan bungkus prompt).
- **Rigor validasi lokal:** pola scrubber / edit-gate / Stage B-C ponai bisa diadaptasi jadi cek deliverable sebelum `done`.
- **Pengalaman Kaggle:** kernel, alur submit, tim solo; plus **Antigravity dan Hermes punya adapter sample resmi** (`agy-gemini`, `hermes-opus`) — dua konsultan tim sudah punya titik start kelas satu.
- **Model:** Gemini 4 Neon (reviewer kode tim, terkuat di Pro) kini model sponsor resmi; Gemma 4 26B juga sponsor (dipakai ponai sebagai stand-in validasi).

### Yang beda total (jangan bawa asumsi Gemma)

| | Gemma (ponai) | PLE |
|---|---|---|
| Yang di-submit | 1 file kernel Python (Kaggle) | Repo GitHub + `serve.py` + `submission.yaml` + `artifacts/` + Writeup Kaggle |
| Eksekusi | Agen jalan di dalam kernel, akses file langsung | Agen = server WebSocket; evaluator yang eksekusi request di container tugas terpisah; maks 8 request bersamaan |
| Penilaian | Biner (resolved / tidak), 12 jam TOTAL tugas hidden | Skor parsial 0,0–1,0 per tugas; 6 jam PER tugas; 3 run; biaya masuk ranking (Pareto) |
| Domain | Perbaiki bug Python (kode + test) | Deliverable engineering: gambar PDF, CAD IFC/DXF, spreadsheet, memo Word, perhitungan solver |
| Model | 1 model kompetisi (gemma-4-31b-it) | Pilih 1 dari 11 sponsor; rubrik wajib uji ≥2 model; judge = Claude Opus 5.5 |
| Writeup | Tidak ada | Stage 1 ADALAH writeup (2.000 kata + 3 gambar) — gerbang ke Stage 2 |
| Biaya | Tidak dihitung | Menentukan juara (Pareto performa-biaya) |
| Tool baru yang wajib dibangun | — | Ekstrak teks/tabel PDF, parsing IFC/DXF, baca/tulis spreadsheet, cek geometri CAD, retrieval BM25 atas dokumen proyek, digest dokumen, handling satuan, kalkulasi engineering, klien MCP (Streamable HTTP) |
| Ketergantungan 503 | Blokir total (model tunggal, free-tier) | **Tidak blokir dev lokal** (boleh model apa pun, key sendiri); Stage 2 pakai key evaluasi dari Google |

---

## 6. Kendala lokal di VM ini (dicek langsung 26 Nov 2026)

- **Docker TIDAK ADA** (`docker: command not found`). Akibat: `kit check` penuh + `eval/run.py` tidak bisa jalan di VM ini. Yang bisa tanpa Docker: `kit validate` (cek submission.yaml) dan `kit artifacts` (review artifacts). Opsi: (a) coba install Docker di VM (VM jalan sebagai root; belum teruji apakah daemon bisa hidup tanpa systemd/cgroup penuh), (b) jalankan harness tanpa container (`serve.py` langsung + mode `--url` untuk debug), (c) pakai mesin lain.
- **`uv` TIDAK ADA** — bisa di-install (curl/pip), ringan.
- **CPU/RAM di bawah spek:** VM ~4 CPU / 7 GB RAM; panduan eval: 6 CPU + 16,25 GB per slot tugas (mesin 8 CPU = 1 tugas sekali jalan). Dev run lokal akan serial + lambat. Total worst-case 29 tugas × 6 jam = 174 jam jika serial (realistis jauh lebih kecil, tapi tetap besar).
- **Disk:** butuh ~10 GB untuk base image + ~17 GB world image rubric + ruang tugas. Cek ruang kosong sebelum download.
- **Dataset HF gated:** butuh akun Hugging Face + accept terms + read token (`HF_TOKEN`). Belum ada akun — perlu dibuat user.
- **Tanpa proyek GCP / billing Vertex:** rute lokal resmi `google-cloud` butuh proyek GCP sendiri (berbayar). Jalan pintas: proxy LiteLLM dengan key sendiri (key Gemini sudah ada — proyek `gemma-agent` + key lama; key Claude API tidak ada, hanya chat browser gratis) atau `gemini/<model>` untuk dev lokal, lalu ganti `model_api` ke `google-cloud/gemini-4-neon` saat submit (diperbolehkan eksplisit).
- **Judge lokal:** default judge Claude Opus 5.5 — tanpa key Claude API, judge lokal harus pakai model lain (hasil hanya aproksimasi; organizer yang re-score artifacts dengan judge resmi).

---

## 7. Rencana awal — cicilan pertama (berurutan)

1. **Repo + template (tanpa Docker, bisa sekarang):** copy `sample_submissions/minimal` (atau `plan-verify`) ke repo baru `my-harness` (user buat repo di GitHub via HP, seperti biasa); pasang `kit validate` sampai lolos. Pilih starter setelah baca `minimal` vs `plan-verify`.
2. **Akses dataset:** user buat akun Hugging Face → accept terms dataset `google/physical-engineerings-last-exam` → buat read token → simpan sebagai `HF_TOKEN` (env file di luar repo). Download 1 tugas dev, pelajari format folder + deliverable + grader-nya.
3. **Keputusan Docker:** coba install Docker di VM; kalau gagal, tetapkan jalur tanpa-container (serve.py langsung + `--url`) untuk iterasi, dan cari mesin lain untuk `kit check`/`eval/run.py` penuh.
4. **Pilot 2 tugas:** 1 `checks` (mis. `roof-deck-design` — hitungan murni) + 1 `rubric` (mis. `footing-settlement-verification` — memo). Bangun `digest.py` + `lookup.py` ala Norwin Yu (terbukti +20%) sebelum menambah fitur lain.
5. **Matriks model lokal:** uji pilot di 2 model — `gemini-4-neon` (key Gemini yang ada) dan satu lagi (mis. `gemma-4-26b` via API atau open-weight lokal) — untuk memenuhi rubrik kriteria 3 sejak awal.
6. **Kerangka writeup sejak hari pertama:** catat setiap kegagalan dev-set + ablasi (skor A→B) karena Stage 1 butuh itu; 3 gambar (arsitektur, skor-vs-biaya, breakdown kegagalan) dibangun dari data run nyata, bukan di akhir.
7. **Target model Stage 2 (keputusan belakangan, setelah data):** kandidat awal `google-cloud/gemini-4-neon` (kuat di coding, sudah dikenal tim) vs `google-cloud/claude-opus-5-5` (skor paper tertinggi 50,6% tapi termahal — hanya menang jika masuk Pareto). Keputusan pakai data skor-vs-biaya dev set sendiri.

**Jadwal realistis:** Gemma freeze 1 Des → submit 2 Des; Aevum 11 Des; Token Radar 14 Des; Cortensor 19 Des. Jendela build PLE yang realistis: **3 Des 2026 – 5 Jan 2027 (~4 minggu, solo)**. Cicilan 1–3 di atas bisa jalan di sela Gemma karena tidak butuh model 31B.

---

## 8. Risiko

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Docker tidak bisa jalan di VM | `kit check` + `eval/run.py` tidak bisa lokal | Coba install; fallback serve.py langsung + `--url`; cari mesin lain untuk cek penuh |
| Spek VM di bawah panduan eval | Dev run lambat/serial; world image 17 GB | Uji subset tugas dulu; paralel minimal; pantau disk |
| Tanpa GCP project | Rute lokal `google-cloud` resmi tertutup | LiteLLM + key sendiri; `gemini/<model>` untuk dev; ganti `model_api` saat submit |
| Tanpa key Claude API | Judge lokal bukan Opus 5.5; skor dev hanya aproksimasi | Judge pakai model Gemini; organizer re-score dengan judge resmi |
| Gap domain engineering | Agen salah baca gambar/tabel kode/satuan → hard gate gagal → skor mentok 0,4 | `digest.py` + `lookup.py` + cek constraint eksplisit sebelum `done`; prioritaskan tugas `checks` dulu |
| Token burn (27 jt token/tugas di paper) | Biaya dev lokal membengkak | Budget per tugas ala Norwin Yu (1/3 budget tanpa turun skor); probe gate; cap call |
| Writeup dianggap remeh | Gagal Top 100 walau skor dev bagus | Bangun writeup + 3 gambar dari data run nyata sejak awal; uji 2 model |
| Tabrakan jadwal (Gemma/Aevum/Token Radar/Cortensor) | Waktu build PLE terpotong | PLE dicicil setelah Gemma freeze; Cortensor sudah kehalang 503 — PLE didahulukan |
| Repo harus publik saat tutup + GitHub App | Perlu user buat repo di HP + tambah ke App | Sama seperti repo sebelumnya; jangan taruh key di repo (kit check menolak) |

---

## 9. Sumber

- Halaman kompetisi: https://www.kaggle.com/competitions/physical-engineerings-last-exam/
- Repo kit + docs: https://github.com/google-research/ple (clone lokal: `~/workspace/ple-hackathon/ple-kit/`, shallow, hanya dibaca — JANGAN jalankan kode di dalamnya tanpa cek risiko eksekusi)
- Paper: arXiv 2610.30537 — https://arxiv.org/abs/2610.30537
- Dataset (gated): https://huggingface.co/datasets/google/physical-engineerings-last-exam
- Situs benchmark: https://ple-bench.com
- Catatan lapangan: https://norwinyu.github.io/en/blog/agent-harness-measured.html
- Ringkasan pihak ketiga: https://devgrantsdaily.com/items/2026-11-22-kaggle-physical-engineerings-last-exam/
