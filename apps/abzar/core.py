import ipaddress
import json
import re
import socket
import subprocess
import sys
import time
import uuid

KEYS = ('hosts',)
APP = "abzar"


def new_id():
    return uuid.uuid4().hex[:10]


def initial():
    return {"app": APP, **{k: [] for k in KEYS}}


def parse_backup(text):
    data = json.loads(text)
    if not (isinstance(data, dict) and data.get("app") == APP
            and all(isinstance(data.get(k), list) and all(isinstance(x, dict) for x in data[k]) for k in KEYS)):
        raise ValueError("invalid backup")
    return data

HOST = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,252}")


def clean_host(host):
    host = host.strip()
    if not HOST.fullmatch(host):  # also blocks command options such as "-f"
        raise ValueError("نام یا IP درست نیست")
    return host


def ping(host, count=4):
    host = clean_host(host)
    windows = sys.platform == "win32"
    command = ["ping", "-n" if windows else "-c", str(count), host]
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if windows else {}
    try:
        result = subprocess.run(command, capture_output=True, timeout=30, **flags)
    except FileNotFoundError:
        raise ValueError("دستور ping در این دستگاه نیست؛ از تست پورت استفاده کنید")
    except subprocess.TimeoutExpired:
        raise ValueError("پاسخی نرسید")
    encoding = "oem" if windows else "utf-8"
    return (result.stdout + result.stderr).decode(encoding, errors="replace").strip()


def check_ports(host, text, timeout=1.5):
    host = clean_host(host)
    try:
        ports = [int(p) for p in text.replace("،", ",").split(",") if p.strip()]
    except ValueError:
        raise ValueError("پورت‌ها را با ویرگول جدا کنید")
    if not ports or len(ports) > 50 or not all(0 < p < 65536 for p in ports):
        raise ValueError("بین 1 تا 50 پورت معتبر بنویسید")
    lines = []
    for port in ports:
        began = time.perf_counter()
        try:
            with socket.create_connection((host, port), timeout):
                lines.append(f"{port}: باز ({(time.perf_counter() - began) * 1000:.0f} ms)")
        except socket.gaierror:
            raise ValueError("نام میزبان پیدا نشد")
        except OSError:
            lines.append(f"{port}: بسته یا بدون پاسخ")
    return "\n".join(lines)


def subnet(text):
    try:
        net = ipaddress.ip_network(text.strip().replace(" ", "/"), strict=False)
    except ValueError:
        raise ValueError("مثال: 192.168.1.10/24")
    if net.version != 4:
        raise ValueError("فقط IPv4")
    if net.prefixlen >= 31:
        first, last, usable = net[0], net[-1], net.num_addresses
    else:
        first, last, usable = net[1], net[-2], net.num_addresses - 2
    return "\n".join([f"Network: {net.network_address}/{net.prefixlen}", f"Mask: {net.netmask}",
                      f"Wildcard: {net.hostmask}", f"Broadcast: {net.broadcast_address}",
                      f"Hosts: {first} - {last}", f"Usable: {usable:,}"])


def dns(name, server=""):
    name = clean_host(name)
    began = time.perf_counter()
    try:
        if server.strip():
            import dns.resolver
            resolver = dns.resolver.Resolver(configure=False)
            resolver.nameservers = [str(ipaddress.ip_address(server.strip()))]
            resolver.lifetime = 5
            found = [r.to_text() for r in resolver.resolve(name, "A")]
        else:
            found = sorted({a[4][0] for a in socket.getaddrinfo(name, None)})
    except Exception as e:
        raise ValueError(f"پاسخی نگرفت: {e}")
    return "\n".join(found) + f"\n({(time.perf_counter() - began) * 1000:.0f} ms)"
