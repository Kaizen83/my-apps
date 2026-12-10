"""Encrypted diary: entries and attachments are unreadable without the password."""
import base64
import json
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

import records
from records import new_id, shamsi

APP = "khaterat"
KEYS = ("entries",)
FILES = True
ITERATIONS = 600_000


def initial():
    return {"app": APP, "salt": "", "check": "", "entries": []}


def parse_backup(text):
    data = records.check(text, APP, KEYS)
    if not all(isinstance(data.get(k), str) for k in ("salt", "check")):
        raise ValueError("invalid backup")
    return data


def _cipher(password, salt):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITERATIONS)
    return Fernet(base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8"))))


def create(data, password):
    if len(password) < 6:
        raise ValueError("رمز حداقل ۶ کاراکتر باشد")
    salt = os.urandom(16)
    cipher = _cipher(password, salt)
    data["salt"] = base64.b64encode(salt).decode()
    data["check"] = cipher.encrypt(b"khaterat").decode()
    return cipher


def unlock(data, password):
    cipher = _cipher(password, base64.b64decode(data["salt"]))
    if not valid(data, cipher):
        raise ValueError("رمز درست نیست")
    return cipher


def valid(data, cipher):
    try:
        return cipher.decrypt(data["check"].encode()) == b"khaterat"
    except InvalidToken:
        return False


def seal(cipher, value):
    return cipher.encrypt(json.dumps(value, ensure_ascii=False).encode()).decode()


def open_entry(cipher, entry):
    try:
        return json.loads(cipher.decrypt(entry["blob"].encode()))
    except (InvalidToken, KeyError, ValueError):
        return {"title": "خوانده نشد", "text": "", "kinds": {}}
