import json
import os
import threading
import time
from importlib import import_module
from pathlib import Path
from typing import Any

try:
    requests: Any = import_module("requests")
except ImportError:
    requests = None

try:
    keyring: Any = import_module("keyring")
except Exception:
    keyring = None

from . import config
from .i18n import tr

_LOCK = threading.Lock()
_REFRESH_TOKEN = None
_UID = None
_ID_TOKEN = None
_EXPIRES_AT = 0.0
_DIMUAT = False


def _path_auth():
    return config.folder_konfig() / "auth.json"


def _muat_kredensial():
    global _REFRESH_TOKEN, _UID, _DIMUAT
    if _DIMUAT:
        return
    _DIMUAT = True
    if keyring is not None:
        try:
            rt = keyring.get_password("catur-cli", "firebase-refresh")
            uid = keyring.get_password("catur-cli", "firebase-uid")
            if rt:
                _REFRESH_TOKEN = rt
                _UID = uid
                return
        except Exception:
            pass
    try:
        data = json.loads(_path_auth().read_text(encoding="utf-8"))
        if isinstance(data, dict):
            if isinstance(data.get("refresh_token"), str):
                _REFRESH_TOKEN = data["refresh_token"]
            if isinstance(data.get("uid"), str):
                _UID = data["uid"]
    except (OSError, ValueError, TypeError):
        pass


def _simpan_kredensial(refresh_token, uid):
    global _REFRESH_TOKEN, _UID
    _REFRESH_TOKEN = refresh_token
    _UID = uid
    if keyring is not None:
        try:
            keyring.set_password("catur-cli", "firebase-refresh", refresh_token)
            keyring.set_password("catur-cli", "firebase-uid", uid or "")
            return
        except Exception:
            pass
    try:
        lokasi = _path_auth()
        lokasi.parent.mkdir(parents=True, exist_ok=True)
        sementara = Path(str(lokasi) + ".tmp")
        sementara.write_text(
            json.dumps({"refresh_token": refresh_token, "uid": uid},
                       separators=(",", ":")),
            encoding="utf-8",
        )
        if os.name != "nt":
            try:
                os.chmod(sementara, 0o600)
            except OSError:
                pass
        os.replace(sementara, lokasi)
        if os.name != "nt":
            try:
                os.chmod(lokasi, 0o600)
            except OSError:
                pass
    except OSError:
        pass


def api_key_tersedia():
    return bool(config.muat_api_key_firebase())


def _signup_anonim():
    key = config.muat_api_key_firebase()
    if not key or requests is None:
        raise RuntimeError(tr("Firebase API key is not configured.",
                              "API key Firebase belum diatur."))
    url = "https://identitytoolkit.googleapis.com/v1/accounts:signUp"
    respons = requests.post(url, params={"key": key},
                            json={"returnSecureToken": True}, timeout=15)
    respons.raise_for_status()
    data = respons.json()
    return (str(data.get("idToken") or ""),
            str(data.get("refreshToken") or ""),
            int(data.get("expiresIn") or 3600),
            str(data.get("localId") or ""))


def _refresh_id_token(refresh_token):
    key = config.muat_api_key_firebase()
    if not key or requests is None:
        raise RuntimeError(tr("Firebase API key is not configured.",
                              "API key Firebase belum diatur."))
    url = "https://securetoken.googleapis.com/v1/token"
    respons = requests.post(url, params={"key": key},
                            data={"grant_type": "refresh_token",
                                  "refresh_token": refresh_token},
                            timeout=15)
    respons.raise_for_status()
    data = respons.json()
    return (str(data.get("id_token") or ""),
            str(data.get("refresh_token") or refresh_token),
            int(data.get("expires_in") or 3600),
            str(data.get("user_id") or ""))


def pastikan_token():
    global _ID_TOKEN, _EXPIRES_AT, _UID, _REFRESH_TOKEN
    if not api_key_tersedia():
        config.set_auth_token(None, None)
        return None
    with _LOCK:
        now = time.time()
        if _ID_TOKEN and now < _EXPIRES_AT - 60:
            config.set_auth_token(_ID_TOKEN, _UID)
            return _ID_TOKEN

        if not _DIMUAT:
            _muat_kredensial()

        if _REFRESH_TOKEN:
            try:
                idt, rt, exp, uid = _refresh_id_token(_REFRESH_TOKEN)
                _ID_TOKEN = idt
                _EXPIRES_AT = time.time() + exp
                if uid:
                    _UID = uid
                _simpan_kredensial(rt, _UID or uid)
                config.set_auth_token(_ID_TOKEN, _UID)
                return _ID_TOKEN
            except Exception:
                pass

        try:
            idt, rt, exp, uid = _signup_anonim()
            _ID_TOKEN = idt
            _EXPIRES_AT = time.time() + exp
            _UID = uid
            _simpan_kredensial(rt, uid)
            config.set_auth_token(_ID_TOKEN, _UID)
            return _ID_TOKEN
        except Exception:
            _ID_TOKEN = None
            config.set_auth_token(None, None)
            return None


def paksa_refresh():
    global _ID_TOKEN, _EXPIRES_AT
    _ID_TOKEN = None
    _EXPIRES_AT = 0.0
    return pastikan_token()


def uid():
    if _UID is None:
        pastikan_token()
    return _UID


def token():
    if _ID_TOKEN is None:
        pastikan_token()
    return _ID_TOKEN


def hapus_kredensial():
    global _REFRESH_TOKEN, _UID, _ID_TOKEN, _EXPIRES_AT, _DIMUAT
    _REFRESH_TOKEN = None
    _UID = None
    _ID_TOKEN = None
    _EXPIRES_AT = 0.0
    _DIMUAT = False
    if keyring is not None:
        try:
            keyring.delete_password("catur-cli", "firebase-refresh")
        except Exception:
            pass
        try:
            keyring.delete_password("catur-cli", "firebase-uid")
        except Exception:
            pass
    try:
        _path_auth().unlink()
    except OSError:
        pass
    config.set_auth_token(None, None)