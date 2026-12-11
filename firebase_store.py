"""Central Firebase Realtime Database storage for REXXGLORY.

Server-side access uses Firebase Admin SDK. The web firebaseConfig is public
project metadata; privileged access requires a service-account credential.
"""
from __future__ import annotations

import json
import os
import threading
from typing import Any

FIREBASE_CONFIG = {
    "apiKey": "AIzaSyARlTeIEmbs_s0kd6ptHQIFM6PJNrroKfA",
    "authDomain": "tempmail-57378.firebaseapp.com",
    "databaseURL": "https://tempmail-57378-default-rtdb.firebaseio.com",
    "projectId": "tempmail-57378",
    "storageBucket": "tempmail-57378.firebasestorage.app",
    "messagingSenderId": "1088233077799",
    "appId": "1:1088233077799:web:3bc0be02fd495567c96202",
}

_lock = threading.RLock()
_app = None
_db = None


def _initialize():
    global _app, _db
    with _lock:
        if _db is not None:
            return _db
        try:
            import firebase_admin
            from firebase_admin import credentials, db
        except ImportError as exc:
            raise RuntimeError("Firebase SDK is missing. Add firebase-admin to requirements.txt and redeploy.") from exc

        raw = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
        credential_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
        try:
            if raw:
                info = json.loads(raw)
                cred = credentials.Certificate(info)
            elif credential_path:
                cred = credentials.Certificate(credential_path)
            else:
                raise RuntimeError(
                    "Firebase server credentials are required. In Railway, set "
                    "FIREBASE_SERVICE_ACCOUNT_JSON to the complete Firebase service-account JSON."
                )
            if not firebase_admin._apps:
                _app = firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_CONFIG["databaseURL"]})
            else:
                _app = firebase_admin.get_app()
            _db = db
            return _db
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError(f"Firebase initialization failed: {exc}") from exc


def _ref(path: str):
    db = _initialize()
    normalized = "/".join(part for part in str(path).strip("/").split("/") if part)
    return db.reference(normalized or "/", app=_app)


def get(path: str, default: Any = None) -> Any:
    value = _ref(path).get()
    return default if value is None else value


def _firebase_safe(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray)):
        return {"__bytes_hex__": bytes(value).hex()}
    if isinstance(value, dict):
        return {str(k): _firebase_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_firebase_safe(v) for v in value]
    return value


def set(path: str, value: Any) -> None:
    _ref(path).set(_firebase_safe(value))


def update(path: str, values: dict) -> None:
    _ref(path).update(_firebase_safe(values))


def delete(path: str) -> None:
    _ref(path).delete()


def transaction(path: str, updater):
    return _ref(path).transaction(updater)
