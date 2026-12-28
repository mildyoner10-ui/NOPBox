# NOPBox

NOPBox adalah distribusi berbasis Docker dari **NetBox v4.7.7** (IPAM & DCIM, lisensi Apache-2.0) dengan rebrand penuh: nama, logo (putih-kuning), favicon, dan title diganti menjadi NOPBox. Struktur orkestrasi mengikuti [netbox-community/netbox-docker](https://github.com/netbox-community/netbox-docker).

## Mulai cepat

Prasyarat: Docker Desktop (dengan Docker Compose v2).

```bash
docker compose up -d --build
```

Build pertama membutuhkan ±10–20 menit (install dependensi Python + collectstatic + build docs).

Setelah container sehat:

- Web UI: <http://localhost:8000/>
- Login otomatis dibuat saat start pertama:
  - Username: `admin`
  - Password: `nopbox123` (ubah lewat UI setelah login; lihat juga `SUPERUSER_PASSWORD` di `env/nopbox.env`)

## Struktur

```
NOPBox/
├── netbox-src/          # Source NetBox v4.7.7 (sudah di-rebrand: template, logo, favicon, release name)
├── branding/            # Logo SVG + skrip generate favicon/touch-icon (Pillow)
├── docker/              # Entrypoint, launcher Granian, healthcheck, superuser
├── configuration/       # Konfigurasi NetBox (di-mount ke /etc/netbox/config)
├── env/                 # Secret & environment (DB, Redis, SECRET_KEY, superuser)
├── Dockerfile           # Build image nopbox:v4.7 dari netbox-src
└── docker-compose.yml   # nopbox, nopbox-worker, postgres:18, redis + redis-cache (valkey 9.1)
```

## Menjalankan ulang setelah ubah source/logo

```bash
docker compose up -d --build          # rebuild image lalu restart
docker compose down                   # stop (data persist di volume nopbox-*)
docker compose down -v                # stop + HAPUS SEMUA DATA
```

Ganti logo/favicon: edit `branding/*.svg`, lalu `python branding/generate_icons.py`
(hasil disalin ke `netbox-src/netbox/project-static/img/`), kemudian rebuild image.

## Perubahan rebrand terhadap NetBox asli

| Bagian | Perubahan |
|---|---|
| `templates/base/base.html` | Title `| NOPBox`, favicon `nopbox.ico`, touch-icon |
| `templates/base/layout.html`, `templates/login.html` | Logo `logo_nopbox.svg` |
| `templates/graphql/graphiql.html`, `media_failure.html`, `rest_framework/api.html` | Title/brand NOPBox |
| `utilities/release.py` | Sidebar: `NOPBox Community v4.7.7` |
| Halaman error/exception (`500`, `maintenance_mode`, `import_error`, `permission_error`, `programming_error`), `media_failure`, `home`, `core/system`, plugin & token templates | Semua teks "NetBox" → "NOPBox" |
| `project-static/img/nopbox*.{svg,ico,png}` | Aset logo/favicon baru (putih-kuning) |

Teks yang sengaja dipertahankan: blok "NetBox Labs Support" (hanya render di edisi commercial) dan URL tautan ke forum/dokumentasi NetBox asli (sumber daya nyata).

## Catatan keamanan

- Semua secret (SECRET_KEY, password DB/Redis, superuser) digenerate acak saat project dibuat. Ganti bila ingin produksi.
- `CORS_ORIGIN_ALLOW_ALL=True` dan `ISOLATED_DEPLOYMENT=true` diset di `env/nopbox.env` — sesuaikan untuk produksi.
- Image `nopbox:v4.7` hanya build lokal; tidak dipublish ke registry mana pun.