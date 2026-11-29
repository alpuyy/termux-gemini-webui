# Termux Gemini WebUI

Antarmuka Web (Web UI) lokal yang ringan untuk Gemini AI, dirancang khusus untuk dijalankan di **Termux (Android)** tanpa memerlukan dependensi eksternal yang rumit (hanya menggunakan pustaka bawaan Python 3).

## Fitur
- **Ringan & Cepat**: Dibangun menggunakan Python 3 (`http.server` native) tanpa dependensi Node.js atau pip tambahan.
- **Mobile-Friendly UI**: Desain antarmuka gelap modern dengan gaya chat yang responsif di layar ponsel Android.
- **Streaming/Direct API**: Komunikasi langsung dengan Gemini API menggunakan kunci API (`GEMINI_API_KEY`).
- **Termux Ready**: Berjalan sempurna di dalam Termux lokal.

## Prasyarat
- Termux terinstal di perangkat Android.
- Python 3 terinstal (`pkg install python`).

## Instalasi & Cara Menjalankan

1. Clone atau buat direktori proyek:
   ```bash
   git clone https://github.com/alpuyy/termux-gemini-webui.git
   cd termux-gemini-webui
   ```

2. Salin file contoh konfigurasi `.env.example` menjadi `.env`:
   ```bash
   cp .env.example .env
   ```

3. Edit file `.env` dan masukkan API Key Gemini Anda:
   ```bash
   nano .env
   ```
   (Isi dengan: `GEMINI_API_KEY=AIzaSy...`)

4. Jalankan server web lokal:
   ```bash
   python3 ai_web.py
   ```

5. Buka browser di perangkat Anda (atau via browser luar jika diakses lokal) dan akses:
   ```
   http://localhost:8080
   ```

## Struktur Proyek
```text
termux-gemini-webui/
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── ai_web.py
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
└── tests/
    └── test_ai_web.py
```

## Menjalankan Pengujian (Testing)
Untuk memastikan stabilitas dan keamanan logika server, jalankan unit test dengan perintah:
```bash
python3 -m unittest discover tests
```

## Tips Termux (Wakelock)
Agar server tetap berjalan stabil di latar belakang saat layar Android mati atau aplikasi Termux diminimalkan, aktifkan Termux Wakelock:
```bash
termux-wake-lock
```
Untuk mematikannya kembali:
```bash
termux-wake-unlock
```

## Lisensi
MIT License
