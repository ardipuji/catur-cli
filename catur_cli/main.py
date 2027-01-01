import random
import secrets
import sys
import threading
import time

try:
    import requests
except ImportError:
    requests = None

from .auth import pastikan_token, uid
from .config import (
    FIREBASE_URL, GAGAL_FIREBASE, VERSI, firebase_delete, firebase_get, firebase_put,
    path_konfig,
)

from .engine import reset_papan, simpan_state

from .game import mainkan

from .i18n import bahasa_aktif, tr

from .ml_cloud import (
    PATH_MODEL_CLOUD, _cetak_hasil_kalibrasi, _jalankan_train, _ringkas_sinkron_cloud,
    _teks_status_ml, ml_latih_dari_lokal, ml_sinkron_penuh,
)

from .online import ambil_room, buat_room_online, mainkan_online, masuk_room_online

from .screens import tampilkan_menu, tampilkan_splash
from .bot_ui import pilih_bot
from .coach_ui import pilih_pelatih
from .online_ui import pilih_mode_online

from .tui import aktifkan_tui, nonaktifkan_tui, pilih_warna

from .update import mulai_cek_update, mulai_ulang_aplikasi

from . import config

def _cetak_bantuan():
    if bahasa_aktif() == 'id':
        print(f"""CATUR CLI v{VERSI} — catur terminal + online 1 vs 1 (Firebase)

Pemakaian:
  catur-cli                     Jalankan aplikasi
  catur-cli --train [opsi]      Latihan bot-vs-bot otomatis (lihat --train --help)
  catur-cli --version           Tampilkan versi
  catur-cli --help              Tampilkan bantuan ini

Contoh:
  catur-cli --train 500 --level mix

Versi baru di PyPI ditawarkan lewat popup di menu utama (Update/Batal/Restart).
Setiap permainan yang selesai otomatis dicatat untuk melatih model bot.

Konfigurasi disimpan di: {path_konfig()}
Variabel lingkungan: CATUR_NAMA, CATUR_CLI_HOME, CATUR_FIREBASE_API_KEY,
                     CATUR_CLI_NO_UPDATE (isi '1' untuk mematikan cek pembaruan)

Ulasan permainan berjalan sepenuhnya dengan mesin Python bawaan.
""")
        return
    print(f"""CATUR CLI v{VERSI} — terminal chess + online 1 vs 1 (Firebase)

Usage:
  catur-cli                     Start the app
  catur-cli --train [options]   Automated bot-vs-bot training (see --train --help)
  catur-cli --version           Show the version
  catur-cli --help              Show this help

Example:
  catur-cli --train 500 --level mix

New versions on PyPI are offered in a popup on the main menu (Update/Cancel/Restart).
Every finished game is saved automatically to train the bot model.

Config is stored at: {path_konfig()}
Environment variables: CATUR_NAMA, CATUR_CLI_HOME, CATUR_FIREBASE_API_KEY,
                       CATUR_CLI_NO_UPDATE (set to '1' to disable update checks)

Game review runs entirely on the built-in Python engine.
""")

