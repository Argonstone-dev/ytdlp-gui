#!/usr/bin/env python3
"""Downloader universal untuk Termux (yt-dlp + ffmpeg).

Semua situs yang didukung yt-dlp bisa dipakai (YouTube, Instagram, TikTok,
X/Twitter, Facebook, Reddit, SoundCloud, dst). Ketik 'situs' buat lihat daftarnya.

Pakai: python3 ytdlp.py
Kebutuhan dicek otomatis, yang belum ada dipasang dulu.
"""
import importlib.util
import itertools
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

# Folder tempat file .py ini berada (cookies & log tetap di sini)
FOLDER = Path(__file__).resolve().parent
# Hasil download: YTDLP-gui/Video dan YTDLP-gui/Audio (dibuat otomatis)
DOWNLOAD = FOLDER / "YTDLP-gui"
VIDEO = DOWNLOAD / "Video"
AUDIO = DOWNLOAD / "Audio"
COOKIES = FOLDER / "cookies.txt"  # diisi otomatis lewat menu paste cookies
LOG = FOLDER / "ytdlp-setup.log"

HIJAU, MERAH, KUNING, CYAN, RESET = (
    "\033[92m", "\033[91m", "\033[93m", "\033[96m", "\033[0m")

# Pengaturan yang bisa diubah saat script jalan
STATE = {"playlist": False}

# kunci -> (nama mode internal, label, keterangan)
MODE = {
    "1": ("terbaik", "Terbaik", "kualitas asli (bisa berat, patah-patah di HP lemah)"),
    "2": ("hemat", "Efisien", "H.264 720p 30fps, lancar di banyak perangkat"),
    "3": ("mp3", "MP3", "audio saja"),
}
LABEL = {m: l for m, l, _ in MODE.values()}

# Potongan pesan error yang artinya butuh login / cookies / verifikasi robot
KUNCI_LOGIN = (
    "not a bot", "sign in", "log in", "login", "cookies", "private",
    "members-only", "members only", "confirm your age", "age-restricted",
    "age restricted", "rate-limit", "authentication", "registered users",
    "empty media response", "requiring", "checkpoint",
)


# ---------- pemeriksaan & pemasangan ----------

def jalan(cmd: str) -> bool:
    """True kalau program ada DAN bisa dijalankan (bukan cuma ada filenya)."""
    try:
        return subprocess.run(
            [cmd, "-version" if cmd == "ffmpeg" else "--version"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        ).returncode == 0
    except OSError:
        return False


def modul(nama: str) -> bool:
    return importlib.util.find_spec(nama) is not None


def periksa() -> list:
    print(f"{CYAN}Memeriksa kebutuhan...{RESET}")
    daftar = [
        ("ffmpeg", lambda: jalan("ffmpeg")),
        ("nodejs", lambda: jalan("node")),
        ("yt-dlp", lambda: modul("yt_dlp")),
        ("yt-dlp-ejs", lambda: modul("yt_dlp_ejs")),
    ]
    kurang = []
    for nama, cek in daftar:
        ada = cek()
        tanda = f"{HIJAU}[ok]" if ada else f"{MERAH}[belum]"
        print(f"  {tanda}{RESET} {nama}")
        if not ada:
            kurang.append(nama)
    return kurang


def proses(judul: str, cmd: list) -> None:
    """Jalankan perintah dengan animasi loading, output masuk ke log."""
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    with open(LOG, "a") as log:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, env=env)
        mulai = time.time()
        for s in itertools.cycle("|/-\\"):
            if p.poll() is not None:
                break
            print(f"\r  {s} {judul}... {int(time.time() - mulai)}s",
                  end="", flush=True)
            time.sleep(0.2)
    if p.returncode != 0:
        print(f"\r  {MERAH}[gagal]{RESET} {judul}\033[K\n")
        print("\n".join(LOG.read_text(errors="replace").splitlines()[-12:]))
        sys.exit(f"\nLog lengkap: {LOG}\nCek internet / jalankan "
                 "termux-change-repo, lalu coba lagi.")
    print(f"\r  {HIJAU}[ok]{RESET} {judul}\033[K")


