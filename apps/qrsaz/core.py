import io

import segno

import records
from records import new_id

APP = "qrsaz"
KEYS = ('codes',)


def initial():
    return {"app": APP, "codes": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def esc(text):
    for ch in (chr(92), ";", ",", ":", '"'):
        text = text.replace(ch, chr(92) + ch)
    return text


def wifi(ssid, password):
    kind = "WPA" if password else "nopass"
    return f"WIFI:T:{kind};S:{esc(ssid)};P:{esc(password)};;"


def vcard(name, phone, email, company):
    clean = lambda s: " ".join(s.split()).replace(";", chr(92) + ";")
    return chr(10).join(["BEGIN:VCARD", "VERSION:3.0", f"N:{clean(name)}", f"FN:{clean(name)}", f"ORG:{clean(company)}",
                         f"TEL:{clean(phone)}", f"EMAIL:{clean(email)}", "END:VCARD"])


def png(text, scale=8):
    try:
        qr = segno.make_qr(text, encoding="utf-8", eci=False)
    except segno.DataOverflowError:
        raise ValueError("متن برای QR خیلی بلند است")
    out = io.BytesIO()
    qr.save(out, kind="png", scale=scale, border=4)
    return out.getvalue()
