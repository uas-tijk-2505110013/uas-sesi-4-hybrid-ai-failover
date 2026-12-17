# Ujian Akhir Semester (UAS) — Sesi 4: Two-Tier High-Availability Hybrid Cloud–Edge AI Failover Cluster

**Waktu Pengerjaan:** 1 Hari (Kelompok 2–3 Orang)  
**Target Pengumpulan:** Link Repository GitHub Organization Kelompok + Laporan Teknis Kelompok (PDF)

---

## 1. Latar Belakang & Tugas

Kelompokmu (2–3 mahasiswa) diminta membangun layanan **Pengenalan Gambar berbasis Edge AI dengan arsitektur Two-Tier High-Availability (*Intra-Edge Cluster + Cloud Backup Failover*)** berstandar produksi agar tetap melayani pengguna tanpa *downtime* (`zero-downtime`) baik ketika salah satu *worker* di Jetson mati maupun ketika seluruh unit Jetson / koneksi lab terputus:

- **NVIDIA Jetson AGX Xavier (`aarch64`) — Tier 1 (Primary Edge Cluster):** Menjalankan minimal **2 *container worker* (`edge-primary-1` & `edge-primary-2`)** di belakang **Nginx Load Balancer internal** di Jetson, berbagi satu penyimpanan statistik persisten, dan memproses seluruh inferensi pada kondisi normal via VPN privat.
- **Microsoft Azure VPS (`x86_64`) — Tier 2 (Security Gateway + Cloud Backup Failover):** Berperan sebagai **Dashboard Publik & Security Gateway** berprotokol **HTTPS** (dengan *Rate Limiting*, *HTTP Basic Auth* untuk manajemen statistik admin, serta injeksi token otorisasi internal) **sekaligus** menjalankan container **`cloud-backup`** lokal. Bila satu *worker* Jetson mati, beban ditangani *worker* Jetson yang tersisa; bila seluruh Jetson mati/terputus, Nginx di Azure wajib **otomatis mengalihkan (*failover*) ke `cloud-backup` di Azure** tanpa memunculkan error `502` ke pengguna!

Repository *starter* ini hanya berisi kode aplikasi mentah dan model AI-nya—tanpa `Dockerfile`, `docker-compose.yml`, konfigurasi Nginx, maupun `.env`. Baca dulu kode aplikasinya untuk mengetahui port, *endpoint*, serta variabel lingkungan yang dibutuhkan (termasuk penanda peran node & pengenal *worker*), lalu bangun seluruh infrastrukturnya dari nol secara kolaboratif.

### Struktur Folder Starter

```text
├── inference-engine/
│   ├── app.py
│   ├── engine.py
│   ├── requirements.txt
│   └── models/
│       ├── download_model.py
│       ├── mobilenetv2-12.onnx
│       └── imagenet_classes.txt
└── dashboard/
    ├── app.py
    ├── requirements.txt
    └── templates/
        ├── index.html
        └── admin.html
```

---

## 2. Target Infrastruktur yang Wajib Dicapai

1. **Kolaborasi GitHub Organization, Multi-User Jetson dari Nol (Tanpa Flashing), & Manajemen Memori Cloud:**
   - Buatlah satu **GitHub Organization** untuk kelompokmu lalu *fork* repository *starter* ini ke dalam Organization tersebut. Setiap anggota kelompok (2–3 orang) **wajib berkontribusi aktif** menggunakan branch terpisah masing-masing dan menggabungkannya via **Pull Request (PR)** ke branch `main` (pengumpulan dengan *commit* hanya dari 1 akun tidak diterima).
   - Tanpa melakukan *flashing* ulang OS, akses unit Jetson secara *headless* melalui akun lab dasar, lalu lakukan **pembersihan awal (*clean-slate reset*)** dari sisa sesi sebelumnya: hentikan & hapus seluruh *container*/volume Docker lama, reset aturan UFW ke kondisi awal, dan pastikan VPN Tailscale sebelumnya sudah *logout*. Setelah bersih, buat akun Linux tersendiri untuk **setiap anggota kelompok (`uas-NIM1`, `uas-NIM2`, dst.)** dan masukkan seluruhnya ke grup `sudo` serta `docker`, lalu pasang *SSH public key* masing-masing anggota dari laptop masing-masing.
   - Karena Azure (1 GiB RAM) juga menjalankan container **`cloud-backup`**, kelompokmu **wajib** membuat dan mengaktifkan **Linux Swap minimal 2 GB secara permanen** (`/etc/fstab`) agar VM tidak mengalami *Out of Memory* saat mengambil alih beban inferensi konkuren.

