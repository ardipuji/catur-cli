import json
import os
from importlib import import_module
from pathlib import Path
from typing import Any
from urllib.parse import quote

try:
    requests: Any = import_module("requests")
except ImportError:
    requests = None

from . import __version__ as VERSI
from ._firebase_key import ambil_kunci_firebase
from .i18n import atur_bahasa, bahasa_aktif, tr

BATAS_WAKTU_FIREBASE = 15
BATAS_WAKTU_BACA = 5
FIREBASE_URL = "https://catur-cli-default-rtdb.asia-southeast1.firebasedatabase.app"
NAMA_PEMAIN = os.environ.get("CATUR_NAMA", "").strip()
FIREBASE_API_KEY_DEFAULT = ambil_kunci_firebase()
URL_INFO_UPDATE = "https://pypi.org/pypi/catur-cli/json"
GAGAL_FIREBASE = object()
PESAN_GALAT_FIREBASE = ""

_ID_TOKEN_PENGGUNA = None
_UID_PENGGUNA = None


def folder_konfig():
    dasar = os.environ.get("CATUR_CLI_HOME", "").strip()
    if dasar:
        return Path(dasar)
    return Path.home() / ".catur-cli"

def path_konfig():
    return folder_konfig() / "config.json"

def muat_konfig():
    global NAMA_PEMAIN
    try:
        with open(path_konfig(), "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            if not NAMA_PEMAIN and isinstance(data.get("nama"), str):
                NAMA_PEMAIN = data["nama"].strip()
            if isinstance(data.get("bahasa"), str):
                atur_bahasa(data["bahasa"])
    except (OSError, ValueError, TypeError):
        pass
    if not NAMA_PEMAIN:
        NAMA_PEMAIN = (os.environ.get("USERNAME") or os.environ.get("USER")
                       or tr("Player", "Pemain"))

def simpan_konfig(nama=None, bahasa=None):
    global NAMA_PEMAIN
    if nama is not None:
        NAMA_PEMAIN = str(nama).strip()
    if bahasa is not None:
        atur_bahasa(bahasa)
    data = {}
    try:
        with open(path_konfig(), "r", encoding="utf-8") as f:
            lama = json.load(f)
        if isinstance(lama, dict):
            data.update(lama)
    except (OSError, ValueError, TypeError):
        pass
    data["nama"] = NAMA_PEMAIN
    data["bahasa"] = bahasa_aktif()
    try:
        folder_konfig().mkdir(parents=True, exist_ok=True)
        with open(path_konfig(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False

def firebase_ditolak(pesan=None):
    teks = PESAN_GALAT_FIREBASE if pesan is None else str(pesan)
    return any(k in teks for k in ('Akses ditolak', 'menolak', 'access denied', 'rejected'))

def muat_api_key_firebase():
    return os.environ.get("CATUR_FIREBASE_API_KEY", "").strip() or FIREBASE_API_KEY_DEFAULT

def set_auth_token(token, uid):
    global _ID_TOKEN_PENGGUNA, _UID_PENGGUNA
    _ID_TOKEN_PENGGUNA = token
    _UID_PENGGUNA = uid

def get_auth_token():
    return _ID_TOKEN_PENGGUNA

def get_uid_pengguna():
    return _UID_PENGGUNA

def url_firebase(path):
    dasar = FIREBASE_URL.rstrip("/")
    path = str(path).strip("/")
    if path == "":
        return dasar + "/.json"
    bagian = "/".join(quote(bagian, safe="") for bagian in path.split("/"))
    return f"{dasar}/{bagian}.json"

def kirim_permintaan_firebase(metode, path, data=None):
    global PESAN_GALAT_FIREBASE
    PESAN_GALAT_FIREBASE = ""
    if requests is None:
        PESAN_GALAT_FIREBASE = tr(
            "The 'requests' library is not installed. Run: pip install requests",
            "Library 'requests' belum terpasang. Jalankan: pip install requests")
        return GAGAL_FIREBASE if metode == "GET" else False

    alamat = url_firebase(path)
    timeout = BATAS_WAKTU_BACA if metode == "GET" else BATAS_WAKTU_FIREBASE

    token = get_auth_token()
    try:
        from . import auth as _auth_mod
        if token is None and muat_api_key_firebase():
            token = _auth_mod.pastikan_token()
    except Exception:
        pass

    for _percobaan in range(2):
        params = {"auth": token} if token else None
        try:
            if metode == "GET":
                respons = requests.get(alamat, params=params, timeout=timeout)
            elif metode == "POST":
                respons = requests.post(alamat, json=data, params=params, timeout=timeout)
            elif metode == "PUT":
                respons = requests.put(alamat, json=data, params=params, timeout=timeout)
            elif metode == "DELETE":
                respons = requests.delete(alamat, params=params, timeout=timeout)
            else:
                respons = requests.patch(alamat, json=data, params=params, timeout=timeout)

            respons.raise_for_status()
            if metode == "GET":
                try:
                    return respons.json()
                except ValueError:
                    return GAGAL_FIREBASE
            return True
        except requests.exceptions.HTTPError as kesalahan:
            kode = kesalahan.response.status_code if kesalahan.response is not None else None
            detail = ""
            if kesalahan.response is not None:
                try:
                    isi = kesalahan.response.json()
                    if isinstance(isi, dict) and isi.get("error"):
                        detail = f" — {isi['error']}"
                except ValueError:
                    teks = (kesalahan.response.text or "").strip()
                    if teks:
                        detail = f" — {teks[:120]}"
            if (_percobaan == 0 and kode in (401, 403) and token):
                try:
                    from . import auth as _auth_mod
                    _auth_mod.paksa_refresh()
                    token = get_auth_token()
                    continue
                except Exception:
                    pass
            if kode in (401, 403):
                PESAN_GALAT_FIREBASE = tr(
                    "Firebase access denied (403)" + detail + ". Check the database Rules "
                    "and make sure Realtime Database has been created. "
                    "Paste the latest Rules again, then Publish.",
                    "Akses ditolak Firebase (403)" + detail + ". Periksa Rules "
                    "database dan pastikan Realtime Database sudah dibuat. "
                    "Tempel ulang Rules terbaru lalu Publish.")
            elif kode == 404:
                PESAN_GALAT_FIREBASE = tr(
                    "Firebase database not found (404). "
                    "Make sure the project's Realtime Database has been created.",
                    "Database Firebase tidak ditemukan (404). "
                    "Pastikan Realtime Database proyek sudah dibuat.")
            else:
                PESAN_GALAT_FIREBASE = tr(
                    f"Firebase rejected the request (HTTP {kode}){detail}.",
                    f"Firebase menolak permintaan (HTTP {kode}){detail}.")
            return GAGAL_FIREBASE if metode == "GET" else False
        except requests.exceptions.Timeout:
            PESAN_GALAT_FIREBASE = tr(
                "Firebase connection timed out. Check your internet/server.",
                "Koneksi ke Firebase timeout. Periksa internet/server.")
            return GAGAL_FIREBASE if metode == "GET" else False
        except (requests.exceptions.RequestException, ValueError):
            PESAN_GALAT_FIREBASE = tr(
                "Could not connect to Firebase. Check your internet connection.",
                "Gagal terhubung ke Firebase. Periksa koneksi internet.")
            return GAGAL_FIREBASE if metode == "GET" else False
        except Exception as kesalahan:
            PESAN_GALAT_FIREBASE = tr(
                f"Firebase error: {kesalahan}", f"Gagal Firebase: {kesalahan}")
            return GAGAL_FIREBASE if metode == "GET" else False

    return GAGAL_FIREBASE if metode == "GET" else False

def firebase_get(path):
    return kirim_permintaan_firebase("GET", path)

def firebase_post(path, data):
    return kirim_permintaan_firebase("POST", path, data) is True

def firebase_put(path, data):
    return kirim_permintaan_firebase("PUT", path, data) is True

def firebase_patch(path, data):
    return kirim_permintaan_firebase("PATCH", path, data) is True

def firebase_delete(path):
    return kirim_permintaan_firebase("DELETE", path) is True

muat_konfig()