def main():
    args = sys.argv[1:]
    if args:
        if args[0] in ('--version', '-v'):
            print(f"catur-cli {VERSI}")
            return
        if args[0] in ('--help', '-h'):
            _cetak_bantuan()
            return
        if args[0] == '--ml-status':
            pastikan_token()
            if requests is not None:
                try:
                    laporan = ml_sinkron_penuh(turun=True, naik=True,
                                               kalibrasi=False, maks_unggah=0)
                except Exception as kesalahan:
                    laporan = {'ok': False,
                               'pesan': tr(f"Sync failed: {kesalahan}",
                                          f"Gagal sinkron: {kesalahan}")}
            else:
                laporan = {'ok': False,
                           'pesan': tr("The 'requests' library is not installed.",
                                       "Library 'requests' belum terpasang.")}
            print(_teks_status_ml(laporan))
            return
        if args[0] == '--latih-ml':
            pastikan_token()
            print(tr("Training the Machine Learning model from local data...",
                      "Melatih model Machine Learning dari data lokal..."))
            ha = ml_latih_dari_lokal(sinkron=False)
            print(tr(f"Done: {ha['game_baru']} games trained, "
                     f"{ha['contoh_baru']} position examples learned.",
                     f"Selesai: {ha['game_baru']} permainan dilatih, "
                     f"{ha['contoh_baru']} contoh posisi dipelajari."))
            print(tr(f"Total local games: {ha['total_game']}",
                     f"Total permainan lokal: {ha['total_game']}"))
            _cetak_hasil_kalibrasi(ha.get('kalibrasi'))
            if requests is not None:
                print(_ringkas_sinkron_cloud(ha.get('sinkron')))
            return
        if args[0] == '--sync-ml':
            pastikan_token()
            print(tr("Syncing training data + model with Firebase and training ML...",
                      "Sinkronisasi data latih + model dengan Firebase dan melatih ML..."))
            ha = ml_latih_dari_lokal(sinkron=True)
            sink = ha.get('sinkron') or {}
            print(_ringkas_sinkron_cloud(sink))
            print(tr(f"New games from cloud: {ha['game_cloud']} | "
                     f"uploaded: {sink.get('game_diunggah', 0)}",
                     f"Permainan baru dari cloud: {ha['game_cloud']} | "
                     f"diunggah: {sink.get('game_diunggah', 0)}"))
            print(tr(f"Done: {ha['game_baru']} games trained, "
                     f"{ha['contoh_baru']} position examples learned.",
                     f"Selesai: {ha['game_baru']} permainan dilatih, "
                     f"{ha['contoh_baru']} contoh posisi dipelajari."))
            print(tr(f"Total local games: {ha['total_game']}",
                     f"Total permainan lokal: {ha['total_game']}"))
            _cetak_hasil_kalibrasi(ha.get('kalibrasi'))
            return
        if args[0] == '--train':
            _jalankan_train(args[1:])
            return
        if args[0] == '--check-firebase':
            if not pastikan_token():
                print(tr("Firebase authentication failed. Check your internet connection.",
                        "Autentikasi Firebase gagal. Periksa koneksi internet."))
                return
            print(f"UID          : {uid()}")
            print(f"Database     : {FIREBASE_URL}")
            kode_uji = f"9{secrets.randbelow(100000):05d}"
            reset_papan()
            now = time.time()
            uji = {
                'kode': kode_uji, 'dibuat': now, 'status': 'menunggu',
                'pemain': {'putih': {'id': uid(), 'nama': tr('Test', 'Tes'),
                                     'bergabung': now}},
                'giliran': 'putih', 'revisi': 0, 'state': simpan_state(),
                'riwayat': [], 'tangkap_putih': [], 'tangkap_hitam': [],
                'selesai': False, 'pesan': tr('test', 'tes'), 'pesan_tipe': 'info',
                'terakhir': {},
                'waktu': {'menit': 3, 'sisa': {'putih': 180.0, 'hitam': 180.0}},
            }
            if not firebase_put(f"rooms/{kode_uji}", uji):
                print(tr(f"Write test   : FAILED — {config.PESAN_GALAT_FIREBASE}",
                        f"Uji tulis    : GAGAL — {config.PESAN_GALAT_FIREBASE}"))
                print(tr("Open Firebase Console -> Realtime Database -> Rules,",
                         "Buka Firebase Console -> Realtime Database -> Rules,"))
                print(tr("paste database.rules.json, then click Publish.",
                         "tempel isi file database.rules.json, lalu klik Publish."))
                return
            data, galat = ambil_room(kode_uji)
            firebase_delete(f"rooms/{kode_uji}")
            if data is None:
                print(tr(f"Read test    : FAILED — {galat or 'test data could not be read'}",
                        f"Uji baca     : GAGAL — {galat or 'data uji tidak terbaca'}"))
                print(tr("Make sure the Rules allow .read on rooms/$kode.",
                         "Pastikan Rules mengizinkan .read pada rooms/$kode."))
            else:
                print(tr("Write test   : OK", "Uji tulis    : OK"))
                print(tr("Read test    : OK", "Uji baca     : OK"))
                uji_model = firebase_get(PATH_MODEL_CLOUD)
                if uji_model is GAGAL_FIREBASE:
                    print(tr("Sync test    : FAILED — Rules do not recognize "
                             "training/model yet.",
                             "Uji sinkron  : GAGAL — Rules belum mengenal "
                             "training/model."))
                    print(tr("Paste database.rules.json again, then Publish.",
                             "Tempel ulang isi database.rules.json lalu Publish."))
                else:
                    print(tr("Sync test    : OK (ML model ready to sync across devices)",
                            "Uji sinkron  : OK (model ML siap sinkron antar perangkat)"))
                print(tr("Conclusion   : Database and Rules are ready for online play.",
                              "Kesimpulan   : Database dan Rules siap untuk bermain online."))
            return
        if args:
            print(tr(f"Unknown argument: {' '.join(args)}",
                              f"Argumen tidak dikenal: {' '.join(args)}"))
            _cetak_bantuan()
            return

    if not (sys.stdout.isatty() and sys.stdin.isatty()):
        print(tr("Catur TUI must be run in an interactive terminal.",
                    "Catur TUI harus dijalankan di terminal interaktif."))
        return
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass

    if requests is not None:
        def _sinkron_awal():
            try:
                pastikan_token()
                ml_sinkron_penuh(turun=True, naik=True, kalibrasi=False)
            except Exception:
                pass
        threading.Thread(target=_sinkron_awal, daemon=True).start()

    aktifkan_tui()
    try:
        cek_update = mulai_cek_update()
        if not tampilkan_splash():
            return
        while True:
            pilihan = tampilkan_menu(cek_update)
            if pilihan == 'restart':
                if mulai_ulang_aplikasi():
                    break
                continue
            if pilihan is None:
                break

            def pilih_warna_final():
                warna = pilih_warna()
                if warna is None:
                    return None
                if warna == 'acak':
                    warna = random.choice(('putih', 'hitam'))
                return warna

            if pilihan == 'main_bot':
                bot = pilih_bot()
                if bot is None:
                    continue
                warna = pilih_warna_final()
                if warna is None:
                    continue
                hasil = mainkan(0, warna_kamu=warna, bot=bot)
            elif pilihan == 'coach':
                pelatih = pilih_pelatih()
                if pelatih is None:
                    continue
                warna = pilih_warna_final()
                if warna is None:
                    continue
                hasil = mainkan(0, warna_kamu=warna, coach=pelatih)
            elif pilihan == 'online':
                mode_online = pilih_mode_online()
                if mode_online is None:
                    continue
                if mode_online == 'buat_room':
                    sesi = buat_room_online()
                else:
                    sesi = masuk_room_online()
                hasil = mainkan_online(sesi) if sesi is not None else 'menu'
            elif pilihan in (1, 2, 3):
                warna = pilih_warna_final()
                if warna is None:
                    continue
                hasil = mainkan(pilihan, warna_kamu=warna)
            elif pilihan == 'buat_room':
                sesi = buat_room_online()
                hasil = mainkan_online(sesi) if sesi is not None else 'menu'
            elif pilihan == 'masuk_room':
                sesi = masuk_room_online()
                hasil = mainkan_online(sesi) if sesi is not None else 'menu'
            else:
                hasil = 'menu'

            if hasil == 'keluar':
                break
    except KeyboardInterrupt:
        pass
    finally:
        nonaktifkan_tui()