2. **Keamanan Berlapis (*Zero-Trust*, HTTPS, Rate Limit, Basic Auth, & Token Internal):**
   - Matikan login SSH memakai *password* serta matikan login `root` di kedua server (hanya autentikasi *SSH Key* yang boleh diterima; pada Jetson gunakan file konfigurasi *drop-in* seperti `/etc/ssh/sshd_config.d/99-uas.conf` agar mudah dipulihkan di akhir sesi).
   - Amankan domain publik Azure (`uas-kelompok.<region>.cloudapp.azure.com`) menggunakan **HTTPS (`443/tcp`)** dengan sertifikat SSL *self-signed*, serta alihkan seluruh akses `http://` (port `80`) secara otomatis (`301 Redirect`) ke `https://`.
   - *Firewall* di Azure (NSG & OS) hanya boleh membuka port SSH, HTTP, dan HTTPS.
   - *Firewall* di **Jetson** wajib menerapkan aturan ketat per-IP: trafik HTTP ke Nginx Load Balancer di Jetson **hanya boleh diizinkan masuk dari alamat IP VPN milik VM Azure saja** (akses HTTP langsung ke Jetson dari laptop anggota kelompok di VPN yang sama harus ditolak!). Seluruh port aplikasi *backend* di kedua server wajib tertutup rapat dari host/publik.
   - Konfigurasikan Nginx di Azure agar:
     - Menyisipkan *secret header* internal (`X-Edge-Token`) yang cocok dengan nilai `.env` baik di *cluster primary* Jetson maupun di *container* `cloud-backup` Azure sehingga *request* tanpa token ditolak.
     - Menerapkan **Rate Limiting** (maksimal 2 permintaan/detik per IP, kelebihan wajib ditolak dengan **`429`**) agar *Backup Engine* di Cloud tidak tumbang saat diserang *spam*.
     - Mengunci halaman **`/admin`** beserta *endpoint* **`/api/stats/reset`** dan **`/api/stats/export`** menggunakan **HTTP Basic Auth**, sementara halaman utama `/` dan unggahan `/api/predict` tetap terbuka untuk publik.

3. **Two-Tier High-Availability Cluster, Failover Otomatis, & Shared Persistence:**
   - Semua *container* dibangun dari repository GitHub Organization milik kelompok. Di dalam `Dockerfile`, aplikasi Python wajib dijalankan menggunakan *production server* (bukan *development server* bawaan) dan berjalan sebagai **user non-root** di dalam *container*.
   - Pada **Jetson**, jalankan minimal **2 *replica primary* (`edge-primary-1` & `edge-primary-2`)** di belakang Nginx Load Balancer internal dengan **satu *shared persistent volume*** yang sama.
   - Pada **Azure**, konfigurasikan *upstream* Nginx agar memprioritaskan klaster Jetson sebagai *primary* dengan *timeout* deteksi kegagalan cepat, dan otomatis beralih ke container **`cloud-backup`** lokal di Azure (`backup`) jika seluruh klaster Jetson gagal dihubungi.
   - Pasang *healthcheck* pada seluruh *container*, tambahkan *header* publik **`X-UAS-Group: Kelompok X - NIM1, NIM2, NIM3`**, batas unggahan foto minimal **5 MB**, serta pastikan layanan pulih otomatis saat *crash* maupun *reboot*. File `.env`, kredensial *Basic Auth*, sertifikat SSL, dan data lokal dilarang masuk ke GitHub.

4. **Penghematan Sumber Daya & Pemulihan Unit Lab di Akhir Sesi:**
   - Setelah seluruh pengujian dan pengambilan bukti selesai: hentikan VM Azure hingga berstatus *deallocated*; sedangkan pada Jetson, hentikan seluruh *container* Docker milikmu, hapus file *drop-in* *hardening* SSH (`/etc/ssh/sshd_config.d/99-uas.conf`) lalu *reload* layanan `ssh`, reset UFW agar akses SSH LAN akun lab dasar kembali terbuka untuk sesi berikutnya, serta *logout* VPN Tailscale.

---

## 3. Pengujian & Bukti yang Harus Disajikan di Laporan

Sajikan bukti (*screenshot* beserta analisis teknisnya) untuk seluruh skenario berikut:

1. **Kolaborasi GitHub PR, Multi-User Jetson (`uas-NIM`), Swap Cloud, & SSH Hardening:** Bukti riwayat Pull Request ter-merge dari seluruh anggota di GitHub Organization, bukti pembersihan awal Jetson (Docker, UFW, dan Tailscale bersih) serta login SSH masing-masing akun anggota (`uas-NIM1`, `uas-NIM2`, dst.), bukti Swap 2 GB aktif permanen di Azure (`free -h` & `/etc/fstab`), bukti seluruh *container* berjalan sebagai *user non-root*, serta bukti login SSH memakai *password* ditolak di kedua server.
2. **HTTPS Redirect, Load Balancing Primary Jetson, & Upload Publik (> 2 MB):** Bukti `http://` dialihkan ke `https://` beserta *header* `X-UAS-Group`, lalu unggah beberapa foto secara bergantian (**salah satunya > 2 MB**) dari HP anggota (kuota seluler, tanpa VPN) saat Jetson aktif—buktikan inferensi dilayani oleh **Primary Cluster Jetson (`aarch64`, kernel `tegra`) dan beban terbagi ke `edge-primary-1` maupun `edge-primary-2`**.
3. **Simulasi *Two-Tier Failover* & *Recovery* Otomatis:**
   - **Tier 1 (Intra-Jetson):** Matikan paksa (`docker kill`) `edge-primary-1` di Jetson saat foto diunggah—buktikan layanan tetap berjalan di Jetson melalui **`edge-primary-2` (`aarch64`)** tanpa turun ke Cloud, lalu `edge-primary-1` pulih otomatis menjadi `healthy`.
   - **Tier 2 (Cross-Cloud Failover):** Matikan seluruh klaster Jetson atau putus koneksi VPN pada Jetson, lalu unggah foto yang sama lagi dari HP—buktikan web **tetap merespons `200 OK` tanpa error `502`**, dan banner/respons otomatis beralih ke **`cloud-backup` di Azure (`x86_64`, kernel `azure`)**!
   - **Recovery:** Nyalakan kembali Jetson / sambungkan VPN, lalu buktikan inferensi otomatis kembali ke klaster Jetson (`aarch64`).
