# Manual Guide — NOPBox

Panduan lengkap instalasi, pengisian data (manual & import), dan operasi harian NOPBox (turunan NetBox v4.7).

---

## Daftar Isi

1. [Instalasi](#1-instalasi)
2. [Operasi Harian](#2-operasi-harian)
3. [Login Pertama & Keamanan](#3-login-pertama--keamanan)
4. [Konsep Data Center Infrastructure](#4-konsep-data-center-infrastructure)
5. [Input Data Manual](#5-input-data-manual)
6. [Import File (Bulk Import)](#6-import-file-bulk-import)
7. [Template File](#7-template-file)
8. [Format CSV](#8-format-csv)
9. [Import API (Lanjutan)](#9-import-api-lanjutan)
10. [Backup & Restore](#10-backup--restore)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Instalasi

### Prasyarat

| Komponen | Versi minimum | Catatan |
|----------|---------------|---------|
| Docker | 24.0+ | Docker Desktop (Windows/macOS) atau Docker Engine (Linux) |
| Docker Compose | v2 | Sudah termasuk dalam Docker Desktop |
| RAM | 4 GB | 8 GB disarankan untuk produksi |
| Disk | 10 GB | Untuk image + data |

### Langkah Instalasi

```bash
# 1. Masuk ke direktori proyek
cd NOPBox

# 2. Build image (hanya sekali, atau setelah perubahan source)
docker compose build

# 3. Jalankan semua container
docker compose up -d

# 4. Tunggu sampai semua healthy (±2-3 menit pertama kali)
docker compose ps
```

Hasil yang diharapkan:

```
NAME                   STATUS
nopbox-nopbox-1        Up (healthy)
nopbox-nopbox-worker-1 Up (healthy)
nopbox-postgres-1      Up (healthy)
nopbox-redis-1         Up (healthy)
nopbox-redis-cache-1   Up (healthy)
```

### Konfigurasi

Semua konfigurasi ada di `env/nopbox.env`:

| Variabel | Default | Keterangan |
|----------|---------|------------|
| `SUPERUSER_NAME` | `admin` | Username admin awal |
| `SUPERUSER_PASSWORD` | `nopbox123` | Password admin awal |
| `SUPERUSER_API_TOKEN` | (otomatis) | API token untuk admin |
| `DB_PASSWORD` | (random) | Password PostgreSQL |
| `REDIS_PASSWORD` | (random) | Password Redis |
| `SECRET_KEY` | (random) | Django secret key |
| `ISOLATED_DEPLOYMENT` | `true` | Sembunyikan link marketing upstream |

> **Penting:** Setelah instalasi pertama, ubah `SUPERUSER_PASSWORD` jika perlu. Namun perubahan di file env **tidak** affect user yang sudah ada di database — gunakan Django shell untuk reset password (lihat bagian 3).

---

## 2. Operasi Harian

### Menjalankan

```bash
docker compose up -d        # start semua
docker compose start        # start yang berhenti
docker compose stop         # stop tanpa hapus
docker compose down         # stop + hapus container (data volume tetap)
docker compose down -v      # stop + hapus container + volume (DATA HILANG!)
```

### Monitoring

```bash
docker compose ps                    # status semua container
docker compose logs -f nopbox        # log real-time aplikasi
docker compose logs --tail 50        # 50 baris terakhir
docker compose top                   # proses yang berjalan
docker stats                         # konsumsi resource
```

### Restart

```bash
docker compose restart nopbox        # restart hanya aplikasi
docker compose restart               # restart semua
```

### Update

```bash
# Setelah perubahan source code:
docker compose build nopbox
docker compose up -d
```

---

## 3. Login Pertama & Keamanan

### URL Akses

```
http://localhost:8000/
```

### Kredensial Default

| Field | Value |
|-------|-------|
| Username | `admin` |
| Password | `nopbox123` |

### Mengubah Password

**Via UI:** Login → klik ikon profil (kanan atas) → "Change password"

**Via command line (jika lupa password):**

```bash
docker compose exec nopbox /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py shell --no-startup --no-imports --interface python

# Di dalam shell:
from users.models import User
u = User.objects.get(username='admin')
u.set_password('password-baru')
u.save()
exit()
```

### Membuat API Token

1. Login sebagai admin
2. Klik profil → "API tokens"
3. Klik "+ Add" → beri nama → pilih scope → simpan
4. Token hanya ditampilkan sekali — simpan dengan aman

---

## 4. Konsep Data Center Infrastructure

NOPBox (berbasis NetBox) menggunakan model data hierarkis:

```
Region
└── Site (lokasi fisik)
    ├── Location (ruang/lantai dalam site)
    │   └── Rack (rak server)
    │       └── Device (perangkat jaringan/server)
    │           ├── Interface (port jaringan)
    │           ├── ConsolePort / ConsoleServerPort
    │           ├── PowerPort / PowerOutlet
    │           └── FrontPort / RearPort
    ├── PowerPanel
    │   └── PowerFeed
    └── Cable (koneksi antar device/port)

Tenant (penyewa/langganan)
├── Contact
└── (diterapkan ke Device, IP, VLAN, dll.)

IPAM (IP Address Management)
├── VRF (Virtual Routing and Forwarding)
├── Prefix (block IP)
│   └── IPAddress
├── VLAN
│   └── VLANGroup
└── Aggregate (ringkasan prefix)
```

### Urutan Pengisian yang Disarankan

Urutan ini sama dengan nomor file template (lihat bagian 7) — objek induk selalu lebih dulu:

1. **Region** → grup geografis (opsional tapi disarankan)
2. **Tenant** → pelanggan/organisasi (opsional)
3. **Contact** → narahubung/NOC (opsional)
4. **Site** → lokasi data center
5. **Rack** → rak dalam site
6. **Device Role** → peran perangkat (router, switch, firewall)
7. **Manufacturer** → produsen perangkat
8. **Device Type** → tipe/model perangkat
9. **Device** → perangkat fisik
10. **Interface** → port pada device
11. **Cable** → koneksi antar port
12. **VRF** → tabel routing virtual
13. **Prefix** → blok IP
14. **IPAddress** → alamat IP spesifik
15. **VLAN Group** → grup VLAN
16. **VLAN** → Virtual LAN
17. **Tag** → label kustom (opsional)

---

## 5. Input Data Manual

### 5.1 Membuat Region

1. Navigasi: **Organization → Regions**
2. Klik **+ Add** (tombol hijau kanan atas)
3. Isi form:
   - **Name**: `Jakarta` (nama bebas)
   - **Slug**: `rg-jkt` (otomatis terisi, bisa diubah — huruf kecil, tanpa spasi)
   - **Parent**: (kosongkan jika top-level, atau pilih region induk)
   - **Description**: deskripsi opsional
4. Klik **Create**

### 5.2 Membuat Site

1. Navigasi: **Organization → Sites**
2. Klik **+ Add**
3. Isi form:
   - **Name**: `DC Jakarta 1`
   - **Slug**: `dc-jkt-1`
   - **Status**: `Active`
   - **Region**: pilih `Jakarta` (yang dibuat di atas)
   - **Tenant**: (opsional — jika site milik tenant tertentu)
   - **Facility**: ID gedung/fasilitas (opsional)
   - **Time Zone**: `Asia/Jakarta`
   - **Physical Address**: alamat lengkap
   - **Latitude/Longitude**: koordinat GPS (opsional, untuk peta)
4. Klik **Create**

### 5.3 Membuat Rack

1. Navigasi: **Organization → Racks**
2. Klik **+ Add**
3. Isi form:
   - **Site**: pilih `DC Jakarta 1`
   - **Name**: `Rack-01`
   - **Status**: `Active`
   - **Form Factor**: `4-post frame` (rak standar 4 tiang), `2-post frame`, atau `4-post cabinet`
   - **Width**: `19` (inchi — standar rack; `23` untuk rack jaringan/telekomunikasi)
   - **U Height**: `42` (jumlah unit rack, 1U = 44.45mm)
   - **Desc Units**: centang (`true`) bila tiap unit punya label deskriptif; kosongkan bila tidak
   - **Serial/AIrt Tag**: nomor seri/aset (opsional)
   - **Airflow**: `Front-to-Back` (standar)
4. Klik **Create**

### 5.4 Membuat Device

1. Navigasi: **DCIM → Devices**
2. Klik **+ Add**
3. Isi form:
   - **Name**: `sw-core-01` (hostname, huruf kecil tanpa spasi)
   - **Role**: pilih Device Role (buat dulu jika belum ada: **DCIM → Device Roles → + Add**)
   - **Site**: pilih `DC Jakarta 1`
   - **Rack**: pilih `Rack-01`
   - **Position**: `42` (posisi U dalam rack, hitung dari bawah)
   - **Face**: `Front` (atau `Rear` untuk perangkat dual-face)
   - **Status**: `Active`
   - **Manufacturer**: pilih manufacturer (buat dulu: **DCIM → Manufacturers → + Add**)
   - **Device Type**: pilih tipe (buat dulu: **DCIM → Device Types → + Add**)
   - **Serial Number**: nomor seri (opsional)
   - **Asset Tag**: label aset (opsional)
   - **Platform**: OS platform (opsional, untuk config management)
4. Klik **Create**

> **Tips:** Untuk device virtual (VM), isi **Cluster** bukan Rack/Position.

### 5.5 Membuat Interface

1. Navigasi: **DCIM → Devices** → klik nama device → tab **Interfaces**
2. Klik **+ Add**
3. Isi form:
   - **Device**: sudah terisi (otomatis)
   - **Name**: `Gi1/0/1` (nama port, mengikuti naming convention vendor)
   - **Type**: `1000base-t` (Gigabit Ethernet) atau `10gbase-x-sfpp` (10G SFP+)
   - **Speed**: `1000` (Mbps) — biasanya auto-terisi dari type
   - **MTU**: `1500` (default) atau `9000` (jumbo frames)
   - **Management Only**: centang jika interface khusus manajemen (OOB)
   - **Description**: deskripsi (misal: "Uplink ke ISP A")
   - **Mode**: `Access` / `Trunk` / `Tagged` (untuk switch port)
   - **Untagged VLAN**: VLAN default untuk access mode
   - **Tagged VLANs**: VLAN yang di-tag untuk trunk mode
4. Klik **Create**

### 5.6 Membuat Cable

1. Navigasi: **DCIM → Cables**
2. Klik **+ Add**
3. Isi form:
   - **Side A**:
     - **Type**: `dcim.interface` (atau console port, power port, dll.)
     - **Device**: pilih device A
     - **Name**: pilih port A (misal: `Gi1/0/1`)
   - **Side B**:
     - **Type**: `dcim.interface`
     - **Device**: pilih device B
     - **Name**: pilih port B
   - **Status**: `Connected`
   - **Type**: `cat6a` (tipe kabel)
   - **Length**: panjang kabel (opsional)
4. Klik **Create**

> **Alternatif cepat:** Dari halaman Interface detail, klik link "Connect" di kolom Cable.

### 5.7 Membuat VRF

1. Navigasi: **IPAM → VRFs**
2. Klik **+ Add**
3. Isi form:
   - **Name**: `VRF-CORE`
   - **RD (Route Distinguisher)**: `65001:100` (format: `<ASN>:<value>` atau `<IP>:<value>`)
   - **Tenant**: (opsional)
   - **Enforce Unique**: centang jika IP tidak boleh duplikat antar VRF
   - **Import/Export Targets**: RT untuk BGP (opsional, format `65001:100`)
4. Klik **Create**

### 5.8 Membuat Prefix

1. Navigasi: **IPAM → Prefixes**
2. Klik **+ Add**
3. Isi form:
   - **Prefix**: `10.10.0.0/16` (format CIDR)
   - **Status**: `Active`
   - **VRF**: pilih VRF (opsional, default = global)
   - **Tenant**: (opsional)
   - **Role**: `Infrastructure` / `Server` / dll. (opsional)
   - **Is Pool**: centang jika prefix adalah pool alamat (bukan alokasi langsung)
   - **Description**: deskripsi
4. Klik **Create**

### 5.9 Membuat IPAddress

1. Navigasi: **IPAM → IP Addresses**
2. Klik **+ Add**
3. Isi form:
   - **Address**: `10.10.1.11/24` (format: IP/CIDR)
   - **Status**: `Active`
   - **VRF**: pilih VRF (harus sesuai dengan prefix induk)
   - **Tenant**: (opsional)
   - **Device**: device yang menggunakan IP ini (opsional)
   - **Interface**: interface yang memiliki IP ini (opsional)
   - **NAT (IP)**: centang jika ini IP NAT
   - **DNS Name**: hostname DNS (opsional)
   - **Description**: deskripsi
4. Klik **Create**

### 5.10 Membuat VLAN

1. Navigasi: **IPAM → VLANs**
2. Klik **+ Add**
3. Isi form:
   - **Site**: pilih site (wajib untuk VLAN per-site)
   - **VLAN Group**: (opsional, untuk grouping)
   - **VLAN ID (VID)**: `100` (1-4094)
   - **Name**: `Users-Tenant-A`
   - **Status**: `Active`
   - **Tenant**: (opsional)
   - **Role**: (opsional)
   - **Description**: deskripsi
4. Klik **Create**

### 5.11 Membuat Tenant & Contact

**Tenant:**
1. Navigasi: **Organization → Tenants**
2. Klik **+ Add**
3. Isi: **Name** (`Tenant A`), **Slug** (otomatis), **Description**
4. Klik **Create**

**Contact:**
1. Navigasi: **Organization → Contacts**
2. Klik **+ Add**
3. Isi:
   - **Name**: `Budi Santoso`
   - **Title**: `NOC Lead` (opsional)
   - **Phone**: `+62 21 555 1001`
   - **Email**: `budi@corp.local`
   - **Address**: alamat (opsional)
4. Klik **Create**

---

## 6. Import File (Bulk Import)

NOPBox mendukung import massal via **CSV**, **JSON**, atau **YAML** untuk hampir semua tipe objek.

### Cara Menggunakan Import UI

1. Navigasi ke daftar objek yang ingin diimport (misal: **DCIM → Sites**)
2. Klik tombol **Import** di kanan atas (di samping tombol "Add")
3. Pilih **Format**: CSV / JSON / YAML
4. Pilih **Delimiter** (khusus CSV): Auto / Comma / Semicolon / Tab
5. Upload file atau paste data langsung ke text area
6. Klik **Import** → preview ditampilkan
7. Periksa error (jika ada) → perbaiki → import ulang
8. Jika preview OK, klik **Import** lagi untuk konfirmasi

### Alur Import yang Benar

```
1. Persiapan data (spreadsheet → export CSV)
2. Pastikan header sesuai (lihat bagian 8)
3. Import objek induk dulu (Region → Site → Rack → Device)
4. Import objek anak (Interface, Cable, IP, VLAN)
5. Verifikasi hasil (cek jumlah objek, cek relasi)
```

### Import dengan ID (Update Existing)

Jika kolom `id` ada di CSV:
- **ID ada** → update objek yang sudah ada
- **ID kosong/tidak ada** → buat objek baru

Ini memungkinkan Anda:
1. Export data existing → dapat CSV dengan semua field + ID
2. Modifikasi data di spreadsheet
3. Re-import → objek terupdate

### Export Existing sebagai Template

1. Navigate ke daftar objek (misal: **DCIM → Devices**)
2. Klik **Export** (kanan atas)
3. Pilih format: CSV / JSON / YAML
4. File berisi semua field + data existing
5. Gunakan sebagai template: hapus baris data, sisakan header + tambah data baru

---

## 7. Template File

Direktori `templates-import/` berisi template CSV siap pakai untuk objek-objek utama:

| File | Objek | Deskripsi |
|------|-------|-----------|
| `01-regions.csv` | Region | Grup geografis |
| `02-tenants.csv` | Tenant | Pelanggan/organisasi |
| `03-contacts.csv` | Contact | Kontak/NOC |
| `04-sites.csv` | Site | Lokasi data center |
| `05-racks.csv` | Rack | Rak server |
| `06-device-roles.csv` | Device Role | Peran perangkat (router/switch/firewall) |
| `07-manufacturers.csv` | Manufacturer | Produsen perangkat |
| `08-device-types.csv` | Device Type | Tipe/model perangkat |
| `09-devices.csv` | Device | Perangkat jaringan/server |
| `10-interfaces.csv` | Interface | Port jaringan |
| `11-cables.csv` | Cable | Koneksi antar port |
| `12-vrfs.csv` | VRF | Routing table virtual |
| `13-prefixes.csv` | Prefix | Blok IP (CIDR) |
| `14-ip-addresses.csv` | IPAddress | Alamat IP |
| `15-vlan-groups.csv` | VLAN Group | Grup VLAN |
| `16-vlans.csv` | VLAN | Virtual LAN |
| `17-tags.csv` | Tag | Label kustom |

> **Catatan:** File dinamai dengan nomor **urutan dependensi** — nomor lebih kecil adalah objek induk yang harus diimpor lebih dulu.

### Cara Menggunakan Template

1. **Edit template** di spreadsheet (Excel, Google Sheets, LibreOffice)
   - Hapus baris contoh (baris data)
   - Tambahkan data Anda
   - **PENTING:** Jangan hapus baris header (baris pertama)
   - Save As → CSV (Comma delimited)

2. **Import via UI:**
   - Buka objek yang sesuai (misal: DCIM → Sites)
   - Klik **Import** → upload file CSV
   - Periksa preview → Import

3. **Import via API** (untuk otomasi):
   Gunakan REST API, bukan UI — lihat **bagian 9**. Bila file perlu ditempatkan di dalam container lebih dulu:
   ```bash
   docker compose cp templates-import/04-sites.csv nopbox:/tmp/
   ```

### Urutan Import yang Disarankan

Import berurutan sesuai nomor file (01 → 17). Nomor mencerminkan dependensi: objek induk (region, tenant, site, rack, device) harus ada sebelum objek anak (interface, cable, IP, VLAN) merujuknya.

```
01-regions.csv        → 02-tenants.csv      → 03-contacts.csv
→ 04-sites.csv        → 05-racks.csv        → 06-device-roles.csv
→ 07-manufacturers.csv → 08-device-types.csv → 09-devices.csv
→ 10-interfaces.csv   → 11-cables.csv       → 12-vrfs.csv
→ 13-prefixes.csv     → 14-ip-addresses.csv → 15-vlan-groups.csv
→ 16-vlans.csv        → 17-tags.csv
```

Objek opsional (region, tenant, contact, tag) boleh dilewati bila tidak dipakai — tetapi tetap ikuti urutan relatif yang tersisa.

> **Catatan:** Template menggunakan header field yang **persis sama** dengan yang diharapkan NOPBox. Header diekstrak langsung dari form import class di source code.

---

## 8. Format CSV

### Aturan Dasar

1. **Baris pertama = header** (nama field, pisahkan dengan koma)
2. **Baris berikutnya = data** (sesuai urutan header)
3. **Encoding**: UTF-8
4. **Delimiter**: koma (default), titik koma, atau tab
5. **Quote**: gunakan tanda kutip ganda `"` untuk field yang mengandung koma/baru

### Field Umum (Hampir Semua Objek)

| Field | Wajib | Keterangan |
|-------|-------|------------|
| `name` | Ya* | Nama unik objek |
| `slug` | Tidak | URL-friendly name (otomatis dari name jika kosong) |
| `status` | Ya* | Status: `active`, `planned`, `decommissioning`, dll. |
| `description` | Tidak | Deskripsi bebas |
| `comments` | Tidak | Catatan internal |
| `tags` | Tidak | Tag (slug, dipisahkan koma dalam quotes) |
| `owner` | Tidak | Username pemilik |
| `id` | Tidak | ID numerik — jika ada = update, jika kosong = create |

*\# Tergantung objek, beberapa tidak punya name/status*

### Foreign Key (Relasi)

Relasi antar-objek diisi dengan **nama** objek yang sudah ada — bukan ID, bukan slug. Objek yang dirujuk harus sudah dibuat lebih dulu (impor induk terlebih dahulu):

```csv
name,status,site
DC Baru,active,DC Jakarta 1
```

Kolom `site` mengisi relasi ke Site bernama "DC Jakarta 1".

**Pengecualian** — beberapa field diselesaikan lewat atribut lain:

| Kolom | Diselesaikan lewat | Contoh nilai |
|-------|--------------------|--------------|
| `tags` | **slug** Tag | `critical,production` |
| `vlan` (pada prefix) | **vid** VLAN (angka ID) | `100` |
| `device_type` | **model** Device Type | `Cisco Catalyst 9300` |
| `rack_type` | **model** Rack Type | `APC AR3100` |
| `owner` | **username** user | `admin` |

Jika relasi error "not found", pastikan objeknya sudah ada dan atribut yang dipakai persis seperti tabel di atas.

### Tags

```csv
name,tags
sw-core-01,"critical,production"
```

Tags harus berupa **slug** (huruf kecil, tanpa spasi). Buat tag dulu via **Organization → Tags** atau import `17-tags.csv`.

### Boolean

Gunakan `true`/`false` (huruf kecil):

```csv
name,mgmt_only
lo0,true
eth0,false
```

### Tanggal

Format ISO: `YYYY-MM-DD` atau `YYYY-MM-DD HH:MM:SS`

```csv
name,install_date
circuit-01,2024-01-15
```

### Choice Fields

Gunakan nilai **exact** dari pilihan (case-sensitive):

| Field | Pilihan umum |
|-------|-------------|
| `status` | `active`, `planned`, `staged`, `decommissioning`, `offline` |
| `face` | `front`, `rear` |
| `form_factor` | `2-post-frame`, `4-post-frame`, `4-post-cabinet`, `wall-frame` |
| `type` (interface) | `1000base-t`, `10gbase-x-sfpp`, `40gbase-x-qsfpp`, `virtual` |
| `mode` (interface) | `access`, `tagged`, `tagged-all`, `false` |

### Format Khusus & Jebakan Umum

| Field | Format / catatan |
|-------|------------------|
| `color` | Hex 6 digit huruf kecil, **tanpa** `#`: `ff0000` (bukan `#FF0000`) |
| `speed` (interface) | Dalam **Kbps**: 1G = `1000000`, 10G = `10000000`, 40G = `40000000` |
| `vid_ranges` (VLAN group) | Kosong = default (semua VLAN, ID 1-4094). Untuk membatasi, isi range misal `1-4094` atau `100,200-300`. |
| `is_primary` / `is_oob` (IP address) | Butuh kolom `interface` terisi. Tanpa interface, set keduanya `false`. |
| `color` + `weight` (tag) | Keduanya **wajib** saat import tag. |
| `width` (rack) | Dalam **inchi**: `19` (standar) atau `23`. |
| `desc_units` (rack) | Boolean: `true`/`false`. |

### Contoh CSV Lengkap

```csv
name,slug,status,region,description,time_zone
DC Jakarta 1,dc-jkt-1,active,RG-JKT,"Data center utama Jakarta",Asia/Jakarta
DC Surabaya 1,dc-sby-1,planned,RG-SBY,"Disaster recovery",Asia/Jakarta
```

---

## 9. Import API (Lanjutan)

Untuk otomasi atau integrasi dengan sistem lain:

### Membuat API Token

1. Login → profil → **API tokens** → **+ Add**
2. Beri nama, pilih scope (minimal: `dcim.add_site`, `ipam.add_prefix`, dll.)
3. Simpan token (hanya ditampilkan sekali)

### Import via cURL

```bash
# Example: import sites via API
curl -X POST http://localhost:8000/api/dcim/sites/ \
  -H "Authorization: Token <YOUR_API_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "DC Baru",
    "slug": "dc-baru",
    "status": "active",
    "region": "RG-JKT"
  }'
```

### Import Mass via Script

```python
#!/usr/bin/env python3
"""Import CSV via NetBox API."""

import csv
import requests

BASE_URL = "http://localhost:8000"
API_TOKEN = "your-api-token-here"
HEADERS = {"Authorization": f"Token {API_TOKEN}"}

def import_csv(endpoint, csv_file):
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Bersihkan nilai kosong
            data = {k: v for k, v in row.items() if v}
            resp = requests.post(
                f"{BASE_URL}/api/{endpoint}/",
                headers=HEADERS,
                json=data
            )
            if resp.status_code in (201, 200):
                print(f"OK: {row.get('name', 'unknown')}")
            else:
                print(f"ERROR: {row.get('name')} -> {resp.text}")

# Import sites
import_csv("dcim/sites", "templates-import/02-sites.csv")
```

### Endpoint API Umum

| Objek | Endpoint |
|-------|----------|
| Sites | `/api/dcim/sites/` |
| Racks | `/api/dcim/racks/` |
| Devices | `/api/dcim/devices/` |
| Interfaces | `/api/dcim/interfaces/` |
| Cables | `/api/dcim/cables/` |
| Prefixes | `/api/ipam/prefixes/` |
| IP Addresses | `/api/ipam/ip-addresses/` |
| VLANs | `/api/ipam/vlans/` |
| VRFs | `/api/ipam/vrfs/` |
| Tenants | `/api/tenancy/tenants/` |

Dokumentasi API lengkap: `http://localhost:8000/api/docs/` (jika docs di-enable) atau `http://localhost:8000/api/` untuk browse.

---

## 10. Backup & Restore

Nilai penting di instalasi ini:
- User dan database PostgreSQL adalah **`nopbox`** (bukan `netbox`). User ini berbeda dari user web UI (`admin`).
- Saat restore, **postgres tetap dinyalakan**; yang dihentikan hanya `nopbox` dan `nopbox-worker`. Jangan jalankan `docker compose down` sebelum `exec postgres` (container akan berhenti sehingga `exec` gagal).
- Format backup yang disarankan: **custom format** `pg_dump -Fc` (`.dump`). Lebih kecil dan bisa dipulihkan dengan `pg_restore`.
- **Hindari redirect `>` langsung ke file di Windows PowerShell** untuk `pg_dump`: PowerShell lama mengubah output biner menjadi teks UTF-16 sehingga file backup rusak. Gunakan `-f` di container lalu `docker compose cp` seperti di bawah (aman di Bash maupun PowerShell).

### 10.1 Backup Database

Buat dump di dalam container lalu salin ke folder proyek:

```bash
docker compose exec -T postgres pg_dump -U nopbox -d nopbox -Fc --no-owner -f /tmp/nopbox-backup.dump
docker compose cp postgres:/tmp/nopbox-backup.dump ./nopbox-backup.dump
docker compose exec -T postgres rm -f /tmp/nopbox-backup.dump
```

Simpan juga konfigurasi & secret lokal (tidak tersimpan di database):

```bash
cp -r env/ env-backup/
cp -r configuration/ config-backup/
```

### 10.2 Restore Database

> **Peringatan:** prosedur ini **menghapus seluruh isi database `nopbox` saat ini** dan menggantinya dengan isi backup.

Persiapan penting:
1. Pastikan versi aplikasi cocok. NOPBox ini adalah **NetBox v4.7.7**. Backup dari versi NetBox lebih baru tidak bisa di-restore ke sini. Backup dari versi lebih lama akan otomatis di-migrate saat container start (uji di staging dulu).
2. **Jika backup berasal dari instance NetBox/NOPBox lain:**
   - Idealnya samakan `SECRET_KEY` dan `API_TOKEN_PEPPER_1` di `env/nopbox.env` dengan milik instance asal. Setelah mengubahnya, jalankan `docker compose up -d`.
   - Jika tidak sama:
     - Beda `SECRET_KEY` → password login lama **tidak berlaku** (hash password Django bergantung pada `SECRET_KEY`), dan secret webhook terenkripsi tidak bisa dibaca.
     - Beda `API_TOKEN_PEPPER_1` → **semua API token lama tidak valid** (token di-hash memakai pepper ini) dan harus dibuat ulang lewat UI.
   - Kredensial login yang digunakan setelah restore adalah **user di dalam database hasil restore**, bukan `SUPERUSER_*` di `.env` (`super_user.py` tidak menimpa user yang sudah ada).

Langkah restore untuk format **custom `.dump`** (hasil `pg_dump -Fc`):

```bash
# 1. Hentikan aplikasi (postgres tetap berjalan)
docker compose stop nopbox nopbox-worker

# 2. Opsional: cadangkan DB yang sekarang sebagai pengaman
# docker compose exec -T postgres pg_dump -U nopbox -d nopbox -Fc --no-owner -f /tmp/pre-restore.dump
# docker compose cp postgres:/tmp/pre-restore.dump ./pre-restore.dump

# 3. Drop & buat ulang database bersih
docker compose exec -T postgres psql -U nopbox -d postgres -c "DROP DATABASE IF EXISTS nopbox WITH (FORCE);"
docker compose exec -T postgres psql -U nopbox -d postgres -c "CREATE DATABASE nopbox OWNER nopbox ENCODING 'UTF8';"

# 4. Salin file backup ke container postgres
docker compose cp nopbox-backup.dump postgres:/tmp/restore.dump

# 5. Jalankan pg_restore
docker compose exec -T postgres pg_restore -U nopbox -d nopbox --no-owner --exit-on-error /tmp/restore.dump

# 6. Bersihkan file sementara
docker compose exec -T postgres rm -f /tmp/restore.dump

# 7. Nyalakan kembali aplikasi
docker compose up -d nopbox nopbox-worker
```

Langkah restore untuk format **SQL teks `.sql`** (hasil `pg_dump` tanpa `-Fc`):

```bash
docker compose stop nopbox nopbox-worker
docker compose exec -T postgres psql -U nopbox -d postgres -c "DROP DATABASE IF EXISTS nopbox WITH (FORCE);"
docker compose exec -T postgres psql -U nopbox -d postgres -c "CREATE DATABASE nopbox OWNER nopbox ENCODING 'UTF8';"
docker compose cp nopbox-backup.sql postgres:/tmp/restore.sql
docker compose exec -T postgres psql -U nopbox -d nopbox -v ON_ERROR_STOP=1 -f /tmp/restore.sql
docker compose exec -T postgres rm -f /tmp/restore.sql
docker compose up -d nopbox nopbox-worker
```

Reset password admin jika password lama tidak bisa dipakai (misal karena `SECRET_KEY` berbeda):

```bash
docker compose exec nopbox python /opt/netbox/netbox/manage.py changepassword admin
# atau buat superuser baru:
docker compose exec nopbox python /opt/netbox/netbox/manage.py createsuperuser
```

Verifikasi setelah restore:

```bash
docker compose ps
docker compose logs --no-color --tail 50 nopbox
docker compose exec -T postgres psql -U nopbox -d nopbox -c "SELECT count(*) FROM django_migrations;"
```

Buka `http://localhost:8000/` dan pastikan data sudah muncul (sites, devices, prefix/IP, VLAN). Tunggu status container `healthy`.

### 10.3 Backup & Restore Volume (Media)

Backup database tidak menyertakan file upload (gambar/attachment) di volume media. Volume di proyek ini:
- `nopbox_nopbox-postgres` — data PostgreSQL
- `nopbox_nopbox-media-files` — `/opt/netbox/netbox/media` (lampiran & gambar)
- `nopbox_nopbox-reports-files`, `nopbox_nopbox-scripts-files` — reports & scripts custom
- `nopbox_nopbox-redis-data`, `nopbox_nopbox-redis-cache-data` — antrian/cache (tidak wajib di-backup)

Backup volume media:

```bash
docker compose stop nopbox nopbox-worker
docker run --rm -v nopbox_nopbox-media-files:/data:ro -v "${PWD}:/backup" alpine \
  tar czf /backup/nopbox-media-backup.tar.gz -C /data .
docker compose up -d nopbox nopbox-worker
```

Restore volume media (ganti nama file arsip sesuai backup Anda; hati-hati, isi volume dihapus dulu):

```bash
docker run --rm -v nopbox_nopbox-media-files:/data -v "${PWD}:/backup:ro" alpine \
  sh -c "rm -rf /data/* && tar xzf /backup/nopbox-media-backup.tar.gz -C /data"
```

Catatan untuk PowerShell: `${PWD}` otomatis berisi path folder proyek; di PowerShell Windows Docker Desktop sebaiknya jalankan perintah `docker run` tersebut dari PowerShell normal tanpa tambahan quoting yang mengubah path.

### 10.4 Automated Backup (Cron Linux)

```bash
# /etc/cron.daily/nopbox-backup
#!/bin/bash
set -e
cd /path/to/NOPBox
STAMP=$(date +%Y%m%d)
docker compose exec -T postgres pg_dump -U nopbox -d nopbox -Fc --no-owner -f /tmp/nopbox-$STAMP.dump
docker compose cp postgres:/tmp/nopbox-$STAMP.dump /backups/nopbox-$STAMP.dump
docker compose exec -T postgres rm -f /tmp/nopbox-$STAMP.dump
# Retensi 30 hari
find /backups -name "nopbox-*.dump" -mtime +30 -delete
```

---

## 11. Troubleshooting

### Container Tidak Start

```bash
# Cek log
docker compose logs nopbox
docker compose logs postgres

# Cek status
docker compose ps -a

# Restart bersih
docker compose down
docker compose up -d
```

### Database Connection Error

```bash
# Cek postgres healthy
docker compose exec postgres pg_isready -U netbox

# Cek koneksi dari aplikasi
docker compose exec nopbox /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py dbshell
```

### Migration Error

```bash
# Jalankan migration manual
docker compose exec nopbox /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py migrate

# Cek status migration
docker compose exec nopbox /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py showmigrations
```

### Reset Admin Password

```bash
docker compose exec nopbox /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py shell --no-startup --no-imports --interface python
```

```python
from users.models import User
u = User.objects.get(username='admin')
u.set_password('password-baru')
u.save()
```

### RSS Feed Tidak Muncul

Widget "NOPBox News" memerlukan koneksi internet keluar. Cek:

```bash
# Test dari dalam container
docker compose exec nopbox curl -s https://isc.sans.edu/rssfeed.xml | head -5

# Jika timeout, cek firewall/proxy Docker
docker compose exec nopbox cat /etc/resolv.conf
```

Pastikan `ISOLATED_DEPLOYMENT=true` tidak memblokir (sudah dikonfigurasi dengan `requires_internet: false` di widget).

### Import Gagal: "Unknown header"

Header CSV harus **persis sama** dengan field yang diharapkan. Cek:
- Typo pada nama field
- Field tidak support import (beberapa field read-only)
- Gunakan export existing sebagai referensi header

### Import Gagal: "Invalid choice"

Nilai choice fields harus exact (case-sensitive):
- `Active` bukan `active` → cek dokumentasi field
- Untuk status, gunakan: `active`, `planned`, `decommissioning`, dll.

### Import Gagal: "This field is required"

Beberapa field bersifat wajib di form import walau opsional di UI. Contoh paling umum:
- **Tag**: `color` dan `weight` wajib — isi keduanya.
- **FK wajib** (misal `device` pada interface): pastikan objek induk terisi dan sudah diimpor.

### Performa Lambat

```bash
# Cek resource
docker stats

# Cek database size
docker compose exec postgres psql -U netbox -c "SELECT pg_size_pretty(pg_database_size('netbox'));"

# Vacuum database (jarang diperlukan, tapi bisa bantu)
docker compose exec postgres psql -U netbox -c "VACUUM ANALYZE;"
```

---

## Referensi Cepat

### Status Values

| Status | Keterangan |
|--------|------------|
| `active` | Sedang digunakan |
| `planned` | Direncanakan |
| `staged` | Tahap instalasi |
| `decommissioning` | Sedang dinonaktifkan |
| `decommissioned` | Sudah dinonaktifkan |
| `offline` | Tidak tersedia |
| `maintenance` | Dalam pemeliharaan |

### Interface Types Umum

| Type | Keterangan |
|------|------------|
| `1000base-t` | Gigabit Ethernet (copper) |
| `10gbase-x-sfpp` | 10 Gigabit SFP+ |
| `40gbase-x-qsfpp` | 40 Gigabit QSFP+ |
| `100gbase-x-qsfp28` | 100 Gigabit QSFP28 |
| `virtual` | Virtual interface |
| `wireless` | Wireless interface |

### Peran Device Role Umum

| Role | Keterangan |
|------|------------|
| `router` | Router |
| `switch` | Switch |
| `firewall` | Firewall |
| `server` | Server |
| `storage` | Storage array |
| `load-balancer` | Load balancer |

---

## Dukungan

- **Dokumentasi NetBox:** https://netboxlabs.com/docs/netbox/
- **Forum Komunitas:** https://forum.netboxlabs.com/
- **Laporkan Bug:** https://github.com/netbox-community/netbox/issues

---

*Dokumen ini dibuat untuk NOPBox v4.7 — turunan NetBox Community Edition.*