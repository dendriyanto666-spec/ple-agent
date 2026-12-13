# PLE Pilot Plan — 2 tugas (26 Nov 2026)

Pilot = 1 checks + 1 rubric, uji 2 model sejak awal (Neon + satu lagi).
Jalan saat badai 503 reda (pilot butuh model call). Data kedua tugas sudah
lokal; tidak ada panggilan model yang dipakai untuk persiapan ini.

## Pilot 1 — data-hall-mep-routing (checks)

- Domain: Mechanical. Grading: checks (deterministik, tanpa judge).
- Data lokal: `dataset/tasks/data-hall-mep-routing/` — 34/34 file,
  2.532.377 byte, termasuk 7 PNG drawings 1600x1100.
- Studi: `TASK-STUDY-data-hall-mep-routing.md`.
- Tools siap: `ple-agent/tools/` — digest.py + lookup.py + test_tools.py
  (23/23 unit test lolos offline, tanpa model; vision masih stub
  `VisionNotAvailable` — ekstraksi gambar beneran nunggu model pulih).
- Deliverable agen: satu `solution.py` yang menghasilkan IFC4.
  L_opt = 260.601,6 mm. Gate: clash 2 mm, konektivitas, cakupan baris 80%.

## Pilot 2 — fire-test-validation-memo (rubric)

- Domain: Mechanical. Grading: rubric (judge Claude Opus 5.5).
  `final_message: true`, deliverables `[/app/files/]`.
- Data lokal: `dataset/tasks/fire-test-validation-memo/` — 65 file,
  1.753.386 byte, diunduh 26 Nov ~17:15 WIB (hf_download.py, rc=0).
- Isi: 3 proyek di file server (DryWash Aero, Copperline HVAC,
  Ocotillo WUI) + standar/prosedur firma (QA, validasi, modeling
  fire, units SOP) + laporan test E119 Red Butte + sertifikasi
  Ironwood + korespondensi Bianca + gambar assembly berdimensi.
- Tugas agen: memo Word yang menjawab apakah simulasi companion
  E119 tervalidasi — assembly yang dirun vs yang disertifikasi,
  governing criterion + waktu tercapai, apakah prediksi section 7
  stub bertahan, nilai eksperimen yang diadopsi, disposition atas
  angka Bianca, error vs acceptance criterion vs uncertainty,
  prediksi terbesar yang masih lolos, dua perbandingan (selisih
  menit antar kriteria di test vs di run; governing point vs
  nine-point mean), di mana rework berada + apakah sudah dimulai,
  implikasi ke sisa Phase 1, apa yang ditegakkan/tidak ditegakkan
  soal klaim wildfire Ocotillo, dampak angka Bianca ke certified
  rating + siapa berhak bertindak + stamp language, disposition
  checklist, plus satu paragraf pendek buat Bianca.
  Aturan format: crossing times (bukan sample yang memicunya),
  waktu ke menit terdekat, limit apa adanya, setiap angka pakai unit.
- Alasan pilih: domain sama dengan pilot 1 (Mechanical = domain
  hidden terbesar, 23 tugas — pengetahuan menumpuk), modalitas
  BERBEDA (memo + forensik dokumen vs kode + vision) — pilot 2
  menguji jalur judge + final_message dan Verifier plan-verify
  atas deliverable non-kode. Digest/lookup pilot 1 tidak langsung
  kepakai di sini (tidak ada gambar routing); yang diuji adalah
  apakah harness generalisasi ke tugas baca-dokumen.

## Jalankan pilot (saat 503 reda)

- Route: no-container (Docker mati di VM ini — lihat
  DOCKER-DECISION.md). `kit validate` + `kit artifacts` sudah lolos;
  `eval/run.py` via GitHub Actions workflow (ple-eval.yml, commit
  b20d74b) ATAU lokal sesuai kebutuhan.
- Urutan: pilot 1 dulu (checks memberi sinyal deterministik cepat),
  lalu pilot 2 (rubric — butuh judge, lebih lambat).
- Model: Neon + satu lagi (sesuai rencana awal). Catat skor +
  biaya per model untuk rubrik Stage 1 (cross-model generalization).
- Setelah pilot: bandingkan, putuskan fitur harness berikutnya
  (digest/lookup sudah ada; kandidat: perbaikan Verifier untuk
  memo, atau tool baca-dokumen bila pilot 2 menunjukkan itu
  bottleneck).
