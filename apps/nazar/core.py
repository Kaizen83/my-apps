import secrets
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
import socket

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "nazar"
KEYS = ('ratings',)


def initial():
    return {"app": APP, "ratings": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def rating(score, who="", comment=""):
    if not 1 <= score <= 5:
        raise ValueError("امتیاز ۱ تا ۵")
    return {"id": new_id(), "score": score, "who": who.strip()[:80], "comment": comment.strip()[:500],
            "time": datetime.now().isoformat(timespec="seconds")}


def average(rows):
    return sum(r["score"] for r in rows) / len(rows) if rows else 0.0


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


PAGE = """<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<body style="font-family:Tahoma;max-width:420px;margin:auto;padding:20px;text-align:center">__BODY__</body></html>"""
FORM = """<h2>از رسیدگی راضی بودید؟</h2><form method="post">
<p>""" + "".join(f'<label style="font-size:22px;margin:6px"><input type="radio" name="score" value="{i}" required>{i}★</label>' for i in range(1, 6)) + """</p>
<p><input name="who" placeholder="نام (اختیاری)" maxlength="80" style="width:100%;padding:8px"></p>
<p><textarea name="comment" placeholder="نظر شما" maxlength="500" style="width:100%;padding:8px"></textarea></p>
<button style="padding:10px 30px">ثبت</button></form>"""


class Server:
    """Survey form on the local network. New answers wait in .inbox until the app collects them."""

    def __init__(self, port=0):
        self.inbox = []
        self.token = secrets.token_urlsafe(6)
        base, inbox = "/" + self.token, self.inbox

        class Handler(BaseHTTPRequestHandler):
            timeout = 30

            def log_message(self, *args):
                pass

            def reply(self, code, body):
                raw = PAGE.replace("__BODY__", body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                self.reply(200, FORM) if self.path == base else self.reply(404, "")

            def do_POST(self):
                try:
                    size = int(self.headers.get("Content-Length") or 0)
                    if self.path != base or not 0 < size <= 20000 or len(inbox) >= 1000:
                        raise ValueError
                    values = parse_qs(self.rfile.read(size).decode())
                    first = lambda k: values.get(k, [""])[0]
                    inbox.append(rating(int(first("score")), first("who"), first("comment")))
                except ValueError:
                    return self.reply(400, "ثبت نشد")
                self.reply(200, "<h2>سپاس از نظر شما</h2>")

        self.httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://{local_ip()}:{self.httpd.server_address[1]}{base}"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
