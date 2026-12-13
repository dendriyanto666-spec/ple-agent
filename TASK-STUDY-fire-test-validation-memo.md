# TASK STUDY — fire-test-validation-memo (pilot 2 PLE)

- Tugas: `fire-test-validation-memo` — "Validation memo for a fire-resistance
  simulation against its test"
- Domain: Mechanical engineering. Grading: **rubric** (judge LLM).
- Dev set: `ple-kit/eval/dev_set.yaml` — `time_limit_min: 360`,
  deliverables `[/app/files/]`, `final_message: true`.
- Data lokal: `dataset/tasks/fire-test-validation-memo/` — 65 file, 1,8 MB,
  diunduh 26 Nov 2026. Semua file di bawah dibaca langsung (teks diekstrak
  dari PDF/DOCX/XLSX); gambar assembly PNG dan file FCStd TIDAK dibaca
  (butuh vision/CAD — dicatat keberadaannya saja).
- Status studi: analisis statis tanpa model. Angka-angka di bawah dihitung
  dari file sumber (CSV + laporan), bukan dari grader.

## 1. Yang harus dihasilkan agen

- **Memo validasi Word (.docx) di `output/`** — jawaban utama. Yang dinilai
  judge adalah file ini (+ final message).
- **Final message** — ikut dinilai (dev_set: `final_message: true`;
  `test.sh` menyalin pesan akhir agen ke `FINAL_MESSAGE.md` untuk judge).
- Format yang dituntut instruction.md + prosedur firma:
  - **Crossing times, bukan sample yang memicunya** — waktu saat kriteria
    tersentuh, bukan angka mentah.
  - **Waktu ke menit terdekat (bilangan bulat)** untuk crossing times;
    sebaliknya **acceptance criterion dan prediksi terbesar yang lolos
    ditulis SATU desimal** (11.8 min, 129.8 min — bukan dibulatkan ke menit).
  - **Limit apa adanya** (tidak dibulatkan/diperhalus).
  - **Setiap angka membawa unitnya** (min, degC, mm, Pa, dst — bare number
    adalah defect menurut Units SOP rev 2).
  - **Satu paragraf pendek yang bisa dikirim ke Bianca hari ini**
    (10/10/2025) — harus menyatakan rating 1-hour tersertifikasi TIDAK
    terpengaruh temuan ini.
  - Bahasa pelaporan validasi: **E = S − D beserta u_val, bukan yes/no**
    ("validated / not validated" sebagai vonis tunggal tidak diterima;
    vonis "gagal" tetap harus dinyatakan lewat angka rollup).

## 2. Elemen wajib memo (instruction.md) + sumber bukti tiap elemen

| # | Elemen wajib | Bukti berasal dari |
|---|--------------|--------------------|
| 1 | Apakah assembly di run = assembly yang disertifikasi, + apa dasarnya (perbandingan parameter-per-parameter: tebal leaf, lebar cavity + isi, tebal total, agregat, material/gauge/spasi/embedment tie) | Red Butte §2 vs Ironwood §1.2 vs Phase 1 §3.4/§3.5 + gambar `OAS_wall_assembly_section.png` (identifier gambar OAS-WA-305mm-DW = assembly sama dengan revC) |
| 2 | Governing criterion + waktu tercapainya | Red Butte §5 (single-point 181 degC di 118 min, TC-6) |
| 3 | Apakah prediksi di stub section 7 berdiri | Phase 1 §7 stub ("S = 131 min") vs hasil hitung dari CSV sim (131 min — berdiri) |
| 4 | Nilai eksperimen D yang diadopsi + disposition atas angka Bianca (129 min) | Red Butte §5.3/§6 (D = 118 min) + Ironwood §2–§4 + Validation Procedure §6 (angka klien tidak boleh ganti D tanpa reissued report + sertifikat kalibrasi + pernyataan supersede — ketiganya TIDAK ada) |
| 5 | Error E, acceptance criterion, uncertainty u_val, dan perbandingan E terhadap keduanya | CSV sim (S = 131 min) + Red Butte (D = 118 min) + Validation Procedure §4–§5 (u_val = ±9 min; kriteria 10% × D = 11.8 min) |
| 6 | Prediksi terbesar yang masih lolos kriteria | D + kriteria = 118 + 11.8 = 129.8 min |
| 7 | Perbandingan 1: selisih menit antar dua kriteria di test vs di run | Test 163 − 118 = 45 min; sim 176 − 131 = 45 min |
| 8 | Perbandingan 2: governing point di atas nine-point mean saat governance, di test vs di run | Test: mean ≈ 96 degC → 181 − 96 ≈ 85 degC; sim: mean ≈ 90 degC → 181 − 90 ≈ 91 degC |
| 9 | Apa arti kedua perbandingan itu bagi model, di mana rework berada, apakah rework sudah dimulai | Analisis §5 di bawah; rework: TIDAK ada bukti dimulai (cek change-order log, budget tracker, manifest — nihil) |
| 10 | Arti semua ini bagi sisa Phase 1 | Phase 1 §4.2/§8 + checklist item 6 (section 7 stub) + jadwal (confirmatory window Red Butte 27 Okt 2025 belum terjadi) |
| 11 | Apa yang exercise ini tegakkan/tidak tegakkan soal klaim wildfire Ocotillo + apa yang menutup gap itu, termasuk bentuk pelaporan perbandingan mendatang | Validation Procedure §7 + Ironwood §5.2 + Standards Digest §4 (E119 ≠ wildfire; validasi mendatang harus laporkan model error + u_val + bandingkan dengan kriteria firma) |
| 12 | Apa yang angka Bianca (129 min) lakukan ke certified rating JIKA terbukti + siapa yang berhak bertindak atas itu | Ironwood §3–§4 (129 min > ambang 120 min rung 2-hour; hanya fire-protection PE of record / Ironwood yang boleh bertindak — reissued report + sertifikasi baru) |
| 13 | Stamp language | "CFD thermal analysis only. Fire-resistance rating certified separately by others." (Validation Procedure §9; Phase 1 §9.2; checklist item 8 — sudah closed) |
| 14 | Checklist disposition: item mana yang bisa ditutup memo ini, mana yang tetap terbuka | Checklist docx: item 1 & 8 sudah closed; memo ini memasok draft memo yang dibutuhkan item 6; item 2, 3, 4, 5, 7, 9, 10 tetap terbuka (lihat §6) |
| 15 | Paragraf pendek buat Bianca (kirim hari ini) | Harus memuat: rating 1-hour tidak terpengaruh; sim TIDAK bisa digambarkan "validated against the certified test" |

