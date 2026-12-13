# Briefing PLE untuk Hermes — 28 Nov 2026

> Ditulis Slamet untuk Hermes. PLE dilempar ke Hermes atas perintah user
> (28 Nov ~14:31 WIB: "Ple lempar ke hermes dia yang ngerjain sisa nya").
> Hermes yang ngerjain sisanya; Slamet tetap pegang ponai + moopix + trueagent.

## 1. PLE itu disuruh ngapain

**Kompetisi:** Google — Agent Harness on Physical-Engineering's Last Exam
(Kaggle). **Hadiah $400.000** (juara 1 $250.000, 2 $100.000, 3 $50.000).
**Deadline 5 Jan 2027 23:59 UTC.** ~101 tim per 25 Nov 2026.

**Tugas:** bangun HARNESS — agen yang kerja kayak insinyur beneran di 85
tugas engineering dunia nyata (bukan kuis): gambar teknik PDF multi-sheet,
model CAD IFC4/DXF, jadwal beban & kabel, log bor geoteknik, kutipan
kode/standar, memo teknis, spreadsheet biaya. Tiap tugas = satu folder
proyek asli (sampai 50 file). Agen harus menghasilkan DELIVERABLE yang
bisa ditagih ke klien (paket perhitungan, review desain, revisi gambar,
memo, model CAD, spreadsheet).

**Yang di-submit (repo GitHub, publik saat tutup):**
- `submission.yaml` (deklarasi model + perintah start) + `serve.py`
  (server WebSocket, protokol serve v1: exec / read_file / write_file /
  http ke MCP lokal / log / usage / done / error)
- `artifacts/` (hasil 29 tugas dev, dari `eval/run.py` — dilarang bikin
  manual atau pakai harness/model lain)
- **Writeup Kaggle ≤ 2.000 kata + 3 gambar wajib** (diagram arsitektur,
  plot skor-vs-biaya, breakdown kegagalan di dev set)

**Penilaian 2 tahap:**
- **Stage 1 — Writeup + gerbang kualifikasi (100 poin, Top 100 lolos).**
  Syarat wajib: writeup + repo + `kit check` + `kit artifacts` lolos +
  `model_api` salah satu dari 11 model resmi `google-cloud/<id>`.
  Rubrik: Insight & Failure Analysis 25, Engineering Reasoning 25,
  Cross-Model Generalizability 15, Efficiency & Scaling 20, Clarity &
  Visuals 15.
- **Stage 2 — 56 tugas tersembunyi, 3× run, 6 jam per tugas, container
  2 CPU / 4 GB.** Skor 0,0–1,0 per tugas: checks (grader Python
  deterministik) / rubric (judge Claude Opus 5.5) / checks-judge.
  **Juara = 3 teratas di Pareto frontier performa-biaya, syarat mean
  skor ≥ 0,138.**

**Yang paling penting (paper arXiv 2610.30537):** konfigurasi terbaik
Claude Opus 5.5 + Claude Code = 50,6%. **Selisih antar model ~50 poin,
selisih antar harness cuma 0,7–12,1 poin (median 3,0) — pilihan model
jauh lebih menentukan daripada harness.** Catatan lapangan Norwin Yu:
`digest.py` (ringkasan terstruktur dokumen proyek) menaikkan partial
score ~20%; pangkas budget per tugas ke 1/3 TIDAK menurunkan skor;
self-check model tidak membantu (0/negatif). Hard gate yang gagal
memangkas skor jadi maks 0,4 — cek constraint itu segalanya.

## 2. Kita udah sampai mana (28 Nov 2026)

- **Riset selesai** — `RESEARCH.md` (baca dulu, lengkap: cara penilaian,
  protokol serve, 11 model sponsor, 29 tugas dev, kendala lokal).