4. **Uji Keamanan Berlapis (Zero-Trust Firewall, Token, Rate Limit `429`, & Basic Auth `401`→`200`):** Buktikan akses HTTP ke IP VPN Jetson dari **Azure berhasil**, tetapi dari **laptop anggota ditolak *firewall* Jetson**; akses tanpa `X-Edge-Token` ditolak (`401`); pengiriman 15 *request* cepat memicu blokir **`429`**; `/admin` + `/api/stats/reset` + `/api/stats/export` meminta login (`401`→`200`); serta port *backend* tertutup di kedua server.
5. **Uji Ketahanan (*Full Reboot*) & Benchmark 3 Kondisi Beban Konkuren:** Buktikan seluruh klaster Jetson kembali `healthy` otomatis setelah *reboot* tanpa kehilangan data statistik di *shared volume*, serta bandingkan waktu inferensi (`ms`) untuk beban foto yang sama pada **Azure `cloud-backup` (`x86_64`)**, **Jetson mode bawaan**, dan **Jetson mode performa penuh (`MAXN`)** (lengkap dengan `lscpu` & `sudo tegrastats`).
6. **Penutupan & Reset Lab:** Bukti Azure VM berstatus *deallocated*, serta pada Jetson bukti VPN sudah di-*logout* dan akses SSH dasar / UFW telah direset untuk sesi berikutnya.

---

## 4. Pertanyaan Analisis (Wajib Dijawab di Akhir Laporan)

1. Parameter *upstream* dan *proxy* Nginx apa saja (`proxy_connect_timeout`, `proxy_read_timeout`, `max_fails`, `fail_timeout`, `proxy_next_upstream`, `backup`) yang menentukan kecepatan *failover* baik di **Load Balancer Jetson (Tier 1)** maupun di **Gateway Azure (Tier 2)** agar pengguna tidak mengalami `502 Bad Gateway` atau menunggu puluhan detik?
2. Mengapa tanpa mengaktifkan Swap 2 GB pada VM Azure 1 GiB RAM, mekanisme *failover* ke `cloud-backup` sangat berisiko gagal total akibat *OOM Killer* di kernel Linux saat menerima unggahan paralel dari beberapa pengguna?
3. Saat dua *container non-root* (`edge-primary-1` & `edge-primary-2`) berbagi satu *shared volume* di Jetson, masalah *permission* dan *race condition* apa yang perlu dicegah? Selain itu, mengapa proteksi `X-Edge-Token` dan *Rate Limiting* (`429`) tetap wajib dipasang pada mode *failover* Hybrid Cloud?
4. Dari perbandingan waktu inferensi (`ms`) di ketiga kondisi (**Azure `x86_64`** vs **Jetson mode bawaan** vs **Jetson `MAXN`**), kesimpulan arsitektur apa yang dapat kelompokmu tarik mengenai pembagian peran antara Cloud dan Edge?

---

## 5. Bobot Penilaian & Pengumpulan

- **Kolaborasi GitHub Organization (PR Tiap Anggota) & Hardening Infrastruktur (Multi-User `uas-NIM`, Swap, Non-Root Docker, SSH, HTTPS Redirect, Zero-Trust Firewall):** 30%
- **Integrasi Two-Tier Hybrid AI, Uji *Failover* Tier 1 & Tier 2 → *Recovery* Otomatis, Upload > 2 MB, `X-Edge-Token`, Rate Limit `429`, & Basic Auth `/admin`:** 35%
- **Uji Ketahanan (*Reboot*, Persistensi *Shared Volume*, Healthcheck) & Benchmark 3 Kondisi Inferensi:** 20%
- **Kedalaman Analisis Laporan Kelompok (Tabel Pembagian Tugas), Jawaban 4 Pertanyaan, & Penutupan Wajib (*Deallocate* & *Reset Lab*):** 15%

Kumpulkan laporan kelompok dalam format **PDF** (cantumkan link repo GitHub Organization serta tabel pembagian tugas & kontribusi PR tiap anggota di halaman awal) ke Google Drive menggunakan akun students UNNES pada folder **`UAS_Sesi4_KelompokX_NIMKetua_NamaKetua`** maksimal **1 hari** setelah sesi dimulai.
