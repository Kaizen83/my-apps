"""Small file server for the local network, protected by a random secret in the address."""
import os
import re
import secrets
import socket
import threading
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

MAX = 4 * 1024 ** 3

PAGE = """<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>انتقال فایل</title><body style="font-family:Tahoma;background:#0f141c;color:#e8edf5;max-width:600px;margin:auto;padding:16px">
<h2>ارسال فایل</h2><input type="file" id="f" multiple> <p id="s"></p><h2>دریافت فایل</h2><ul>__LIST__</ul>
<script>
document.getElementById('f').onchange=async e=>{const s=document.getElementById('s');
for(const f of e.target.files){s.textContent='در حال ارسال '+f.name+' …';
const r=await fetch('__BASE__/up?name='+encodeURIComponent(f.name),{method:'PUT',body:f});
if(!r.ok){s.textContent='ارسال نشد: '+f.name;return}}
location.reload()}
</script></body></html>"""


def safe_name(name):
    name = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", name).strip(" .")[-150:]
    if not name or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name):
        name = "file_" + name
    return name


def free_path(folder, name):
    path = folder / name
    stem, suffix, i = path.stem, path.suffix, 1
    while path.exists():
        i += 1
        path = folder / f"{stem} ({i}){suffix}"
    return path


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def listing(folder):
    return sorted((p for p in Path(folder).iterdir() if p.is_file() and not p.name.endswith(".part")),
                  key=lambda p: p.stat().st_mtime, reverse=True)


class Server:
    def __init__(self, folder, port=0):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.token = secrets.token_urlsafe(8)
        base, root = "/" + self.token, self.folder

        class Handler(BaseHTTPRequestHandler):
            timeout = 60

            def log_message(self, *args):
                pass

            def reply(self, code, body=b"", kind="text/plain; charset=utf-8"):
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path = urlsplit(self.path).path
                if path.rstrip("/") == base:
                    items = "".join(f'<li><a style="color:#4f8cff" href="{base}/get/{quote(p.name)}">{escape(p.name)}</a></li>'
                                    for p in listing(root))
                    page = PAGE.replace("__BASE__", base).replace("__LIST__", items or "<li>فایلی نیست</li>")
                    return self.reply(200, page.encode(), "text/html; charset=utf-8")
                if path.startswith(base + "/get/"):
                    name = unquote(path[len(base) + 5:])
                    target = next((p for p in listing(root) if p.name == name), None)
                    if target:
                        self.send_response(200)
                        self.send_header("Content-Type", "application/octet-stream")
                        self.send_header("Content-Length", str(target.stat().st_size))
                        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(name)}")
                        self.end_headers()
                        with target.open("rb") as f:
                            while chunk := f.read(1 << 20):
                                self.wfile.write(chunk)
                        return
                self.reply(404)

            def do_PUT(self):
                url = urlsplit(self.path)
                size = int(self.headers.get("Content-Length") or -1)
                if url.path != base + "/up" or not 0 <= size <= MAX:
                    return self.reply(404)
                target = free_path(root, safe_name(parse_qs(url.query).get("name", ["file"])[0]))
                part = target.with_name(target.name + ".part")
                try:
                    with part.open("wb") as f:
                        left = size
                        while left:
                            chunk = self.rfile.read(min(left, 1 << 20))
                            if not chunk:
                                raise OSError("interrupted")
                            f.write(chunk)
                            left -= len(chunk)
                    os.replace(part, target)
                except OSError:
                    part.unlink(missing_ok=True)
                    return
                self.reply(200)

        self.httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://{local_ip()}:{self.httpd.server_address[1]}{base}"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
