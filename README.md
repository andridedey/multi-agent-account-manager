# Multi Agent Account Manager

Pengelola banyak akun AI/agent dalam satu dashboard: daftar agent, peran,
status, pembagian tugas, dan catatan aktivitas.

Dibuat tanpa dependensi eksternal — hanya Python 3.10+ bawaan
(`http.server` + `sqlite3`), jadi langsung jalan di mana saja dan
gampang diunggah ke GitHub.

## Fitur

- **Agent** — tambah, ubah, hapus akun agent: nama, peran
  (mis. Admin Medsos, Admin Website, Operator SPBE, Operator LAPOR!),
  model/provider, status (aktif, sibuk, istirahat, nonaktif), catatan.
- **Tugas** — buat tugas, tugaskan ke agent, ubah status
  (antre, berjalan, selesai, gagal), prioritas, tenggat.
- **Dashboard** — ringkasan jumlah agent per status, tugas per status,
  daftar agent dan tugas terbaru.
- **Analitik konten** — catat angka asli dari Insight Instagram, Facebook,
  TikTok, YouTube, website: views, jangkauan, suka, komentar, dibagikan,
  disimpan. Dashboard menghitung total, performa per platform, konten
  terlaris, engagement rate, dan jam posting terbaik. Ini cara sah
  menaikkan viewers: posting format yang terbukti bekerja, di jam yang
  terbukti ramai. (Tidak ada bot views palsu — itu melanggar aturan
  platform dan membahayakan akun resmi.)
- **API JSON** — semua data bisa diakses lewat REST sederhana.
- **Keamanan dasar** — kata sandi/API key agent tidak pernah disimpan
  sebagai teks biasa; kolom `credential_ref` hanya menyimpan *referensi*
  (nama variabel lingkungan / nama secret), bukan nilainya.

## Menjalankan

```bash
python3 -m app.server            # http://127.0.0.1:8765
python3 -m app.server --port 9000 --db data.db
```

Buka `http://127.0.0.1:8765` untuk dashboard.

## API

| Metode | Jalur | Keterangan |
|---|---|---|
| GET | `/api/agents` | Daftar agent |
| POST | `/api/agents` | Tambah agent |
| GET | `/api/agents/{id}` | Detail agent |
| PUT | `/api/agents/{id}` | Ubah agent |
| DELETE | `/api/agents/{id}` | Hapus agent |
| GET | `/api/tasks` | Daftar tugas |
| POST | `/api/tasks` | Buat tugas |
| PUT | `/api/tasks/{id}` | Ubah tugas/status |
| DELETE | `/api/tasks/{id}` | Hapus tugas |
| GET | `/api/summary` | Ringkasan dashboard |
| GET/POST | `/api/metrics` | Daftar / catat metrik konten |
| GET | `/api/analytics` | Analitik: total, per platform, terlaris, jam terbaik |

Contoh:

```bash
curl -X POST http://127.0.0.1:8765/api/agents \
  -H 'Content-Type: application/json' \
  -d '{"name":"Agent Medsos","role":"Admin Medsos BPBD","provider":"Muse","status":"aktif"}'
```

## Tes

```bash
python3 -m unittest discover -s tests -v
```

## Struktur

```
app/
  db.py        # skema SQLite + akses data
  server.py    # server HTTP + API + dashboard
  dashboard.html
tests/
  test_manager.py
docs/
  ROADMAP.md
```

## Catatan keamanan

- Jangan pernah commit API key/kata sandi ke GitHub.
- Simpan kredensial di variabel lingkungan atau secret manager,
  lalu tulis *namanya* di kolom `credential_ref`.
- Dashboard ini untuk jaringan lokal/internal; beri autentikasi
  dan HTTPS sebelum dibuka ke publik.