def pasang(kurang: list) -> None:
    if not shutil.which("apt-get") or "com.termux" not in os.environ.get("PREFIX", ""):
        sys.exit("Pasang otomatis cuma untuk Termux. Pasang manual: "
                 + ", ".join(kurang))

    print(f"\n{KUNING}Pemasangan butuh internet dan bisa beberapa menit.")
    print(f"Paket Termux lain juga ikut di-upgrade biar gak bentrok.{RESET}")
    if input("Lanjut? [Y/n] ").strip().lower() not in ("", "y"):
        sys.exit("Dibatalkan.")

    LOG.write_text("")
    apt = ["apt-get", "-y", "-o", "Dpkg::Options::=--force-confdef",
           "-o", "Dpkg::Options::=--force-confold"]
    proses("Update daftar paket", ["pkg", "update", "-y"])
    proses("Upgrade paket", apt + ["upgrade"])
    proses("Pasang ffmpeg, nodejs, pip",
           apt + ["install", "ffmpeg", "nodejs", "python-pip"])
    pasang_ytdlp()


def pasang_ytdlp() -> None:
    proses("Pasang/update yt-dlp",
           ["python3", "-m", "pip", "install", "-U", "yt-dlp", "yt-dlp-ejs"])


def mulai_ulang(sudah_pasang: bool = False) -> None:
    if sudah_pasang:
        os.environ["YTDLP_SETUP"] = "1"
    os.execvp("python3", ["python3", str(Path(__file__).resolve())])


def siapkan() -> None:
    kurang = periksa()
    if not kurang:
        return
    if os.environ.get("YTDLP_SETUP"):
        sys.exit(f"Masih belum lengkap: {', '.join(kurang)}. Cek {LOG}")
    pasang(kurang)
    print(f"{HIJAU}Selesai. Membuka tool...{RESET}\n")
    mulai_ulang(sudah_pasang=True)


# ---------- cookies ----------

HEADER_COOKIES = "# Netscape HTTP Cookie File"


def _bool(v: str) -> bool:
    return v.strip().upper() == "TRUE"


def ke_netscape(teks: str) -> list:
    """Terima format Netscape (cookies.txt) atau JSON (Cookie-Editor).

    Hasilnya daftar baris Netscape yang valid, kosong kalau format tidak dikenali.
    """
    teks = teks.strip()
    hasil = []

    if teks.startswith(("[", "{")):
        try:
            data = json.loads(teks)
        except ValueError:
            return []
        if isinstance(data, dict):
            data = data.get("cookies", [])
        for c in data if isinstance(data, list) else []:
            try:
                dom = c["domain"]
                sub = "FALSE" if c.get("hostOnly") else "TRUE"
                aman = "TRUE" if c.get("secure") else "FALSE"
                exp = int(c.get("expirationDate") or 0)
                hasil.append("\t".join([
                    dom, sub, c.get("path", "/"), aman, str(exp),
                    c["name"], str(c["value"])]))
            except (KeyError, TypeError, ValueError):
                continue
        return hasil

    for baris in teks.splitlines():
        s = baris.strip()
        if not s or (s.startswith("#") and not s.startswith("#HttpOnly_")):
            continue
        # Kadang tab berubah jadi spasi waktu di-paste dari HP
        bagian = s.split("\t") if "\t" in s else s.split(None, 6)
        if (len(bagian) == 7 and bagian[1].upper() in ("TRUE", "FALSE")
                and bagian[3].upper() in ("TRUE", "FALSE")):
            hasil.append("\t".join(bagian))
    return hasil


def _kunci(baris: str):
    b = baris.split("\t")
    if len(b) != 7:
        return None
    return (b[0].removeprefix("#HttpOnly_"), b[2], b[5])