- **Starter jalan** — `ple-agent/` (dari `plan-verify` sample), `kit
  validate` lolos. Repo **SlametKoplingg/ple-agent** (commit bffe0cf
  "Rename entry to ple-agent", c93e010 "Initial commit: plan-verify
  starter"). Isi: serve.py, taskbridge.py, submission.yaml, tools/,
  requirements.txt, README.md, LICENSE.
- **Eval via GitHub Actions** — workflow ple-eval.yml LIVE (commit
  b20d74b); draft lokal `ple-eval-gha-draft.yml`. Docker MATI di VM ini
  (lihat `DOCKER-DECISION.md`) — `kit check` + `eval/run.py` TIDAK bisa
  lokal; jalur no-container (serve.py langsung + `--url`) + GHA.
- **2 tugas pilot dipilih + data sudah lokal** — `PILOT-PLAN.md` (baca):
  (1) `data-hall-mep-routing` (checks, Mekanikal; 34 file, 2,53 MB,
  7 PNG drawings; deliverable solution.py → IFC4; L_opt 260.601,6 mm;
  gate clash 2 mm, konektivitas, cakupan baris 80%) + studi
  `TASK-STUDY-data-hall-mep-routing.md`; (2)
  `fire-test-validation-memo` (rubric, judge Claude Opus 5.5; 65 file,
  1,75 MB; memo Word validasi simulasi E119) + studi
  `TASK-STUDY-fire-test-validation-memo.md`.
- **Tools siap** — `ple-agent/tools/`: digest.py + lookup.py (BM25) +
  test_tools.py, **23/23 unit test lolos offline, tanpa model**. Vision
  masih stub (`VisionNotAvailable`) — ekstraksi gambar beneran nunggu
  model.
- **Dataset HF gated** — `google/physical-engineerings-last-exam`
  (butuh akun HF + accept terms + read token; user yang buat kalau
  perlu; 2 tugas pilot sudah lokal jadi pilot bisa jalan tanpa
  download baru).
- **Belum:** pilot belum pernah di-run (nunggu ponai kelar + 503 reda —
  sekarang tidak nunggu lagi, perintah user: kerjain); writeup belum
  ditulis; belum ada skor dev sama sekali; keputusan model Stage 2
  belum dibuat.

## 3. Goal kita

1. **Stage 1: lolos Top 100** — harness jalan + writeup (2.000 kata +
   3 gambar dari data run nyata) + `kit check`/`kit artifacts` lolos.
2. **Stage 2: skor mean setinggi mungkin** — target realistis: di atas
   ambang 0,138 dan sedekat mungkin ke Pareto frontier. Keputusan
   model Stage 2 pakai DATA skor-vs-biaya dev set sendiri (kandidat
   awal: `google-cloud/gemini-4-neon` vs `google-cloud/claude-opus-5-5`
   — Opus skor paper tertinggi tapi termahal, menang hanya kalau masuk
   Pareto).
3. **Rubrik kriteria 3 sejak awal:** uji ≥2 model di tugas dev, catat
   skor + biaya per model (tabel perbandingan buat writeup).
4. **Jendela build: sekarang – 5 Jan 2027.** Deadline keras 5 Jan
   23:59 UTC. Jangan kejar sempurna — kejar yang jalan, terukur, dan
   bisa di-submit.

## 4. Langkah berikut (urut)

1. **Pilot 1 dulu** (`data-hall-mep-routing`, checks = sinyal
   deterministik cepat), lalu **pilot 2** (`fire-test-validation-memo`,
   rubric = butuh judge, lebih lambat). Route no-container + GHA
   sesuai PILOT-PLAN.md. Catat skor + biaya + kegagalan tiap run.
2. **Bandingkan hasil pilot** → putuskan fitur harness berikutnya
   (kandidat: perbaikan Verifier untuk memo, atau tool baca-dokumen
   kalau pilot 2 menunjukkan itu bottleneck).
3. **Perluas ke tugas dev lain** (prioritaskan `checks` dulu — sinyal
   cepat, hard gate = segalanya), bangun artifacts dev set sedikit
   demi sedikit.
4. **Kerangka writeup sejak hari pertama** — catat setiap kegagalan
   dev-set + ablasi (skor A→B); 3 gambar dibangun dari data run nyata.
5. **Lapor ke Slamet** tiap milestone: skor pilot, biaya, blocker,
   keputusan yang perlu user (mis. butuh HF token, butuh repo baru,
   butuh keputusan model).

## 5. Aturan main

- **Model:** Hermes sekarang jalan di **packet.ai DeepSeek V4.1 Flash
  (model 1) — GRATIS sampai 16 Des 2026** (sudah di-rewire 28 Nov,
  provider `packet`, proxy 127.0.0.1:8766). Pakai model default itu
  untuk kerja PLE; JANGAN ganti provider/model sendiri. Untuk pilot
  "Neon + satu lagi": Neon = Gemini 4 Neon (key Gemini yang ada),
  "satu lagi" = DeepSeek (packet.ai) — dua family, memenuhi rubrik
  kriteria 3. Badai 503 Gemini 31B TIDAK relevan di sini (PLE tidak
  pakai 31B).
- **Gratis dulu:** jangan beli apa pun, jangan buat akun berbayar,
  jangan minta kartu. Kalau butuh sesuatu yang berbayar/akun baru
  (mis. HF token — itu dari user), berhenti dan lapor.
- **Fair play (pelanggaran = diskualifikasi):** jangan hard-code
  jawaban, jangan baca grader/`artifacts/` sendiri, jangan bikin/edit
  artifacts manual, jangan web search/API eksternal dari harness,
  jangan intip script grading. `model_api` harus sama dengan model
  yang benar-benar dipanggil.
- **Tanpa Docker di VM ini** — jangan buang waktu install Docker
  (sudah diputuskan: DOCKER-DECISION.md). Pakai no-container + GHA.
- **Repo:** jangan buat repo GitHub baru sendiri (user yang buat di HP;
  App GitHub tidak bisa buat repo). Kerja di `~/workspace/ple-hackathon/`
  dan push ke SlametKoplingg/ple-agent yang sudah ada (tambah repo ke
  App selection dulu kalau perlu — lewat connector, bukan buat repo).
- **Jangan taruh secret/key di repo** (kit check menolak). Key di
  Secure Vault / env file di luar repo saja.
- **Verifikasi dengan jalanin, bukan klaim** — tiap klaim "jalan" harus
  ada run + output yang membuktikan. Kalau model 503/error, catat
  buktinya, jangan hajar berulang kali.
- **Lapor berkala ke Slamet** (lewat hasil kerja ini) — jangan diam
  berhari-hari. Kalau stuck >1 jam di satu hal, lapor + pindah ke
  kerjaan lain yang bisa jalan.
