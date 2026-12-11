# YTDLP-gui

Downloader video & audio berbasis terminal untuk **Termux** (Android), dibangun di atas [yt-dlp](https://github.com/yt-dlp/yt-dlp) dan [FFmpeg](https://ffmpeg.org/). Satu file Python, semua kebutuhan dipasang otomatis.

## Fitur

- **Semua situs yang didukung yt-dlp**: YouTube, Instagram, TikTok, X/Twitter, Facebook, Reddit, SoundCloud, Twitch, dan ribuan lainnya. Ketik `situs` untuk melihat daftarnya.
- **Pilih versi di awal**: Terbaik, Efisien, atau MP3.
- **Mode Efisien**: H.264, maksimal 720p 30fps, lancar diputar di HP lemah dan banyak perangkat. Kalau hasil unduhan belum sesuai, otomatis dikonversi pakai FFmpeg.
- **Folder rapi**: hasil masuk ke `YTDLP-gui/Video` dan `YTDLP-gui/Audio`, dibuat otomatis.
- **Error login / "confirm you're not a bot"**: script minta paste cookies (Netscape atau JSON Cookie-Editor), atau skip kalau tidak mau.
- Banyak link sekaligus, download playlist (opsional), Ctrl+C membatalkan download tanpa keluar dari script.

## Persyaratan

- Android dengan [Termux](https://github.com/termux/termux-app/releases) (disarankan dari F-Droid atau GitHub, bukan Play Store)
- Koneksi internet
- Python 3.9 atau lebih baru (bawaan paket `python` di Termux sudah memenuhi)

FFmpeg, Node.js, yt-dlp, dan yt-dlp-ejs **tidak perlu dipasang manual**. Script mengecek dan memasangnya sendiri.

## Setup

1. Pasang Python dan Git di Termux:

   ```bash
   pkg update -y && pkg install -y python git
   ```

2. (Disarankan) Beri akses penyimpanan supaya hasil download muncul di file manager / galeri:

   ```bash
   termux-setup-storage
   cd ~/storage/downloads
   ```

   Kalau dilewati, hasil tersimpan di folder internal Termux dan sulit dibuka dari aplikasi lain.

3. Ambil script:

   ```bash
   git clone https://github.com/Argonstone-dev/ytdlp-gui/blob/main/README.md
   cd ytdlp-gui
   ```

   Atau cukup salin `ytdlp-gui.py` ke folder pilihanmu.

4. Jalankan:

   ```bash
   python3 ytdlp-gui.py
   ```

Saat pertama dijalankan, script memasang kebutuhan yang belum ada. Proses ini butuh internet dan bisa beberapa menit. Paket Termux lain ikut di-upgrade supaya tidak bentrok. Log pemasangan ada di `ytdlp-setup.log`.

## Cara pakai

Setelah script terbuka, pilih versi hasil download:

| Pilihan | Hasil | Cocok untuk |
|---|---|---|
| 1) Terbaik | Kualitas asli, bisa berat | Perangkat kuat, arsip kualitas tinggi |
| 2) Efisien | H.264, maks 720p 30fps | HP lemah, dibagikan ke banyak perangkat |
| 3) MP3 | Audio saja, 192 kbps | Musik, podcast |

Lalu paste link dan tekan Enter.

| Perintah | Fungsi |
|---|---|
| `mode` | Ganti versi (terbaik / efisien / mp3) |
| `cookies` | Paste cookies login secara manual |
| `playlist` | Nyalakan / matikan download satu playlist penuh |
| `situs` / `situs <nama>` | Lihat atau cari situs yang didukung |
| `update` | Update yt-dlp |
| `bantuan` | Tampilkan menu perintah |
| Enter kosong | Keluar |

Struktur hasil:

```
(folder script)/
├── ytdlp-gui.py
├── cookies.txt          <- dibuat kalau kamu paste cookies
├── ytdlp-setup.log      <- log pemasangan
└── YTDLP-gui/
    ├── Video/           <- mode Terbaik & Efisien
    └── Audio/           <- mode MP3
```

## Kalau muncul error login atau verifikasi robot

Beberapa situs (YouTube, Instagram, dll) kadang meminta login. Script akan menawarkan paste cookies:

1. Login ke situs tersebut di browser HP (Kiwi / Firefox).
2. Export cookies dengan ekstensi **Get cookies.txt LOCALLY** atau **Cookie-Editor**.
3. Paste isinya ke script lalu Enter kosong, atau ketik path file `cookies.txt`. Ketik Enter kosong langsung untuk skip.

Untuk YouTube, cookies yang diexport dari tab Incognito biasanya lebih awet.

> **Penting:** `cookies.txt` berisi kunci login akunmu. Jangan dishare, dan jangan di-commit ke repo. Tambahkan ke `.gitignore`:
>
> ```
> cookies.txt
> ytdlp-setup.log
> YTDLP-gui/
> ```

## Pemecahan masalah

- **Video patah-patah saat diputar**: unduh ulang pakai mode **Efisien**. Mode Terbaik sering menghasilkan VP9 1080p 60fps yang berat di-decode HP lemah.
- **Gagal mengunduh / format tidak ditemukan**: ketik `update` untuk memperbarui yt-dlp. Situs sering berubah dan yt-dlp rutin diperbarui.
- **Pemasangan gagal**: cek internet, atau jalankan `termux-change-repo` lalu coba lagi. Detailnya ada di `ytdlp-setup.log`.
- **Link tidak didukung**: cek linknya, atau cari situsnya dengan `situs <nama>`.

## Disclaimer

Tool ini hanya untuk penggunaan pribadi. Kamu bertanggung jawab memastikan unduhanmu tidak melanggar hak cipta maupun ketentuan layanan situs terkait. Proyek ini tidak berafiliasi dengan YouTube, Instagram, atau situs lain yang didukung, maupun dengan tim yt-dlp dan FFmpeg.

## Credit

Proyek ini hanyalah antarmuka tipis, semua kerja beratnya dilakukan oleh proyek-proyek berikut:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp): mesin ekstraksi dan download
- [yt-dlp-ejs](https://github.com/yt-dlp/ejs): komponen JavaScript yang dibutuhkan yt-dlp untuk YouTube
- [FFmpeg](https://ffmpeg.org/): penggabungan, konversi video, dan ekstraksi audio
- [Node.js](https://nodejs.org/): runtime JavaScript untuk yt-dlp
- [Termux](https://termux.dev/): lingkungan terminal di Android

Masing-masing proyek memiliki lisensinya sendiri; lihat repositori masing-masing.

## Lisensi

Kode di repositori ini dirilis di bawah lisensi [MIT](LICENSE).
