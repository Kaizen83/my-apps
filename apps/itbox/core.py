"""Windows health report, speed log, safe bulk rename/sort with undo, and IT calculators."""
import ctypes
import os
import platform
import shutil
import socket
import string
import sys
import time
from datetime import datetime
from pathlib import Path

import records
from records import DIGITS, new_id

APP = "itbox"
KEYS = ("speeds", "history")
SYNC = False


def initial():
    return {"app": APP, "speeds": [], "history": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def decimal(text):
    try:
        value = float(str(text).translate(DIGITS).replace("٫", ".").strip())
    except ValueError:
        raise ValueError("عدد وارد کنید")
    if value <= 0 or value > 1e9:
        raise ValueError("عدد باید مثبت باشد")
    return value


# ---------- health ----------
def drives():
    if sys.platform == "win32":
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        return [f"{c}:\\" for i, c in enumerate(string.ascii_uppercase) if mask >> i & 1]
    return ["/"]


def memory():
    """(total, free) bytes, or None."""
    if sys.platform == "win32":
        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), *[(n, ctypes.c_ulonglong) for n in
                        ("total", "free", "tpage", "fpage", "tvirtual", "fvirtual", "extended")]]

        status = Status()
        status.length = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.total, status.free
        return None
    try:
        info = dict(line.split(":") for line in Path("/proc/meminfo").read_text().splitlines())
        return int(info["MemTotal"].split()[0]) * 1024, int(info["MemAvailable"].split()[0]) * 1024
    except (OSError, KeyError, ValueError):
        return None


def uptime():
    if sys.platform == "win32":
        function = ctypes.windll.kernel32.GetTickCount64
        function.restype = ctypes.c_ulonglong
        return function() / 1000
    try:
        return float(Path("/proc/uptime").read_text().split()[0])
    except (OSError, ValueError):
        return None


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "-"
    finally:
        s.close()


def health():
    gb = 1024 ** 3
    lines = [f"Time: {datetime.now():%Y-%m-%d %H:%M}", f"Computer: {platform.node()}",
             f"User: {os.getenv('USERNAME') or os.getenv('USER') or '-'}",
             f"OS: {platform.system()} {platform.release()} ({platform.version()})",
             f"CPU: {platform.processor() or platform.machine()} x{os.cpu_count()}", f"IP: {local_ip()}"]
    warnings = []
    ram = memory()
    if ram:
        lines.append(f"RAM: {ram[0] / gb:.1f} GB, free {ram[1] / gb:.1f} GB")
        if ram[1] / ram[0] < 0.1:
            warnings.append("حافظه‌ی آزاد کمتر از ۱۰٪ است")
    for drive in drives():
        try:
            use = shutil.disk_usage(drive)
        except OSError:
            continue
        if not use.total:
            continue
        lines.append(f"Disk {drive}: {use.total / gb:.0f} GB, free {use.free / gb:.1f} GB ({use.free / use.total:.0%})")
        if use.free / use.total < 0.1:
            warnings.append(f"فضای {drive} رو به اتمام است")
    up = uptime()
    if up:
        lines.append(f"Uptime: {int(up // 86400)} days {int(up % 86400 // 3600)} h")
        if up > 7 * 86400:
            warnings.append("بیش از یک هفته ری‌استارت نشده")
    return "\n".join(lines), warnings


# ---------- internet speed ----------
def speed_test():
    """Download/upload through Cloudflare's speed test addresses. Failure is recorded as offline."""
    import httpx
    record = {"id": new_id(), "time": datetime.now().isoformat(timespec="seconds"), "down": 0, "up": 0, "ping": 0, "ok": False}
    try:
        with httpx.Client(base_url="https://speed.cloudflare.com", timeout=30) as client:
            client.get("/__down?bytes=0").raise_for_status()
            began = time.perf_counter()
            client.get("/__down?bytes=0").raise_for_status()
            record["ping"] = round((time.perf_counter() - began) * 1000)
            began = time.perf_counter()
            size = len(client.get("/__down?bytes=5000000").raise_for_status().content)
            record["down"] = round(size * 8 / 1e6 / (time.perf_counter() - began), 1)
            began = time.perf_counter()
            client.post("/__up", content=bytes(1_000_000)).raise_for_status()
            record["up"] = round(8 / (time.perf_counter() - began), 1)
            record["ok"] = True
    except httpx.HTTPStatusError as e:
        raise ValueError(f"سرور تست پاسخ نداد ({e.response.status_code})")
    except httpx.HTTPError:
        pass
    return record