def simpan_cookies(baris: list) -> int:
    """Gabung ke cookies.txt (cookies situs lain tidak hilang). Return jumlah."""
    ada = {}
    if COOKIES.is_file():
        for b in COOKIES.read_text(errors="replace").splitlines():
            k = _kunci(b)
            if k:
                ada[k] = b
    for b in baris:
        k = _kunci(b)
        if k:
            ada[k] = b
    COOKIES.write_text(HEADER_COOKIES + "\n" + "\n".join(ada.values()) + "\n")
    try:
        os.chmod(COOKIES, 0o600)
    except OSError:
        pass
    return len(baris)


def minta_cookies() -> bool:
    """Minta user paste cookies / path file. True kalau tersimpan, False kalau skip."""
    print(f"{CYAN}Cara ambil cookies:{RESET} login di browser HP (Kiwi/Firefox),")
    print("export pakai ekstensi 'Get cookies.txt LOCALLY' atau 'Cookie-Editor'.")
    print("Buat YouTube, export dari tab Incognito biar lebih awet.")
    print(f"\n  {HIJAU}Paste{RESET} isi cookies (Netscape / JSON), lalu Enter kosong")
    print(f"  {HIJAU}atau{RESET} ketik path file cookies.txt")
    print(f"  {HIJAU}atau{RESET} Enter kosong langsung = {KUNING}skip{RESET}")
    while True:
        isi = []
        while True:
            try:
                b = input("cookies > " if not isi else "")
            except EOFError:
                break
            if not isi:
                if not b.strip():
                    return False
                p = Path(b.strip().strip("\"'")).expanduser()
                if p.is_file():
                    isi = p.read_text(errors="replace").splitlines()
                    break
            elif not b.strip():
                break
            isi.append(b)

        baris = ke_netscape("\n".join(isi))
        if baris:
            n = simpan_cookies(baris)
            print(f"{HIJAU}[ok]{RESET} {n} cookies tersimpan di {COOKIES.name}")
            print(f"{KUNING}Jangan dishare, isinya sama kayak kunci login akunmu.{RESET}")
            return True
        print(f"{MERAH}[x] Format tidak dikenali.{RESET} Coba paste ulang, "
              "atau Enter kosong buat skip.")


def butuh_login(pesan: str) -> bool:
    p = pesan.lower()
    return any(k in p for k in KUNCI_LOGIN)


# ---------- downloader ----------

def folder_hasil(mode: str) -> Path:
    """MP3 masuk ke Audio, selain itu ke Video. Dibuat kalau belum ada."""
    tujuan = AUDIO if mode == "mp3" else VIDEO
    tujuan.mkdir(parents=True, exist_ok=True)
    return tujuan


def opsi(mode: str) -> dict:
    nama = "%(title).70B [%(id)s]"
    if mode == "hemat":
        nama += " hemat"  # biar gak ketimpa/tertukar sama versi terbaik
    o = {
        "paths": {"home": str(folder_hasil(mode))},
        "outtmpl": nama + ".%(ext)s",
        "noplaylist": not STATE["playlist"],
        "retries": 10,
        "fragment_retries": 10,
        "js_runtimes": {"node": {}},  # dibutuhkan YouTube
    }
    if COOKIES.is_file():
        o["cookiefile"] = str(COOKIES)

    if mode == "mp3":
        o["format"] = "bestaudio/best"
        o["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
        return o

    o["format"] = "bv*+ba/b"
    o["merge_output_format"] = "mp4"
    if mode == "hemat":
        # H.264 didahulukan dari resolusi, maks 720p 30fps
        o["format_sort"] = ["vcodec:h264", "res:720", "fps:30", "acodec:aac"]
    return o


def hemat(file: Path) -> None:
    """Pastikan hasilnya H.264, maks 720p 30fps. Konversi kalau perlu."""
    hasil = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,width,height,avg_frame_rate", "-of", "json",
         str(file)], capture_output=True, text=True, check=True)
    streams = json.loads(hasil.stdout).get("streams")
    if not streams:
        return
    v = streams[0]
    atas, bawah = v.get("avg_frame_rate", "0/1").split("/")
    fps = int(atas) / (int(bawah) or 1)
    if (v["codec_name"] == "h264" and min(v["width"], v["height"]) <= 720
            and fps <= 31):
        return

    print(f"\n{KUNING}Mengonversi biar ringan, tunggu...{RESET}")
    filter_v = ("scale='if(gt(iw,ih),-2,trunc(min(720,iw)/2)*2)':"
                "'if(gt(iw,ih),trunc(min(720,ih)/2)*2,-2)'")
    if fps > 31:
        filter_v += ",fps=30"
    sementara = file.with_name(file.stem + ".tmp.mp4")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-stats", "-i", str(file),
             "-vf", filter_v, "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac",
             "-b:a", "128k", "-movflags", "+faststart", str(sementara)],
            check=True)
        file.unlink()
        sementara.rename(file.with_suffix(".mp4"))
    finally:
        sementara.unlink(missing_ok=True)


