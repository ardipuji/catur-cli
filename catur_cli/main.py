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

from .ml_cloud import (
    PATH_MODEL_CLOUD, _cetak_hasil_kalibrasi, _jalankan_train, _ringkas_sinkron_cloud,
    _teks_status_ml, ml_latih_dari_lokal, ml_sinkron_penuh,
)

from .online import ambil_room, buat_room_online, mainkan_online, masuk_room_online

from .screens import tampilkan_menu, tampilkan_splash

from .tui import aktifkan_tui, nonaktifkan_tui, pilih_warna

from .update import mulai_cek_update, mulai_ulang_aplikasi

from . import config

def _cetak_bantuan():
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
                               'pesan': f"Gagal sinkron: {kesalahan}"}
            else:
                laporan = {'ok': False, 'pesan': "Library 'requests' belum terpasang."}
            print(_teks_status_ml(laporan))
            return
        if args[0] == '--latih-ml':
            pastikan_token()
            print("Melatih model Machine Learning dari data lokal...")
            ha = ml_latih_dari_lokal(sinkron=False)
            print(f"Selesai: {ha['game_baru']} permainan dilatih, "
                  f"{ha['contoh_baru']} contoh posisi dipelajari.")
            print(f"Total permainan lokal: {ha['total_game']}")
            _cetak_hasil_kalibrasi(ha.get('kalibrasi'))
            if requests is not None:
                print(_ringkas_sinkron_cloud(ha.get('sinkron')))
            return
        if args[0] == '--sync-ml':
            pastikan_token()
            print("Sinkronisasi data latih + model dengan Firebase dan melatih ML...")
            ha = ml_latih_dari_lokal(sinkron=True)
            sink = ha.get('sinkron') or {}
            print(_ringkas_sinkron_cloud(sink))
            print(f"Permainan baru dari cloud: {ha['game_cloud']} | "
                  f"diunggah: {sink.get('game_diunggah', 0)}")
            print(f"Selesai: {ha['game_baru']} permainan dilatih, "
                  f"{ha['contoh_baru']} contoh posisi dipelajari.")
            print(f"Total permainan lokal: {ha['total_game']}")
            _cetak_hasil_kalibrasi(ha.get('kalibrasi'))
            return
        if args[0] == '--train':
            _jalankan_train(args[1:])
            return
        if args[0] == '--check-firebase':
            if not pastikan_token():
                print("Autentikasi Firebase gagal. Periksa koneksi internet.")
                return
            print(f"UID          : {uid()}")
            print(f"Database     : {FIREBASE_URL}")
            kode_uji = f"9{secrets.randbelow(100000):05d}"
            reset_papan()
            now = time.time()
            uji = {
                'kode': kode_uji, 'dibuat': now, 'status': 'menunggu',
                'pemain': {'putih': {'id': uid(), 'nama': 'Tes',
                                     'bergabung': now}},
                'giliran': 'putih', 'revisi': 0, 'state': simpan_state(),
                'riwayat': [], 'tangkap_putih': [], 'tangkap_hitam': [],
                'selesai': False, 'pesan': 'tes', 'pesan_tipe': 'info',
                'terakhir': {},
                'waktu': {'menit': 3, 'sisa': {'putih': 180.0, 'hitam': 180.0}},
            }
            if not firebase_put(f"rooms/{kode_uji}", uji):
                print(f"Uji tulis    : GAGAL — {config.PESAN_GALAT_FIREBASE}")
                print("Buka Firebase Console -> Realtime Database -> Rules,")
                print("tempel isi file database.rules.json, lalu klik Publish.")
                return
            data, galat = ambil_room(kode_uji)
            firebase_delete(f"rooms/{kode_uji}")
            if data is None:
                print(f"Uji baca     : GAGAL — {galat or 'data uji tidak terbaca'}")
                print("Pastikan Rules mengizinkan .read pada rooms/$kode.")
            else:
                print("Uji tulis    : OK")
                print("Uji baca     : OK")
                uji_model = firebase_get(PATH_MODEL_CLOUD)
                if uji_model is GAGAL_FIREBASE:
                    print("Uji sinkron  : GAGAL — Rules belum mengenal "
                          "training/model.")
                    print("Tempel ulang isi database.rules.json lalu Publish.")
                else:
                    print("Uji sinkron  : OK (model ML siap sinkron antar perangkat)")
                print("Kesimpulan   : Database dan Rules siap untuk bermain online.")
            return
        if args:
            print(f"Argumen tidak dikenal: {' '.join(args)}")
            _cetak_bantuan()
            return

    if not (sys.stdout.isatty() and sys.stdin.isatty()):
        print("Catur TUI harus dijalankan di terminal interaktif.")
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

            if pilihan in (1, 2, 3):
                warna = pilih_warna()
                if warna is None:
                    continue
                if warna == 'acak':
                    warna = random.choice(('putih', 'hitam'))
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