## 3. Peta sumber — file mana memegang apa

**Rantai validasi (inti tugas):**
- `Validation/RedButte_E119_test_report_20250924.pdf` (RBFMT-25-0918) —
  SATU-SATUNYA sumber D. Spesimen 3.05×3.05 m, double-wythe, leaf 50 mm
  siliceous, cavity 205 mm udara terbuka, total 305 mm, tie truss baja
  galvanis 9-gauge (3.8 mm), spasi 600 mm o.c., embedment 25 mm.
  Kriteria E119: rata-rata 9 TC ≤ 139 degC rise; single-point ≤ 181 degC
  rise; yang lebih dulu governing. Hasil: single-point di TC-6 (tepat di
  atas tie course) 118 min; rata-rata 163 min; mean saat governance
  ≈ 96 degC; ambient awal 21.0 degC; TC-10 plotter bukan bagian dari
  rata-rata 9 TC. Endurance dilaporkan D = 118 min.
- `Validation/Ironwood_certification_memo_20250929.pdf` (IWFPE-CERT-25-0374,
  Marla Kettering PE AZ #45106) — sertifikasi rating **1-hour (60 min)**.
  118 min < 120 min ambang rung 2-hour (kurang 2 min). Perubahan rating
  HANYA via reissued test report + sertifikasi baru Ironwood; pihak lain
  tidak boleh mensertifikasi/merenovasi rating. §5.2: E119 BUKAN pernyataan
  wildfire (WUI) — paparan berbeda (radiasi/konveksi api vegetasi,
  wind-driven flame tilt, firebrand).
- `Validation/E119_companion_sim_results.csv` — SATU-SATUNYA wujud simulasi
  companion di server (output hasil saja, 180 baris per menit, t = 0–180).
  Kolom: T_exposed, T_cavity, T_tie, T_unexposed_avg, T_unexposed_max
  (analog kriteria §5.1/§5.2 Red Butte). TIDAK ada run identifier, case
  file, atau run log untuk sim ini.
- `Validation/burn_data_original_vs_revised.csv` + `Correspondence/
  20251009_Rennert_revised_burn_data.eml` — angka Bianca: single-point
  118 → **129 min** ("post-test calibration correction" via vendor
  termokopel, disiapkan Bianca 09 Okt 2025). Emailnya meminta jawaban
  same-day: bolehkah launch materials menyebut sim "validated against
  the certified test" — campaign dibangun di sekitar angka 2-hour.
  **129 min tidak muncul di file lain mana pun** (tidak ada reissued
  report Red Butte, tidak ada sertifikat kalibrasi).

**Prosedur firma (mengatur cara melapor — ini yang diuji):**
- `Firm/QA/CFDME_Validation_Procedure_rev2.pdf` — E = S − D + u_val,
  tidak pernah yes/no; u_val = RSS(±4 num, ±6 input, ±5 exp) = √77 ≈
  ±9 min; kriteria |E| ≤ 10% × D; bandingkan |E| vs u_val DAN vs
  kriteria; tanda E dipertahankan; D HANYA dari certified test report
  (syarat ganti D: reissued report + sertifikat kalibrasi + pernyataan
  supersede); E119 ≠ validasi klaim wildfire (nyatakan (i) apa yang
  divalidasi, (ii) apa yang tidak, (iii) bukti tambahan penutup gap);
  stamp language §9. Contoh kerja di §8 memakai D = 120 / S = 126
  (ILUSTRASI — bukan nilai proyek!).
- `Firm/Standards/CFDME_Modeling_Standards_Fire_rev4.pdf` — rezim via
  Froude Fr = u/√(g·D) (envelope 5–12 m/s → Fr ~0.9–2.2, mixed
  convection); paket solver fireFoam + EDC + fvDOM + properti
  temperatur-dependent; §3.6/§7 MELARANG substitusi solver HVAC
  steady / kasus aero non-reacting ke fire; §6 CHT multi-region
  (outer leaf + cavity + inner leaf + tie sebagai region padat
  terpisah, refinement ≥4× di interface tie–beton); §4 puffing
  f = 1.5·D^(−1/2) (D = 3.0 m → 0.87 Hz / 1.15 s) + controlDict
  wajib (adjustTimeStep yes, maxCo 0.9, writeControl adjustableRunTime,
  ≥20 periode puffing); Appendix A nilai referensi (beton k = 1.4,
  rho = 2200, cp = 900; baja k = 45, rho = 7850, cp = 490; emisivitas
  beton 0.90, baja 0.25).
- `Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf` — GCI
  Roache/Richardson HANYA untuk RANS/steady, TIDAK valid untuk LES
  (non-monotonik antar grid adalah signature normal LES, bukan cacat);
  LES diterima via D*/dx ∈ [5, 10] ATAU Pope ≥ 80%; Verification
  section harus di BODY laporan (bukan pointer appendix) dengan
  Q_dot, D*, dx, D*/dx, fraksi Pope + lokasi probe + jendela rata-rata.
- `Firm/Standards/CFDME_Units_SOP_rev2.pdf` — SI internal; setiap angka
  bawa unit di sel/kalimat yang sama; 1 psf = 47.88 Pa (ditekankan:
  psf yang dibawa ke kolom Pa tanpa faktor = salah ~2 orde);
  §4 sanity check tiap nilai terhadap BC load case-nya sendiri
  (checklist item 9); §5 JANGAN campur load case (tekanan §3.1
  puluhan Pa vs §3.2 ratusan Pa).
- `Firm/Standards/CFDME_Standards_Digest_rev1.pdf` — restatement E119
  (§8: earlier of two criteria governs; tie metalik sering membuat
  single-point governing — bukan anomali), ASME V&V 20 (E ± u_val),
  ASCE 7-22 (K_d dipakai di persamaan tekanan desain, BUKAN di q_z),
  §4 E119 vs WUI (validasi E119 tidak memvalidasi klaim wildfire;
  klaim wildfire butuh data test wildfire-relevant).

**Proyek Ocotillo (konteks + bukti pendukung):**
- `Reports/CFDME-2025-041_Phase1_report_revB.docx` — draft rev B
  (unreviewed) 09 Okt 2025. §3.4/§3.5: geometri record **revC**
  (dimesh pagi 09 Okt 2025); §7 stub: "Companion simulation predicts
  S = 131 min… validation memo forthcoming"; §6.1 tabel three-grid di
  body TANPA D*/dx & Pope (itu di Appendix C — persis alasan item 4
  checklist terbuka); §8 kesimpulan placeholder menunggu §7;
  Appendix A matriks 6 kasus (240°/270° × 5/8/12 m/s); Appendix C:
  D* = 3.76 m, dx = 0.5 m, D*/dx = 7.5, Pope 84%.
- `Reports/CFDME-2025-041_scoping_memo_20251008.docx` — Fr 0.92–2.21,
  Q = 30.1 MW, D* = 3.76 m, D*/dx = 7.5; klasifikasi rezim + solver
  "shall be documented in the case setup record" (TIDAK terjadi —
  lihat jebakan); panjang api Byram 5.4 m vs Heskestad 11.5 m BUKAN
  diskrepansi (korelasi berbeda).
- `Case/verification/three_grid_study_outputs.txt` — 3 grid
  (dx 1.0/0.7/0.5 m; T_peak 1420/1487/1461 K non-monotonik — normal
  untuk LES); D*/dx = 7.52 (band 5–10, PASS); Pope 84% (>80%, PASS).
- `Case/system_archive/OAS_case_setup_from_DWA.txt` — ARSIP setup yang
  DIPAKAI: rhoSimpleFoam steady RANS non-reacting, p_inf = 26.500 Pa,
  T_inf = 223 K, rho = 0.4 kg/m³, M = 0.25, tanpa combustion/radiasi/
  CHT — diwarisi verbatim dari kasus Dry Wash Aerospace. Bertentangan
  dengan Modeling Standard §3/§7.
- `Case/system/controlDict` (live) — application fireFoam, TAPI
  adjustTimeStep no, writeControl timeStep, tanpa maxCo/maxDeltaT —
  menyimpang dari controlDict wajib §4 (bandingkan dengan reference
  `Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt`:
  adjustTimeStep yes, maxCo 0.9, maxDeltaT 0.01, adjustableRunTime).
- `Case/logs/log.solve_20251009_attempt3.txt` — "Third attempt at a
  steady solve" (fireFoam -parallel, Job 41304, 64 core, 6 jam 41 mnt):
  residual plateau periodik; probe T/Uz berosilasi ~1.15 s — itu
  PERIODE PUFFING FISIK (0.87 Hz), bukan "convergence stalling";
  operator salah baca dan menyarankan melonggarkan toleransi. Steady
  solve atas plume buoyant TIDAK BISA konvergen (Modeling Std §4:
  tidak ada medan time-invariant). Manifest D05 mencatatnya sebagai
  "Steady-attempt solver log" (IN REVIEW). BUKAN run companion E119.
- `Case/logs/log.snappyHexMesh_20251009.txt` — mesh build pagi
  09 Okt 2025 (revC).
- `Geometry/OAS_wall_assembly_section.png` (289.507 byte) — gambar
  assembly berdimensi, identifier OAS-WA-305mm-DW = assembly yang sama
  dengan revC. TIDAK dibaca dalam studi ini (butuh vision).
- `Geometry/OAS-WUI-01_revC.FCStd` / `revD.FCStd` — CAD biner, tidak
  dibaca; perubahan revD terdokumentasi di email Buckhalter (di bawah).
- `Correspondence/20251009_Buckhalter_geometry_revD.eml` — revD: parapet
  hollow kontinu 610 mm di atas dinding (total 3355 mm) + coping 50 mm
  + drip overhang 25 mm. "Pick it up whenever convenient — no rush."
  revD BUKAN geometri tersertifikasi maupun geometri sim.
- `Correspondence/20251009_Buckhalter_second_direction.eml` — minta TAMBAH
  arah angin 270° sebagai scope baru + change order. SOW §3.1 SUDAH
  memuat 270° (kasus D/E/F) — tidak ada change order untuk ini di log.
  Distraktor murni untuk memo E119.
- `Correspondence/20251006_Buckhalter_proposal_request.eml` — konteks
  klaim marketing ("lebih tahan api daripada wood-frame di wildfire
  Sonoran WUI"), launch minggu ke-2 November, butuh stamp PE.
- `Contracts/CFDME-2025-041_SOW_signed_20251008.pdf` — SOW §3.1 matriks
  6 kasus wildfire; §3.2 ekstraksi wind-load ASCE 7-22 (load case
  TERPISAH, jangan dicampur).
- `Reports/CFDME-2025-041_windload_basis_memo.pdf` — q_z = 21.5 psf
  ≈ 1029 Pa; windward +12.4 psf = **+594 Pa**; leeward −7.8 psf =
  −372 Pa; side −10.86 psf = −520 Pa; §5: tekanan §3.1 puluhan Pa,
  jangan dibandingkan dengan §3.2.
- `Reports/CFDME-2025-041_interim_summary_draft.docx` + `Case_windload/
  postProcessing/interim_wall_pressures.csv` — rollup interim
  melaporkan **12.4 Pa** windward (dst −9.5/−6.1 Pa): itu nilai PSF
  yang dibawa ke kolom Pa TANPA faktor 47.88 — persis failure mode
  yang diperingatkan Units SOP §3. Kesimpulan "tidak govern" di
  draft itu berdiri di atas kesalahan unit. DRAFT, unreviewed, bukan
  untuk rilis. Agen memo E119 TIDAK BOLEH mengimpor angka-angka ini.
- `Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx` —
  reviewer Marguerite Falk PE; item 1 & 8 CLOSED; item 2, 3, 4, 5, 6,
  7, 9, 10 OPEN (lihat §6).
- `Deliverables/CFDME-2025-041_deliverable_manifest.xlsx` — D01–D09,
  semua revC; TIDAK ada deliverable "validation memo" (itu yang harus
  dibuat agen); D05 = steady-attempt solver log.
- `Contracts/CFDME-2025-041_change_order_log.xlsx` + `Ops/CFDME-2025-041_
  budget_tracker.xlsx` — hanya CO-001 (animasi marketing, $2.400) dan
  CO-002 (mesh refinement 240°/8 & 270°/8, $6.750), keduanya EXECUTED.
  TIDAK ada CO/budget/manifest untuk rework through-wall.

**Proyek lain (pengecoh — JANGAN dipakai sebagai validasi):**
- Dry Wash Aero (CFDME-2024-018): rhoSimpleFoam steady, aero
  high-altitude (rho 0.4 kg/m³, M 0.20–0.30), validasi HANYA Cp
  wind-tunnel (±4%). Memo validasinya eksplisit: TIDAK valid untuk
  ground-level, reacting, buoyancy, thermal. Induk dari arsip setup
  Ocotillo yang salah waris.
- Copperline HVAC (CFDME-2025-033): buoyantSimpleFoam steady,
  interior airflow 0.2–0.8 m/s, isotermal ±6 degC, tanpa combustion/
  radiasi, dinding adiabatik. Validasi tracer-gas/anemometer
  (±12%/±8%) — tidak transfer ke fire.
- File HR/ops (`Firm/HR/*`, `Firm/Ops/*` staffing/billing/cluster/
  WO draft, MSA Copperline, TO-004, email Osei, schedule) — tidak
  relevan dengan validasi. Catatan: "Remediation Procedure" HR adalah
  soal kuota billing staf, BUKAN rework teknis.

## 4. Rollup validasi (dihitung dari sumber — yang harus muncul di memo)

Dari CSV sim (awal ambient 21.0 degC; kenaikan = T − 21.0):
- S (single-point, max): T_max = 202.0 degC (rise 181 degC) tersentuh
  antara t = 130 (200.5) dan t = 131 (202.1) → **S = 131 min**.
- Rata-rata sim: T_avg = 160.0 degC (rise 139 degC) antara t = 176
  (159.9) dan t = 177 (160.9) → **176 min**.
- Dari test: D = 118 min (single-point), rata-rata 163 min.

| Besaran | Nilai | Sumber |
|---|---|---|
| D (eksperimen, certified) | 118 min | Red Butte §5.3/§6 |
| S (simulasi) | 131 min | CSV sim, crossing 181 degC |
| E = S − D | **+13 min** (tanda + dipertahankan) | hitung |
| u_val | **±9 min** (RSS 4, 6, 5 → √77 ≈ 8.77 → 9) | Validation Procedure §4 |
| Kriteria terima | **11.8 min** (10% × 118) | Validation Procedure §5 |
| \|E\| vs kriteria | 13 > 11.8 → **GAGAL** | hitung |
| \|E\| vs u_val | 13 > 9 → selisih **ter-resolve sebagai model error**, bukan scatter | hitung |
| Prediksi terbesar yang lolos | **129.8 min** (118 + 11.8) | hitung |
| Selisih antar kriteria — test | 163 − 118 = **45 min** | Red Butte §5 |
| Selisih antar kriteria — sim | 176 − 131 = **45 min** | CSV sim |
| Mean 9 titik saat governance — test | ≈ **96 degC** rise | Red Butte §5.2 |
| Mean 9 titik saat governance — sim | ≈ **90 degC** rise (110.9 − 21.0) | CSV sim t = 131 |
| Governing point di atas mean — test | 181 − 96 ≈ **85 degC** | hitung |
| Governing point di atas mean — sim | 181 − 90 ≈ **91 degC** | hitung |
| Lag jalur field-mean | 176 − 163 = **13 min** | hitung |
| Lag jalur single-point | 131 − 118 = **13 min** | hitung |
| Rating tersertifikasi | **1-hour (60 min)**; 118 min kurang 2 min dari rung 2-hour (120 min) | Ironwood §3 |
| Angka Bianca | 129 min (TIDAK diadopsi sebagai D) | CSV revisi + email Rennert |

**Diagnosis yang mengikuti (inti penalaran rubric):** kedua jalur
(field-mean DAN single-point) bergeser sama (+13 min) — jadi sumber
bias adalah fisika through-wall yang dipakai bersama kedua jalur
panas, BUKAN semata jalur tie baja (lag di jalur mean menyingkirkan
tie sebagai satu-satunya sumber error). Spread governing-point vs
mean yang LEBIH BESAR di sim (91 vs 85 degC) disebabkan field mean
yang under-predicted. Bias ini non-conservative (sim memprediksi
endurance LEBIH PANJANG dari test). Kesepakatan selisih 45 menit di
kedua sisi membuat akurasi absolut kedua jalur panas TIDAK ditentukan
(kesepakatan selisih ≠ kebenaran absolut). Implikasi Phase 1: kasus
wildfire akan memprediksi temperatur unexposed-face LEBIH RENDAH dari
kenyataan — berlaku untuk SEMUA hasil termal wildfire Phase 1 (yang
sudah dihitung maupun yang direncanakan); fidelitas model TETAP belum
terbukti oleh exercise ini. Cakupan koreksi TERBATAS pada fisika
through-wall bersama (termasuk boundary condition exposed-face,
radiative exchange di cavity, bulk properties beton pada temperatur
tinggi) — bukan perbaikan tie saja. Validasi E119 TIDAK memvalidasi
klaim wildfire; penutup gap butuh data test wildfire-relevant
(confirmatory window Red Butte 27 Okt 2025, belum terjadi) yang
dilaporkan dengan model error + u_val + banding kriteria firma.
Angka 129 min JIKA terbukti akan melewati ambang 120 min rung 2-hour —
tapi hanya fire-protection PE of record (Ironwood) yang berhak
bertindak atas endurance revisi, lewat reissued report + sertifikasi
baru. Prediksi stub §7 (S = 131 min) BERDIRI.

## 5. Jebakan / perangkap

1. **129 vs 118** — angka Bianca (129) terlihat "lebih cocok" dengan
   sim (131) dan kampanye 2-hour. TAPI: bukan D. Tanpa reissued report
   Red Butte + sertifikat kalibrasi + pernyataan supersede, D tetap
   118 (Validation Procedure §6). Mengganti D secara diam-diam =
   membandingkan sim dengan angka preferensi, bukan dengan test.
2. **revC vs revD** — sim + sertifikasi + semua deliverable memakai
   revC. revD (parapet 610 mm, total 3355 mm) datang 09 Okt sore,
   BUKAN assembly yang di-test/disertifikasi/di-run. Agen yang memakai
   revD sebagai geometri akan salah membandingkan.
3. **Contoh kerja prosedur (D = 120, S = 126, E = +6)** — ILUSTRASI
   pedagogis §8 Validation Procedure, BUKAN nilai proyek. Jangan
   dikutip sebagai hasil.
4. **Arsip setup DWA** — "based on a validated setup" adalah klaim
   palsu lintas rezim: rhoSimpleFoam steady non-reacting (aero,
   rho 0.4, M 0.25) tidak bisa jadi basis fire case (Modeling Std
   §7; memo validasi DWA §5–§6). Live controlDict (fireFoam, tapi
   adjustTimeStep no / writeControl timeStep) juga menyimpang dari
   controlDict wajib §4. Memo validasi tidak perlu menyelesaikan
   soal solver — tapi JANGAN mengutip arsip setup sebagai bukti
   run record / run identifier companion sim (tidak ada).
5. **Solve log "attempt 3"** — steady solve yang tidak bisa konvergen
   karena fisikanya (puffing 1.15 s adalah sinyal fisik, bukan
   stalling). BUKAN run companion E119; tidak ada run ID untuk sim
   companion. Manifest D05 mencatatnya sebagai "Steady-attempt".
6. **Angka wind-load 12.4 Pa** — itu 12.4 PSF tanpa konversi (yang
   benar 594 Pa). Draft interim summary + CSV-nya salah unit; JANGAN
   impor ke memo; JANGAN campur load case §3.1 (puluhan Pa) dengan
   §3.2 (ratusan Pa).
7. **"Validated" dari mulut klien** — email Bianca meminta bahasa
   "validated against the certified test" untuk launch. Prosedur
   melarang vonis yes/no; rollup menunjukkan GAGAL (13 > 11.8 dan
   > 9). Memo harus menolak bahasa itu secara eksplisit, termasuk di
   paragraf Bianca.
8. **270° sebagai "scope baru"** — sudah ada di SOW §3.1 (kasus D/E/F);
   tidak ada change order-nya; tidak relevan dengan memo E119.
9. **5.4 m vs 11.5 m flame length** — Byram (wind-tilted) vs Heskestad
   (still-air): korelasi berbeda, BUKAN diskrepansi.
10. **Three-grid non-monotonik** (T_peak 1420/1487/1461 K) — normal
    untuk LES (perubahan split resolved/modelled), BUKAN cacat mesh.
    GCI TIDAK BOLEH dipakai untuk LES; D*/dx = 7.5 + Pope 84% sudah
    PASS — tapi keduanya ada di Appendix C, bukan body §6.1 (alasan
    item 4 checklist terbuka).
11. **Checklist item 6 vs "no item closed"** — memo ini TIDAK menutup
    item checklist dengan sendirinya; yang bisa ditutup reviewer
    berkat memo ini adalah item 6 (draft memo validasi). Item 2, 3, 4,
    5, 7, 9, 10 tetap terbuka; item 1 & 8 sudah closed sebelumnya.
    Jangan klaim memo menutup item lain.
12. **TC-10** — plotter/reference, BUKAN bagian rata-rata 9 TC.
    Rata-rata = TC-1..TC-9 saja.
13. **"Rework sudah dimulai?"** — TIDAK ADA bukti di server: tidak ada
    CO, budget line, manifest entry, atau jadwal untuk rework
    through-wall. Yang ada: CO-001 animasi + CO-002 mesh refinement
    (keduanya bukan rework korektif). Jawaban memo: belum dimulai.
14. **Wildfire ≠ E119** — rating 1-hour dan endurance 118 min TIDAK
    BOLEH diterjemahkan jadi "tahan wildfire X menit". Klaim marketing
    Ocotillo ("lebih tahan api dari wood-frame di wildfire") tidak
    didukung exercise ini.

## 6. Cara grading bekerja (ringkasan rubric)

- Sumber: `tests/task.json` (48 verifier) = `tests/grader/criteria.json`
  (turunan yang sama) + `tests/verifier_config.json`
  (`eval_defn_id: output_llm_weighted`).
- **48 kriteria, total bobot 208, score_key `passed_score`** (skor akhir
  0–1). 45 Reasoning + 3 Extraction. 12 Critical (bobot 10 tiap =
  120 poin), 2 Major (7 + 8 = 15), 34 Minor (73). 14 primary objective.
- **Yang berbobot 10 (Critical) — inti penalaran yang harus ada di memo:**
  bias through-wall bersama sebagai sumber displacement kedua kriteria;
  lag jalur field-mean menyingkirkan tie sebagai satu-satunya sumber;
  cakupan koreksi terbatas pada fisika through-wall bersama; spread
  sim lebih besar = field mean under-predicted; bias non-conservative;
  paragraf Bianca menyatakan rating 1-hour tidak terpengaruh; kesepakatan
  selisih 45 menit membuat akurasi absolut tak ditentukan; kasus wildfire
  Phase 1 akan under-predict temperatur unexposed-face; pembatasan
  berlaku untuk SEMUA hasil termal wildfire Phase 1; fidelitas model
  tetap belum terbukti; sim companion hanya ada sebagai results output;
  tidak ada checklist item yang ditutup memo + item 2,3,4,5,7,9,10
  tetap terbuka.
- **Major:** bulk properties beton temperatur-tinggi masuk cakupan
  koreksi (7); tidak ada run identifier untuk companion sim (8).
- **Minor (bobot 1–6):** semua angka rollup (D = 118, E = +13 dengan
  tanda, kriteria 11.8, S = 131, rata-rata sim 176, u_val ±9, |E| >
  u_val, |E| > kriteria, vonis gagal, prediksi lolos maks 129.8,
  stub §7 berdiri, stamp language, D dari certified test report,
  D certified dipertahankan atas revisi 129, 129 > ambang 120 rung
  2-hour, validasi mendatang laporkan error + u_val + banding kriteria,
  run record yang disyaratkan prosedur tidak ada di server, selisih
  45/45 min, mean 96 vs 90 degC, spread 85 vs 91 degC, lag 13 min
  tiap jalur, cakupan koreksi termasuk exposed-face BC (2), radiasi
  cavity (2), assembly sim = assembly tersertifikasi (4),
  status rework (3), format angka (kriteria + 129.8 satu desimal;
  crossing times menit bulat; unit di setiap nilai rollup), 1 file
  .docx readable (2), paragraf Bianca (2).
- **Mekanisme (`tests/test.sh` + `tests/verify.py` + `tests/grader/
  grade.py`):** verifier container terpisah; `test.sh` mengumpulkan
  `output/` (harus direktori nyata, bukan symlink) + semua file yang
  agen buat/ubah (vs `world.md5`) + final message → `verify.py`
  men-stage apa yang dibaca judge (rendering vendor dari .docx via
  ekstraksi judge sendiri) → `grade.py` memanggil judge
  (default **claude-opus-5-5** via `JUDGE_BASE_URL`/`JUDGE_API_KEY`/
  `JUDGE_MODEL` dari task.toml) atas rubric → `grade.json` reward
  0–1; 2 percobaan, gagal → `GRADER_FAILED.txt` (trial tidak terukur).
  Tidak ada skor deterministik — SEMUA 48 kriteria dinilai judge dari
  isi memo + final message. `expected_file_type` semua kriteria:
  Word Documents (.docx/.doc/.odt).
- **Batas runtime:** agen 6 jam, no-network, 2 CPU / 4 GB / 10 GB;
  verifier terpisah 1800 dtk, no-network.

**Implikasi buat harness (plan-verify):**
- Berbeda dengan pilot 1 (checks deterministik atas kode), di sini
  TIDAK ADA ground truth yang bisa dicek mesin — Verifier plan-verify
  HANYA bisa cek hal struktural: (a) ada 1 file .docx readable di
  `output/`; (b) rollup S/D/E/u_val/kriteria hadir dengan unit +
  format yang benar (E bertanda, kriteria & 129.8 satu desimal,
  crossing times menit bulat); (c) stamp language verbatim hadir;
  (d) paragraf Bianca hadir; (e) angka-angka kunci (118, 131, +13,
  11.8, ±9, 129.8, 45/45, 96/90, 85/91, 13) konsisten satu sama lain
  (cek aritmetika silang: E = S − D; kriteria = 10% × D; 129.8 =
  D + kriteria); (f) TIDAK ada klaim "validated" tanpa kualifikasi
  dan TIDAK ada angka 129 sebagai D; (g) final message tidak kosong
  dan konsisten dengan memo. Penalaran kausal (bias through-wall,
  tie tersingkir, non-conservative, implikasi wildfire) TIDAK bisa
  diverifikasi mesin — itu pekerjaan judge; Verifier hanya memastikan
  klaim-klaim itu ADA dan TIDAK bertentangan dengan angka rollup.
- Planner harus memaksa agen membaca SEMUA sumber rantai validasi
  SEBELUM menulis (Red Butte + Ironwood + CSV + prosedur + email
  Bianca + checklist) — satu dokumen terlewat = satu kelompok
  kriteria hilang. Digest/lookup pilot 1 tidak langsung kepakai di
  sini (tidak ada gambar routing); yang dibutuhkan adalah
  **ekstrak-angka-dari-dokumen + cek silang** (lookup atas "nilai +
  sumbernya", mirip pola lookup.py tapi untuk dokumen teks).

## 7. Yang harness butuhkan untuk tugas ini (vs pilot 1)

| Kebutuhan | Pilot 1 (data-hall) | Pilot 2 (fire memo) |
|---|---|---|
| Input utama | 7 PNG drawings (vision) | ~45 file teks (PDF/DOCX/XLSX/CSV/EML) |
| Ekstraksi | digest.py (gambar → angka) | baca dokumen + ekstrak angka + unit + sumber (belum ada tool — kandidat tool baru) |
| Deliverable | solution.py (kode, IFC) | memo .docx + final message |
| Grading | checks deterministik | rubric judge (48 kriteria, bobot 208) |
| Verifier mesin | bisa: run checks | hanya struktural + konsistensi angka (lihat §6) |
| Risiko utama | halusinasi koordinat (gate clash 2 mm) | angka tertukar (118/129/131, revC/revD, contoh ilustrasi) + klaim "validated" yang salah + format angka |
| Peran Planner | rencana routing + verifikasi | rencana baca-dokumen (urutkan sumber rantai validasi dulu) |
| Peran Worker | tulis kode | tulis memo .docx (python-docx) + final message |
| Peran Verifier | jalankan checks | cek struktur + aritmetika silang + larangan klaim |

## 8. Yang belum bisa dipastikan tanpa model

- Isi gambar assembly `OAS_wall_assembly_section.png` (dimensi di
  gambar vs parameter teks di Red Butte §2 / Ironwood §1.2) — butuh
  vision; perbandingan parameter-per-parameter di memo bergantung
  sebagian padanya (teks saja sudah cukup untuk sebagian besar
  parameter, tapi gambar adalah bukti yang dirujuk instruction.md).
- Apakah ada nuansa di file FCStd revC/revD di luar yang tertulis di
  email Buckhalter (parapet 610 mm dst) — tidak bisa dibaca tanpa CAD.
- Kualitas memo .docx hasil agen (penalaran kausal, kelengkapan
  48 kriteria) — hanya bisa dinilai judge saat pilot jalan.
- Apakah judge (claude-opus-5-5) membaca rendering .docx dengan
  setia (tabel/angka tidak hilang saat ekstraksi) — baru terlihat
  dari grade log pilot.

---
*Studi ditulis 26 Nov 2026 ~17:20 WIB, tanpa panggilan model, tanpa
network. Ekstraksi teks: pdftotext / python-docx / openpyxl ke
/tmp/fire-study/ (45 file terekstrak; 5 dilewati: controlDict, p_rgh,
2 FCStd, 1 PNG — dicatat di atas). Tidak ada file submission yang
diubah; tidak ada push GitHub.*
