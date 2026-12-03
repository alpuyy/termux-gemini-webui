# 🤖 Termux Gemini WebUI

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Termux](https://img.shields.io/badge/Termux-Android-000000?style=for-the-badge&logo=android&logoColor=white)](https://termux.dev/)
[![Gemini API](https://img.shields.io/badge/Google-Gemini%20AI-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

*Antarmuka Web lokal yang ringan, cepat, dan modern untuk Gemini AI langsung di perangkat Android Anda menggunakan Termux.*

</div>

---

## ✨ Fitur Unggulan

- **🚀 Sangat Ringan & Tanpa Bloatware**: Dibangun menggunakan modul bawaan Python 3 (`http.server`) tanpa dependensi eksternal yang rumit (tidak butuh Node.js, npm, atau pip tambahan).
- **📱 Mobile-Friendly UI**: Antarmuka web gelap (*dark mode*) yang elegan, responsif, dan dioptimalkan untuk layar ponsel Android.
- **⚡ Direct & Streaming API**: Komunikasi langsung dengan Google Gemini API menggunakan kunci API pribadi (`GEMINI_API_KEY`).
- **🔒 Privasi Terjaga**: Berjalan secara lokal di perangkat Anda (`localhost`), data percakapan aman di perangkat Anda.
- **🛠️ Termux Ready**: Diuji dan dirancang khusus agar berjalan mulus di lingkungan Termux.

---

## 🛠️ Teknologi yang Digunakan

| Komponen | Teknologi |
| :--- | :--- |
| **Backend** | ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) Python 3 (Native HTTP Server) |
| **Frontend** | ![HTML5](https://img.shields.io/badge/-HTML5-E34F26?logo=html5&logoColor=white) ![CSS3](https://img.shields.io/badge/-CSS3-1572B6?logo=css3&logoColor=white) ![JavaScript](https://img.shields.io/badge/-JavaScript-F7DF1E?logo=javascript&logoColor=black) Vanilla HTML5, CSS3, & JS |
| **Environment** | ![Termux](https://img.shields.io/badge/-Termux-000000?logo=termux&logoColor=white) Termux / Android |
| **AI Engine** | ![Google Gemini](https://img.shields.io/badge/-Google%20Gemini-4285F4?logo=google&logoColor=white) Google Gemini API |

---

## 📋 Prasyarat

Sebelum memulai, pastikan perangkat Android Anda telah terinstal:
1. **Termux** (Disarankan mengunduh versi terbaru dari [F-Droid](https://f-droid.org/packages/com.termux/) atau GitHub resmi).
2. **Python 3** terinstal di Termux (`pkg install python`).

---

## 🚀 Panduan Instalasi & Penggunaan

Buka aplikasi Termux Anda dan jalankan perintah berikut secara berurutan:

### 1. Kloning Repositori
```bash
git clone https://github.com/alpuyy/termux-gemini-webui.git
cd termux-gemini-webui
```

### 2. Konfigurasi Lingkungan (`.env`)
Salin file templat konfigurasi dan edit menggunakan editor teks favorit Anda:
```bash
cp .env.example .env
nano .env
```
Masukkan kunci API Gemini Anda (`GEMINI_API_KEY`):
```env
GEMINI_API_KEY=AIzaSyYourApiKeyHere...
```
*(Simpan dan keluar dari editor, misalnya di nano tekan `Ctrl+O`, `Enter`, lalu `Ctrl+X`)*

### 3. Jalankan Server Web Lokal
```bash
python3 ai_web.py
```

### 4. Akses di Browser
Buka browser web di ponsel Anda dan akses alamat berikut:
```text
http://localhost:8080
```

---

## 📂 Struktur Proyek

```text
termux-gemini-webui/
├── 📄 .env.example      # Templat konfigurasi environment
├── 📄 .gitignore        # Aturan pengabaian file Git
├── ⚖️ LICENSE           # Lisensi MIT
├── 📖 README.md         # Dokumentasi proyek
├── 🐍 ai_web.py         # Server backend Python native
├── 📁 static/
│   ├── 🌐 index.html    # Antarmuka web utama
│   ├── 🎨 style.css     # Styling tampilan (Dark Theme)
│   └── ⚡ script.js     # Logika interaksi chat & API
└── 🧪 tests/
    └── 🔬 test_ai_web.py# Unit testing server
```

---

## 🧪 Menjalankan Pengujian (Testing)

Untuk memastikan kestabilan kode backend, jalankan unit test dengan perintah:
```bash
python3 -m unittest discover tests
```

---

## 🔋 Tips Termux: Wakelock
Agar server web tetap aktif di latar belakang saat layar ponsel mati atau Termux diminimalkan:
```bash
termux-wake-lock
```
Untuk mematikannya kembali:
```bash
termux-wake-unlock
```

---

## 📄 Lisensi

Proyek ini dilisensikan di bawah [MIT License](LICENSE).