# ---------- rename and sort ----------
CATEGORIES = {"Images": "jpg jpeg png gif webp bmp heic svg", "Documents": "pdf doc docx txt rtf odt md",
              "Spreadsheets": "xls xlsx csv", "Presentations": "ppt pptx", "Archives": "zip rar 7z tar gz",
              "Installers": "exe msi apk msix", "Audio": "mp3 wav m4a flac ogg", "Video": "mp4 mkv avi mov webm"}
PARTIAL = {".crdownload", ".part", ".tmp", ".download", ".partial"}
HIDDEN = 0x2 | 0x4


def folder_files(folder):
    folder = Path(folder)
    if not str(folder).strip() or not folder.is_dir():
        raise ValueError("پوشه پیدا نشد")
    resolved = folder.resolve()
    blocked = {"windows", "program files", "program files (x86)", "programdata", "appdata"}
    if resolved == Path(resolved.anchor) or blocked & {p.lower() for p in resolved.parts}:
        raise ValueError("ریشه‌ی درایو و پوشه‌های سیستمی مجاز نیستند")
    found = []
    for path in sorted(resolved.iterdir()):
        if path.is_symlink() or not path.is_file() or path.name.startswith("."):
            continue
        if getattr(path.stat(), "st_file_attributes", 0) & HIDDEN or path.name.lower() == "desktop.ini":
            continue
        found.append(path)
    return found


def rename_plan(folder, find="", replace="", prefix="", number=False):
    if any(c in replace + prefix for c in '<>:"/\\|?*'):
        raise ValueError('این نویسه‌ها در نام فایل مجاز نیستند: < > : " / \\ | ? *')
    plan = []
    files = folder_files(folder)
    for i, path in enumerate(files, 1):
        stem = path.stem.replace(find, replace) if find else path.stem
        count = f"{i:0{len(str(len(files)))}d}_" if number else ""
        name = (prefix + count + stem).strip(" .") + path.suffix
        if name != path.name:
            plan.append((path, path.with_name(name)))
    check(plan)
    return plan


def sort_plan(folder, now=None):
    now = now or time.time()
    kinds = {ext: name for name, text in CATEGORIES.items() for ext in text.split()}
    plan, taken = [], set()
    for path in folder_files(folder):
        category = kinds.get(path.suffix.lower().lstrip("."))
        # skip downloads that may still be running
        if not category or path.suffix.lower() in PARTIAL or now - path.stat().st_mtime < 120:
            continue
        target = path.parent / category / path.name
        i = 1
        while target.exists() or str(target).lower() in taken:
            i += 1
            target = path.parent / category / f"{path.stem} ({i}){path.suffix}"
        taken.add(str(target).lower())
        plan.append((path, target))
    return plan


def check(plan):
    """No two files may get the same name and no existing file may be overwritten."""
    sources = {str(a).lower() for a, _ in plan}
    targets = set()
    for source, target in plan:
        key = str(target).lower()
        if key in targets or (target.exists() and key not in sources):
            raise ValueError(f"نام تکراری می‌شود: {target.name}")
        targets.add(key)


def move(plan):
    """Move in two steps (so names can be swapped). Returns the pairs that were really moved."""
    check(plan)
    staged, done = [], []
    for i, (source, target) in enumerate(plan):
        temporary = source.with_name(f".moving-{new_id()}-{i}")
        try:
            os.rename(source, temporary)
            staged.append((source, temporary, target))
        except OSError:
            continue
    for source, temporary, target in staged:
        try:
            target.parent.mkdir(exist_ok=True)
            if target.exists():
                raise OSError("exists")
            os.rename(temporary, target)
            done.append((str(source), str(target)))
        except OSError:
            if not source.exists():
                os.rename(temporary, source)
    return done


def undo(done):
    return move([(Path(b), Path(a)) for a, b in done if Path(b).exists()])


# ---------- calculators ----------
def ups_minutes(volts, amp_hours, batteries, load_watts):
    """Rough estimate: 80% usable battery and 85% inverter efficiency."""
    return volts * amp_hours * batteries * 0.8 * 0.85 / load_watts * 60


def raid(level, disks, size):
    rules = {"0": (2, disks), "1": (2, 1), "5": (3, disks - 1), "6": (4, disks - 2), "10": (4, disks / 2)}
    minimum, useful = rules[level]
    if disks < minimum or (level == "10" and disks % 2):
        raise ValueError(f"RAID {level} حداقل {minimum} دیسک لازم دارد" + (" (زوج)" if level == "10" else ""))
    return useful * size


def transfer_seconds(gigabytes, megabits, efficiency=0.9):
    return gigabytes * 8000 / (megabits * efficiency)
