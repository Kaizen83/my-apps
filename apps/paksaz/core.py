"""Find large and duplicate files; delete only to the Recycle Bin."""
import csv
import hashlib
import io
import os
import stat

from send2trash import send2trash

SKIP_DIRS = {"windows", "program files", "program files (x86)", "programdata", "appdata",
             "$recycle.bin", "system volume information", ".git", "node_modules"}
# OneDrive "online only" files: reading them would download them
CLOUD_ONLY = 0x00001000 | 0x00040000 | 0x00400000


def check_root(root):
    root = os.path.abspath(root)
    if root.startswith("\\\\"):
        raise ValueError("پوشه‌ی شبکه Recycle Bin ندارد و اسکن نمی‌شود")
    if any(part.lower() in SKIP_DIRS for part in root.replace("\\", "/").split("/")):
        raise ValueError("پوشه‌های سیستمی اسکن نمی‌شوند")
    return root


def scan(root):
    """Return [(path, size)] of ordinary local files, largest first."""
    files, seen = [], set()
    for folder, dirs, names in os.walk(check_root(root)):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS
                   and not os.path.islink(os.path.join(folder, d))
                   and not getattr(os.path, "isjunction", lambda p: False)(os.path.join(folder, d))]
        for name in names:
            path = os.path.join(folder, name)
            try:
                info = os.stat(path, follow_symlinks=False)
            except OSError:
                continue
            if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & CLOUD_ONLY:
                continue
            if info.st_ino:  # count hard links once
                if (info.st_dev, info.st_ino) in seen:
                    continue
                seen.add((info.st_dev, info.st_ino))
            files.append((path, info.st_size))
    files.sort(key=lambda f: -f[1])
    return files


def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def duplicates(files):
    """Groups of identical files (same SHA-256), biggest waste first."""
    by_size = {}
    for path, size in files:
        if size:
            by_size.setdefault(size, []).append(path)
    groups = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash = {}
        for path in paths:
            try:
                by_hash.setdefault(file_hash(path), []).append(path)
            except OSError:
                continue
        groups += [(size, sorted(g, key=lambda p: (len(p), p))) for g in by_hash.values() if len(g) > 1]
    groups.sort(key=lambda g: -g[0] * (len(g[1]) - 1))
    return groups


def trash(selected, groups):
    """Move selected files to the Recycle Bin. A duplicate group always keeps one copy.
    Returns (deleted paths, skipped paths)."""
    selected = set(selected)
    deleted, skipped = [], []
    handled = set()
    for _, paths in groups:
        chosen = [p for p in paths if p in selected]
        if not chosen:
            continue
        handled.update(chosen)
        keepers = [p for p in paths if p not in selected]
        try:
            # re-check: the kept copy must still exist and be identical
            good = {file_hash(keepers[0])} if keepers else set()
        except OSError:
            good = set()
        for path in chosen:
            try:
                if file_hash(path) not in good:
                    raise OSError("changed")
                send2trash(path)
                deleted.append(path)
            except OSError:
                skipped.append(path)
    for path in selected - handled:
        try:
            send2trash(path)
            deleted.append(path)
        except OSError:
            skipped.append(path)
    return deleted, skipped


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def report(files, groups):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["type", "group", "size_bytes", "path"])
    safe = lambda p: "'" + p if p.startswith(("=", "+", "-", "@")) else p
    for i, (size, paths) in enumerate(groups, 1):
        writer.writerows(["duplicate", i, size, safe(p)] for p in paths)
    writer.writerows(["large", "", size, safe(p)] for p, size in files[:100])
    return out.getvalue().encode("utf-8-sig")