def unduh(url: str, mode: str) -> None:
    from yt_dlp import YoutubeDL

    with YoutubeDL(opsi(mode)) as ydl:
        info = ydl.extract_info(url)
    if mode == "hemat" and info:
        for item in info.get("entries") or [info]:
            for d in (item or {}).get("requested_downloads", []):
                hemat(Path(d["filepath"]))


def download(url: str, mode: str) -> None:
    from yt_dlp.utils import DownloadError

    pernah_minta = False
    while True:
        try:
            unduh(url, mode)
        except KeyboardInterrupt:
            print(f"\n{KUNING}Dibatalkan.{RESET}")
            return
        except subprocess.CalledProcessError:
            print(f"\n{MERAH}[x] Gagal mengonversi.{RESET} Cek error di atas.")
            return
        except DownloadError as e:
            pesan = str(e)
            if butuh_login(pesan):
                print(f"\n{KUNING}Situs ini minta login / verifikasi "
                      f"'bukan robot'.{RESET}")
                if pernah_minta:
                    print("Cookies tadi belum cukup / sudah kedaluwarsa. "
                          "Ambil yang baru.")
                if minta_cookies():
                    pernah_minta = True
                    print(f"{CYAN}Mencoba lagi...{RESET}\n")
                    continue
                print(f"\n{KUNING}Dilewati.{RESET} Ketik 'cookies' kapan saja "
                      "kalau mau paste nanti.")
                return
            if "unsupported url" in pesan.lower():
                print(f"\n{MERAH}[x] Link ini belum didukung.{RESET} Cek "
                      "linknya, atau ketik 'situs <nama>' buat cari situs "
                      "yang didukung, atau 'update'.")
            else:
                print(f"\n{MERAH}[x] Gagal.{RESET} Cek error di atas, "
                      "atau ketik 'update'.")
            return
        print(f"\n{HIJAU}[ok]{RESET} Tersimpan di: {folder_hasil(mode)}")
        return


# ---------- menu & perintah ----------

def pilih_mode(sekarang: str = "hemat") -> str:
    print(f"\n{CYAN}Pilih versi hasil download:{RESET}")
    default = "2"
    for k, (m, label, ket) in MODE.items():
        if m == sekarang:
            default = k
        print(f"  {k}) {label:<8} {ket}")
    while True:
        p = input(f"Pilih [{default}]: ").strip() or default
        if p in MODE:
            return MODE[p][0]
        print(f"{MERAH}Ketik 1, 2, atau 3.{RESET}")


