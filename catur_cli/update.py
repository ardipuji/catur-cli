import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

import requests

from .config import URL_INFO_UPDATE, VERSI
from .i18n import tr

from .tui import (
    AKSEN, AKSEN_TERANG, BOLD, EMAS, HIJAU, NOBOLD, PANEL_BG2, RESET, TEKS, TEKS_REDUP,
    _bar_progres, _baris_tombol, _set_progres, aktifkan_tui, baca_input_event,
    bangun_header_dasar, bungkus_teks, cek_tombol, fg, isi_panel, lebar_kartu,
    nonaktifkan_tui, potong, tulis_frame,
)

from . import tui

def _versi_angka(v):
    cocok = re.match(r"^\s*v?(\d+(?:\.\d+)*)", str(v or ""))
    if not cocok:
        return ()
    return tuple(int(x) for x in cocok.group(1).split("."))

def _versi_lebih_baru(baru, kini):
    a, b = _versi_angka(baru), _versi_angka(kini)
    if not a or not b:
        return False
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))

def _ambil_info_update():
    uji = os.environ.get("CATUR_CLI_UJI_UPDATE", "").strip()
    if uji:
        return {"versi": "9.9.9" if uji == "1" else uji, "berkas": None, "uji": True}
    data = None
    try:
        if requests is not None:
            r = requests.get(URL_INFO_UPDATE, timeout=(3, 4),
                             headers={"User-Agent": f"catur-cli/{VERSI}"})
            r.raise_for_status()
            data = r.json()
        else:
            req = urllib.request.Request(
                URL_INFO_UPDATE, headers={"User-Agent": f"catur-cli/{VERSI}"})
            with urllib.request.urlopen(req, timeout=4) as r:
                data = json.loads(r.read().decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    info = data.get("info") or {}
    versi = str(info.get("version") or "").strip()
    if not versi or not _versi_lebih_baru(versi, VERSI):
        return None
    berkas = None
    for f in data.get("urls") or []:
        if not isinstance(f, dict):
            continue
        nama = str(f.get("filename") or "")
        if f.get("packagetype") == "bdist_wheel" or nama.endswith(".whl"):
            berkas = {
                "nama": nama,
                "url": f.get("url"),
                "size": int(f.get("size") or 0),
                "sha256": str((f.get("digests") or {}).get("sha256") or ""),
            }
            break
    return {"versi": versi, "berkas": berkas}

def mulai_cek_update():
    if os.environ.get("CATUR_CLI_NO_UPDATE", "").strip().lower() in (
            "1", "true", "ya", "on"):
        return None
    hasil = {}
    def kerja():
        try:
            hasil["info"] = _ambil_info_update()
        except Exception:
            hasil["info"] = None
    t = threading.Thread(target=kerja, daemon=True)
    t.start()
    return t, hasil

def _baris_popup(teks, dalam, warna=TEKS_REDUP, indent="  "):
    lebar = max(8, dalam - len(indent) - 2)
    return [f"{indent}{fg(warna)}{b}{RESET}" for b in bungkus_teks(teks, lebar)]

def _tampil_popup_update(isi, tombol, hint, judul=None):
    judul = judul or tr("Update", "Pembaruan")
    tui.TOMBOL_LAYAR = []
    kol, baris = shutil.get_terminal_size((100, 35))
    W, x0 = lebar_kartu(60)
    dalam = max(10, W - 2)
    pad = " " * (x0 - 1)
    biru = fg(AKSEN)
    label = f" {judul} "
    sisa = max(0, dalam - len(label))
    kiri = sisa // 2
    box = [f"{biru}╭{'─' * kiri}{BOLD}{fg(AKSEN_TERANG)}{label}"
           f"{NOBOLD}{biru}{'─' * (sisa - kiri)}╮{RESET}"]
    for s in isi:
        box.append(f"{biru}│{RESET}{isi_panel(s, dalam)}{biru}│{RESET}")
    box.append(f"{biru}╰{'─' * dalam}╯{RESET}")
    lines = [bangun_header_dasar(kol, tr("Update", "Pembaruan")), ""]
    lines += [pad + b for b in box]
    lines.append("")
    if tombol:
        y = len(lines) + 1
        lines.append(pad + _baris_tombol(tombol, x0, y))
    else:
        lines.append("")
    if hint and len(lines) < baris:
        lines.append(pad + f"{fg(TEKS_REDUP)}{potong(hint, W)}{RESET}")
    tulis_frame(lines)

def _popup_tanya_update(info):
    versi = info.get("versi", "")
    while True:
        W, _ = lebar_kartu(60)
        dalam = W - 2
        isi = [
            "",
            f"  {BOLD}{fg(AKSEN_TERANG)}{tr('A new version is available!', 'Versi baru tersedia!')}{NOBOLD}{RESET}",
            "",
            f"  {fg(TEKS)}catur-cli {BOLD}{VERSI} → {fg(HIJAU)}{versi}{NOBOLD}{RESET}",
        ]
        isi += _baris_popup(tr("Update now? Your local data stays safe.",
                              "Perbarui sekarang? Data lokalmu tetap aman."), dalam)
        isi.append("")
        _tampil_popup_update(
            isi,
            [(tr("Update", "Perbarui"), 'update', AKSEN),
             (tr("Cancel", "Batal"), 'batal', PANEL_BG2)],
            tr("Enter = Update · Esc = Cancel", "Enter = Perbarui · Esc = Batal"),
            tr("Update", "Pembaruan"))
        tipe, nilai = baca_input_event()
        if tipe == 'RESIZE':
            continue
        if tipe == 'KEY':
            if nilai == 'QUIT':
                raise KeyboardInterrupt
            if nilai in ('ESC', 'b', 'n', 'q'):
                return 'batal'
            if nilai in ('ENTER', 'u', 'y', ' '):
                return 'update'
        elif tipe == 'MOUSE':
            aksi = cek_tombol(*nilai)
            if aksi == 'update':
                return 'update'
            if aksi == 'batal':
                return 'batal'

def _unduh_paket(berkas, tujuan, progres):
    url = str(berkas.get('url') or '')
    total = int(berkas.get('size') or 0)
    harap_sha = str(berkas.get('sha256') or '').lower()
    digest = hashlib.sha256()
    diterima = 0
    with open(tujuan, 'wb') as f:
        def catat(blok):
            nonlocal diterima
            f.write(blok)
            digest.update(blok)
            diterima += len(blok)
            if total > 0:
                persen = 2 + min(83, int(diterima * 83 / total))
            else:
                persen = min(83, 2 + diterima // 65536)
            progres['persen'] = max(2, min(85, persen))
        if requests is not None:
            with requests.get(url, stream=True, timeout=(5, 30),
                              headers={"User-Agent": f"catur-cli/{VERSI}"}) as r:
                r.raise_for_status()
                if total <= 0:
                    total = int(r.headers.get('Content-Length') or 0)
                for blok in r.iter_content(64 * 1024):
                    if blok:
                        catat(blok)
        else:
            req = urllib.request.Request(
                url, headers={"User-Agent": f"catur-cli/{VERSI}"})
            with urllib.request.urlopen(req, timeout=20) as r:
                if total <= 0:
                    total = int(r.headers.get('Content-Length') or 0)
                while True:
                    blok = r.read(64 * 1024)
                    if not blok:
                        break
                    catat(blok)
    if total > 0 and diterima != total:
        raise RuntimeError(tr("Download is incomplete.", "Unduhan tidak lengkap."))
    if harap_sha and digest.hexdigest().lower() != harap_sha:
        raise RuntimeError(tr("Package checksum does not match.", "Checksum paket tidak cocok."))

def _ringkas_galat_update(salah):
    if requests is not None and isinstance(
            salah, requests.exceptions.RequestException):
        return tr("Download failed. Check your internet connection.",
                  "Gagal mengunduh. Periksa koneksi internet.")
    if isinstance(salah, urllib.error.URLError):
        return tr("Download failed. Check your internet connection.",
                  "Gagal mengunduh. Periksa koneksi internet.")
    teks = str(salah).strip() or salah.__class__.__name__
    return potong(teks, 160)

def _baris_galat_pip(keluaran, kode):
    baris = [b.strip() for b in (keluaran or '').splitlines() if b.strip()]
    for b in reversed(baris):
        if b.lower().startswith('error:'):
            return potong(b, 160)
    if baris:
        return potong(baris[-1], 160)
    return tr(f"pip exited with code {kode}.", f"pip selesai dengan kode {kode}.")

def _versi_terpasang(dasar):
    cmd = list(dasar) + ['show', 'catur-cli']
    opsi = {}
    if os.name == 'nt':
        opsi['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True,
                           encoding='utf-8', errors='replace',
                           timeout=30, **opsi)
    except Exception:
        return ''
    if r.returncode != 0:
        return ''
    for baris in (r.stdout or '').splitlines():
        if baris.lower().startswith('version:'):
            return baris.split(':', 1)[1].strip()
    return ''

def _pasang_update(paket, info):
    target = str(paket) if paket else f"catur-cli=={info.get('versi')}"
    calon = [[sys.executable, '-m', 'pip']]
    for nama in ('pip', 'pip3'):
        jalur = shutil.which(nama)
        if jalur:
            calon.append([jalur])
    pesan = tr(
        "pip was not found. Run: python -m pip install --upgrade --no-cache-dir catur-cli",
        "pip tidak ditemukan. Jalankan: python -m pip install --upgrade --no-cache-dir catur-cli")
    for dasar in calon:
        cmd = dasar + ['install', '--upgrade', '--no-cache-dir', '--no-input',
                       '--disable-pip-version-check', target]
        opsi = {}
        if os.name == 'nt':
            opsi['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        try:
            r = subprocess.run(cmd, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True,
                               encoding='utf-8', errors='replace',
                               timeout=300, **opsi)
        except Exception as salah:
            pesan = _ringkas_galat_update(salah)
            continue
        keluaran = r.stdout or ''
        if r.returncode == 0:
            terpasang = _versi_terpasang(dasar)
            harap = str(info.get('versi') or '')
            if terpasang and harap and _versi_lebih_baru(harap, terpasang):
                return False, tr(
                    f"pip finished, but catur-cli {terpasang} is still installed. "
                    "Another Python installation may be active. Run: "
                    "python -m pip install --upgrade --no-cache-dir catur-cli",
                    f"pip selesai, tetapi catur-cli {terpasang} masih terpasang. "
                    "Mungkin ada instalasi Python lain yang aktif. Jalankan: "
                    "python -m pip install --upgrade --no-cache-dir catur-cli")
            return True, ''
        pesan = _baris_galat_pip(keluaran, r.returncode)
        if 'no module named pip' in keluaran.lower():
            continue
        if 'access is denied' in keluaran.lower() or 'permission denied' in keluaran.lower():
            pesan = tr(
                "Permission denied while installing. Run: pip install --upgrade --no-cache-dir catur-cli",
                "Akses ditolak saat memasang. Jalankan: pip install --upgrade --no-cache-dir catur-cli")
        break
    return False, pesan

def _kerja_update(info, progres):
    if info.get('uji'):
        for persen, status in ((20, tr("Downloading package (test)...", "Mengunduh paket (uji)...")),
                               (55, tr("Downloading package (test)...", "Mengunduh paket (uji)...")),
                               (90, tr("Installing package (test)...", "Memasang paket (uji)...")),
                               (100, tr("Done", "Selesai"))):
            _set_progres(progres, persen, status)
            time.sleep(1)
        progres['ok'] = True
        progres['selesai'] = True
        return
    folder = None
    try:
        berkas = info.get('berkas') or {}
        paket = None
        if berkas.get('url'):
            _set_progres(progres, 2, tr("Downloading package...", "Mengunduh paket..."))
            folder = tempfile.mkdtemp(prefix='catur-update-')
            nama = os.path.basename(str(berkas.get('nama') or 'update.whl'))
            paket = os.path.join(folder, nama or 'update.whl')
            _unduh_paket(berkas, paket, progres)
        else:
            _set_progres(progres, 20, tr("Preparing update...", "Menyiapkan pembaruan..."))
        _set_progres(progres, 90, tr("Installing package...", "Memasang paket..."))
        ok, pesan = _pasang_update(paket, info)
        if ok:
            _set_progres(progres, 100, tr("Done", "Selesai"))
            progres['ok'] = True
        else:
            progres['ok'] = False
            progres['pesan'] = pesan
    except Exception as salah:
        progres['ok'] = False
        progres['pesan'] = _ringkas_galat_update(salah)
    finally:
        progres['selesai'] = True
        if folder:
            shutil.rmtree(folder, ignore_errors=True)

def _popup_progres_update(info, progres):
    tampil = None
    tayang = 0.0
    while True:
        selesai = bool(progres.get('selesai'))
        target = int(progres.get('persen') or 0)
        if tayang < target:
            tayang = min(target, tayang + 4)
        elif not selesai and target >= 90:
            tayang = min(99.0, tayang + 0.08)
        persen = int(tayang)
        status = str(progres.get('status') or tr('Preparing...', 'Menyiapkan...'))
        kunci = (persen, status)
        if kunci != tampil:
            W, _ = lebar_kartu(60)
            dalam = W - 2
            lebar_bar = max(6, dalam - 8)
            baris_bar = (f"  {_bar_progres(persen, lebar_bar)} "
                         f"{BOLD}{fg(TEKS)}{persen:>3}%{NOBOLD}{RESET}")
            judul_update = potong(
                tr(f"Updating to v{info.get('versi', '')}",
                   f"Memperbarui ke v{info.get('versi', '')}"), max(8, dalam - 4))
            isi = [
                "",
                f"  {BOLD}{fg(AKSEN_TERANG)}{judul_update}{NOBOLD}{RESET}",
                "",
                f"  {fg(TEKS)}{potong(status, max(8, dalam - 4))}{RESET}",
                "",
                baris_bar,
                "",
            ]
            _tampil_popup_update(isi, [],
                                 tr("Please wait, do not close this window.",
                                    "Mohon tunggu, jangan ditutup."),
                                 tr("Update", "Pembaruan"))
            tampil = kunci
        if selesai and (not progres.get('ok') or persen >= 100):
            if progres.get('ok'):
                time.sleep(0.4)
            return
        baca_input_event(timeout=0.08)

def _popup_sukses_update(info):
    versi = info.get('versi', '')
    while True:
        W, _ = lebar_kartu(60)
        dalam = W - 2
        isi = [
            "",
            f"  {BOLD}{fg(HIJAU)}{tr('Update complete', 'Pembaruan selesai')}{NOBOLD}{RESET}",
            "",
            f"  {fg(TEKS)}catur-cli {BOLD}{versi}{NOBOLD} {tr('is ready to use.', 'siap dipakai.')}{RESET}",
        ]
        isi += _baris_popup(tr("Restart the app to use the new version.",
                              "Mulai ulang aplikasi untuk memakai versi baru."), dalam)
        if info.get('uji'):
            isi += _baris_popup(tr("Test mode: nothing was installed.",
                                  "Mode uji: tidak ada yang dipasang."), dalam, EMAS)
        isi.append("")
        _tampil_popup_update(
            isi,
            [("Restart", 'restart', HIJAU),
             (tr("Close", "Tutup"), 'tutup', PANEL_BG2)],
            tr("Enter = Restart · Esc = later", "Enter = Restart · Esc = nanti"),
            tr("Update", "Pembaruan"))
        tipe, nilai = baca_input_event()
        if tipe == 'RESIZE':
            continue
        if tipe == 'KEY':
            if nilai == 'QUIT':
                raise KeyboardInterrupt
            if nilai in ('ENTER', 'r', ' '):
                return 'restart'
            if nilai in ('ESC', 't', 'q'):
                return None
        elif tipe == 'MOUSE':
            aksi = cek_tombol(*nilai)
            if aksi == 'restart':
                return 'restart'
            if aksi == 'tutup':
                return None

def _popup_gagal_update(info, pesan):
    while True:
        W, _ = lebar_kartu(60)
        dalam = W - 2
        isi = [
            "",
            f"  {BOLD}{fg((255, 120, 120))}{tr('Update failed', 'Pembaruan gagal')}{NOBOLD}{RESET}",
            "",
        ]
        isi += _baris_popup(pesan, dalam, TEKS)[:2]
        isi += _baris_popup(
            tr("Try again or run: python -m pip install --upgrade --no-cache-dir catur-cli",
               "Coba lagi atau jalankan: python -m pip install --upgrade --no-cache-dir catur-cli"),
            dalam, TEKS_REDUP)[:2]
        isi.append("")
        _tampil_popup_update(
            isi,
            [(tr("Try Again", "Coba Lagi"), 'coba', AKSEN),
             (tr("Close", "Tutup"), 'tutup', PANEL_BG2)],
            tr("Enter = try again · Esc = close", "Enter = coba lagi · Esc = tutup"),
            tr("Update", "Pembaruan"))
        tipe, nilai = baca_input_event()
        if tipe == 'RESIZE':
            continue
        if tipe == 'KEY':
            if nilai == 'QUIT':
                raise KeyboardInterrupt
            if nilai in ('ENTER', 'c', 'r', ' '):
                return 'coba'
            if nilai in ('ESC', 't', 'q'):
                return None
        elif tipe == 'MOUSE':
            aksi = cek_tombol(*nilai)
            if aksi == 'coba':
                return 'coba'
            if aksi == 'tutup':
                return None

def tampilkan_popup_update(info):
    if _popup_tanya_update(info) != 'update':
        return None
    while True:
        progres = {'persen': 0, 'status': tr('Preparing...', 'Menyiapkan...'),
                   'selesai': False, 'ok': False, 'pesan': ''}
        t = threading.Thread(target=_kerja_update, args=(info, progres), daemon=True)
        t.start()
        _popup_progres_update(info, progres)
        if progres.get('ok'):
            return 'restart' if _popup_sukses_update(info) == 'restart' else None
        pesan = progres.get('pesan') or tr("The update could not be installed.", "Pembaruan tidak dapat dipasang.")
        if _popup_gagal_update(info, pesan) != 'coba':
            return None

def _perintah_ulang(uji=False):
    args = list(sys.argv[1:])
    if getattr(sys, 'frozen', False):
        return [sys.executable] + args
    if uji and not __package__:
        return [sys.executable, sys.argv[0]] + args
    return [sys.executable, '-m', 'catur_cli'] + args

def mulai_ulang_aplikasi():
    nonaktifkan_tui()

    uji = os.environ.pop("CATUR_CLI_UJI_UPDATE", None) is not None
    perintah = _perintah_ulang(uji)
    try:
        sys.stdout.flush()
        if os.name == 'nt':
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            sys.exit(subprocess.call(perintah))
        os.execv(perintah[0], perintah)
    except OSError:
        aktifkan_tui()
        return False
