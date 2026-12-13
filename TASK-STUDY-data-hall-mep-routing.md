# Studi Tugas: data-hall-mep-routing (PLE dev set)

Tugas pertama yang di-download (27/34 file; 7 PNG input masih menunggu reconnect CDN).
Sumber: `~/workspace/ple-hackathon/dataset/tasks/data-hall-mep-routing/`

## Ringkasan tugas

- **Domain:** Mechanical engineering. **Grading:** `checks` (deterministik, tanpa LLM judge).
- **Judul:** Clash-free MEP routing through a data hall.
- **Setting:** data hall ~27 × 21 m, 128 cabinet. Difficulty **0.0** (paling mudah) — cocok buat pilot.
- **Tugas agen:** jadi koordinator MEP — rebuild ruangan + fit-out persis seperti gambar, lalu routing 3 layanan overhead (telecom cable tray, power busway, chilled-water pipe) sebagai segmen lurus axis-aligned lewat plenum, tanpa tabrakan.

## Input (7 lembar PNG — SATU-SATUNYA input)

A-101 equipment plan · A-301 building section · A-601 cabinet schedule ·
A-602 containment/pathway/construction data · M-101 chilled water ·
E-101 busway & PDU · F-101 sprinkler grid.

Tidak ada JSON side-channel, tidak ada coordinate dump. Posisi di plan, ukuran di
schedule, elevasi hanya di section callout — agen harus baca gambar sebagai image
dan merekonsiliasi sendiri. **Vision WAJIB** buat tugas ini.

## Output yang diharapkan

Satu script Python self-contained di `output/solution.py` yang membangun model
dengan ifcopenshell dan menulis satu file IFC4 ke `sys.argv[1]` (default
`output/model.ifc`). Script harus jalan headless dalam 300 detik, deterministik,
tanpa network, tanpa baca PNG lagi — semua yang dibaca dari gambar di-bake jadi
literal di script.

## Gate & skor (dari instruction.md + meta.json)

- **Schema gate → clash gate → connectivity gate** — masing-masing 0 kalau gagal.
- Skor = `compliance × min(1, L_opt / L_yours)`; **L_opt = 260.601,6 mm**.
- **Zero hard clashes:** satu solid overlap > 2 mm di mana saja = gagal.
- **Connectivity:** tiap layanan SATU network terhubung sampai service entry;
  tiap row terlayani ≥ 80% panjangnya oleh ketiga layanan (dalam 2500 mm);
  CHW dalam 2500 mm dari tiap CRAH (termasuk unit perimeter).
- **Code compliance:** headroom min 2600 mm; 460 mm clear di bawah tiap sprinkler
  deflector (+ aturan obstruksi NFPA 13 dalam 450 mm); head di bawah run > 1200 mm
  dan di bawah atap containment; separasi tray–busway 300 mm di minimal satu axis;
  tidak ada CHW di 1800 mm dedicated space di atas PDU; insulasi pipa 25,4 mm
  dihitung dalam clash. Plenum bawah lantai boleh dipakai routing.
- **Modelling contract:** IFC4 via `ifcopenshell==0.8.4` (+ numpy saja), unit mm
  (tapi translasi placement-matrix dalam METER!), profil 2D saja, struktur spasial
  yang ditentukan, kelas elemen eksak (rack = `IfcFurniture`/`USERDEFINED`/`"Rack"`),
  property set `Pset_DCM_*` wajib, rotasi facing di sekitar pusat footprint.
  Validasi dengan `express_rules=True` sebelum submit.
- Diagnostik tambahan (tidak ubah skor): clearance terukur, panjang under-floor vs
  overhead, elevasi/tier tiap segmen, supports/hangers opsional, drops opsional,
  `output/reconciliation.json` opsional.

## Batas resource (task.toml)

- Agent: 6 jam, no-network, 2 CPU / 4 GB / 10 GB. Verifier: env terpisah,
  no-network, timeout 1800 dtk. Script timeout 300 dtk, eval timeout 900 dtk.
- Recovery tolerance 150 mm.

## Implikasi buat desain agen kita

1. **Vision wajib** — agen harus membaca 7 PNG sebagai gambar. Loop plan-verify
   starter (bash/read_file/write_file) perlu bisa mengumpan gambar ke model.
2. **Deliverable-nya KODE, bukan IFC langsung** — agen menulis program yang
   menghasilkan IFC. Jadi kemampuan coding + geometri deterministik yang dinilai,
   bukan sekadar menulis file.
3. **Grading deterministik** — tidak ada judge LLM; skor bisa dihitung ulang
   lokal (kalau evaluator bisa jalan). Gate keras 0/1 → prioritas #1 adalah
   LOLOS GATE (schema → clash → connectivity), baru efisiensi panjang.
4. **Tugas ini pilot yang bagus:** difficulty 0, grading checks, deliverable
   tunggal (solution.py). Pilot kedua sebaiknya 1 tugas `rubric` (ada judge).
5. **Digest/lookup ala Norwin Yu cocok di sini:** ekstrak angka dari gambar
   (posisi, ukuran, elevasi) ke struktur `digest` sebelum routing — mengurangi
   halusinasi koordinat, yang fatal karena clash gate 2 mm.

## Resource studi (BOLEH dipelajari, JANGAN dicopy ke submission)

- `tests/canary/solution.py` (459 KB) — solusi referensi yang dipakai mengetes
  evaluator. Pelajari format/struktur output yang diharapkan, tapi agen harus
  tetap menghasilkan solusinya sendiri dari gambar saat eval.
- `tests/evaluator/frontier_eval/reference/ground_truth.ifc` (340 KB) — model
  referensi. Berguna untuk memahami struktur spasial + property set yang benar.
- `tests/evaluator/frontier_eval/dcgen/` (build, route, specs, ifc_writer, …) —
  kode generator dunia tugas. `dcgrade/` (rules.py, score.py) — logika grading
  persis yang dipakai. Baca keduanya sebelum merancang verifier kita sendiri.
- `tests/test.sh` + `tests/evaluator/frontier_eval/run_eval.sh` +
  `evaluate_submission.py` — cara evaluator dijalankan (butuh Docker di eval
  resmi; di VM ini tidak bisa — lihat DOCKER-DECISION.md).

## Status file

- 27/34 file sudah ada. Kurang: 7 PNG input (`input/A-101.png`, `A-301.png`,
  `A-601.png`, `A-602.png`, `M-101.png`, `E-101.png`, `F-101.png`) — menunggu
  reconnect konektor HF (host CDN `us.aws.cdn.hf.co`).
- Tanpa PNG, agen tidak bisa membaca gambar — pilot tugas ini butuh ketujuh PNG.