def cari_situs(kata: str) -> None:
    try:
        from yt_dlp.extractor import list_extractor_classes
        semua = [ie for ie in list_extractor_classes()
                 if ie.IE_NAME != "generic" and ie.working()]
    except Exception as e:  # versi yt-dlp beda / rusak
        print(f"{MERAH}Gagal membaca daftar situs:{RESET} {e}")
        return
    nama = sorted({ie.IE_NAME.split(":")[0] for ie in semua})
    if not kata:
        print(f"{HIJAU}{len(nama)}+ situs didukung{RESET} (YouTube, Instagram, "
              "TikTok, X, Facebook, Reddit, SoundCloud, Twitch, Bilibili, dll).")
        print("Cari yang spesifik: situs <nama>   contoh: situs tiktok")
        print("Link dari situs lain juga tetap dicoba lewat extractor umum.")
        return
    cocok = [n for n in nama if kata.lower() in n.lower()]
    if not cocok:
        print(f"{KUNING}Gak ada yang cocok dengan '{kata}'.{RESET} "
              "Tetap coba paste linknya, siapa tahu jalan.")
        return
    print(f"{HIJAU}{len(cocok)} cocok:{RESET} " + ", ".join(cocok[:40])
          + (" ..." if len(cocok) > 40 else ""))


def bantuan() -> None:
    print("Paste link (boleh banyak, pisah spasi/baris) lalu Enter.")
    print(f"  {CYAN}mode{RESET}      ganti versi (terbaik / efisien / mp3)")
    print(f"  {CYAN}cookies{RESET}   paste cookies login manual")
    print(f"  {CYAN}playlist{RESET}  nyalakan/matikan download satu playlist penuh")
    print(f"  {CYAN}situs{RESET}     daftar situs didukung (situs <nama> buat cari)")
    print(f"  {CYAN}update{RESET}    update yt-dlp")
    print(f"  {CYAN}bantuan{RESET}   tampilkan menu ini")
    print("  Enter kosong = keluar, Ctrl+C = batalkan download")


def rapikan(token: str) -> str:
    """Tambah https:// kalau user paste link tanpa skema."""
    if "://" not in token and ":" not in token and "." in token:
        return "https://" + token
    return token


def main() -> None:
    siapkan()
    folder_hasil("terbaik")
    folder_hasil("mp3")
    print(f"\n{CYAN}=== Universal Downloader (yt-dlp) ==={RESET}")
    print("Mendukung YouTube, Instagram, TikTok, X, Facebook, dan semua situs "
          "yang didukung yt-dlp.")
    print(f"Folder hasil: {DOWNLOAD}  (Video/ dan Audio/)")
    mode = pilih_mode()
    print(f"\n{HIJAU}Mode: {LABEL[mode]}{RESET}")
    bantuan()

    while True:
        teks = input(f"\n[{LABEL[mode]}] Link > ").strip()
        if not teks:
            break
        cmd = teks.lower()

        if cmd == "update":
            pasang_ytdlp()
            mulai_ulang()
        elif cmd == "mode":
            mode = pilih_mode(mode)
            print(f"{HIJAU}Mode: {LABEL[mode]}{RESET}")
        elif cmd == "cookies":
            minta_cookies()
        elif cmd == "playlist":
            STATE["playlist"] = not STATE["playlist"]
            status = "AKTIF (satu playlist penuh)" if STATE["playlist"] \
                else "mati (satu video saja)"
            print(f"Download playlist: {status}")
        elif cmd.split()[0] == "situs":
            cari_situs(teks[5:].strip())
        elif cmd in ("bantuan", "help", "?"):
            bantuan()
        else:
            token = teks.split()
            # Banyak link sekaligus; kalau bukan semuanya link, anggap satu input
            # utuh (misal pencarian "ytsearch:judul lagu")
            if len(token) > 1 and all("." in t or "://" in t for t in token):
                urls = [rapikan(t) for t in token]
            else:
                urls = [rapikan(teks)]
            for i, u in enumerate(urls, 1):
                if len(urls) > 1:
                    print(f"\n{CYAN}[{i}/{len(urls)}]{RESET} {u}")
                download(u, mode)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nKeluar.")
