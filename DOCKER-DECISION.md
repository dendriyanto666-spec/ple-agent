# Putusan Docker — Eval PLE di VM ini

**Tanggal:** 26 Nov 2026 ~14:55 WIB
**Keputusan: DOCKER TIDAK BISA DIPAKAI untuk eval PLE di VM ini.**
**Rute yang dipilih: TANPA CONTAINER** — semua yang bisa jalan lokal dijalankan langsung di host
(`kit validate` ✅ LOLOS, `kit artifacts`, `serve.py` langsung). `eval/run.py` — baik mode
penuh maupun mode `--url` — **tidak bisa jalan di VM ini**, karena keduanya tetap butuh
task container lewat Harbor (lihat §3).

## 1. Disk

| Lokasi | Total | Kosong | Keterangan |
|---|---|---|---|
| `/` (overlay) | 7,5 GB | 7,4 GB | Data-root default Docker (`/var/lib/docker`) ada di sini — **tidak muat** world image ~17 GB |
| `/home/hatch` (`/dev/mapper/rv`, btrfs) | 150 GB | **88 GB** | Workspace ada di sini; cukup untuk image + dataset |
| `/tmp` (tmpfs) | 512 MB | 383 MB | Jangan pakai untuk kerja |

Data-root sudah dipindah ke `/home/hatch/docker-data` via `/etc/docker/daemon.json`
(`{"data-root": "/home/hatch/docker-data"}`) — tersimpan untuk percobaan ulang kalau sandbox berubah.

## 2. Yang sudah dicoba (dengan output + exit code)

### 2.1 Install Docker — BERHASIL
```
DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io
→ exit 0; Docker version 29.1.3, build 29.1.3-0ubuntu3~24.04.2
```
systemd jalan (`systemctl is-system-running` → `running`).

### 2.2 `systemctl start docker` — GAGAL (exit 1)
Penyebab dari `journalctl -u docker.service`:
```
failed to start daemon: Error initializing network controller:
error obtaining controller instance: failed to register "bridge" driver:
failed to create NAT chain DOCKER: iptables failed:
iptables --wait -t nat -N DOCKER: iptables v1.8.10 (nf_tables):
Could not fetch rule set generation id: Permission denied (you must be root)
(exit status 4)
```
Akar masalah: sandbox VM ini — `/sys` read-only (tulis ke `/sys/fs/cgroup` ditolak),
`NoNewPrivs: 1`, user namespace — dockerd tidak punya `CAP_NET_ADMIN` di init namespace,
jadi tidak bisa membuat chain NAT / bridge network. Ini batasan sandbox, bukan salah konfigurasi.

### 2.3 `dockerd --bridge=none --iptables=false` — DAEMON JALAN (1x percobaan, lalu dimatikan)
```
docker info → Server Version: 29.1.3, Storage Driver: overlayfs,
Cgroup Driver: systemd, Cgroup Version: 2
log: "Daemon has completed initialization", "API listen on /var/run/docker.sock"
```
Tapi dengan catatan berat (dari log): `WARNING: No memory limit support`,
`No swap limit support`, `No cpu cfs quota support`, `No cpuset support`,
`No io.* support`, `IPv4 forwarding is disabled`, chain ip6tables gagal dibuat.
Artinya: **daemon hidup, tapi container tanpa jaringan dan tanpa limit resource.**

### 2.4 `docker run --rm hello-world` — GAGAL (exit 125)
```
Unable to find image 'hello-world:latest' locally
docker: Error response from daemon: failed to resolve reference
"docker.io/library/hello-world:latest": failed to do request:
Head "https://registry-1.docker.io/v2/library/hello-world/manifests/latest":
net/http: TLS handshake timeout
```
dockerd tidak memakai proxy egress VM (proxy hanya ada di env shell + apt.conf),
jadi koneksi langsung ke Docker Hub timeout. **Tidak ada image yang bisa di-pull
→ tidak ada container yang bisa jalan di VM ini.** (Jalur proxy untuk dockerd belum
dicoba — tidak dikejar, karena §3 sudah menentukan: tanpa bridge network, eval
tetap tidak bisa jalan walau pull berhasil.)

## 3. Kenapa mode `--url` TIDAK menyelamatkan

`eval/run.py` selalu memanggil `run_harbor()` (baris ~3618) di semua mode. Mode `--url`
(`--url ws://host:port` — "use a server that is already running instead of building one",
baris ~3314) hanya melewati **build image + serve container**. Task container **tetap**
jalan via Harbor/Docker Compose — komentar kodenya sendiri (baris ~2430):

> "Assign a run label even for --url and --artifacts so remove_task_projects() can
> clean up their task containers."

Task container butuh: (a) jaringan bridge ke serve server, (b) egress ke API model.
Keduanya mati di sandbox ini (§2.2, §2.4). Jadi `--url` pun tidak bisa jalan di VM ini.

Blocker tambahan (dicatat, bukan penentu): Harbor 0.20.0 belum terinstall dan `uv`
belum ada — venv `~/workspace/ple-hackathon/venv/` baru berisi `hf`/`huggingface-cli`.

## 4. Rute yang dipilih — tanpa container

| Langkah | Bisa di VM ini? | Cara |
|---|---|---|
| `kit validate` | ✅ Sudah LOLOS (cicilan 1) | `python3 -m kit validate` — tanpa Docker |
| `kit artifacts` | ✅ Bisa | tanpa Docker |
| `serve.py` langsung di host | ✅ Bisa | `venv/bin/python serve.py` (butuh `MODEL_NAME` + key model saat pilot; tanpa Docker) |
| `eval/run.py` (penuh / `--url`) | ❌ Tidak bisa | Butuh task container Harbor + bridge network + image pull |
| Download dataset HF | ⏳ Menunggu token | `HF_TOKEN` belum ada (akun HF dibuat user) |

**Perintah yang terbukti jalan (untuk dipakai ulang):**
```
dockerd --bridge=none --iptables=false   # daemon jalan, container tanpa jaringan
docker info                              # terhubung ke daemon
python3 -m kit validate                  # validasi submission, tanpa Docker
```

## 5. Opsi untuk eval yang sebenarnya (belum dicoba — perlu keputusan user)

- **GitHub Actions** (paling realistis, gratis): repo publik → runner punya Docker,
  2000 menit gratis/bulan. Butuh `HF_TOKEN` + secrets judge/model di repo. World image
  ~17 GB: pull pertama di CI akan lama, tapi mungkin.
- **Mesin lain dengan Docker beneran** (laptop / VM cloud) — belum ada yang tersedia.
- **Perbaiki pull Docker di VM ini** (beri proxy ke dockerd) — hanya membuktikan
  `hello-world` jalan; eval tetap mentok di bridge network, jadi tidak mengubah putusan.

## 6. Keadaan akhir (rapi, tidak ada yang jalan)

- `docker.service` + `docker.socket`: `failed` (berhenti, tidak looping restart)
- `containerd`: `inactive` (dihentikan)
- `/home/hatch/docker-data`: 124 KB (kosong)
- Paket `docker.io` 29.1.3 tetap terinstall (tidak mengganggu)
- `/etc/docker/daemon.json`: berisi `data-root` → `/home/hatch/docker-data`
- `ple-kit` tidak diubah; `ple-agent/submission.yaml` dan `serve.py` tidak diubah;
  tidak ada akun/repo GitHub yang dibuat; tidak ada dataset yang di-download;
  tidak ada API model yang dipanggil.
