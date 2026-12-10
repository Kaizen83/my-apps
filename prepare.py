"""Assemble one buildable project: python prepare.py <app>  ->  out/<app>/"""
import shutil
import sys
from pathlib import Path

APPS = {"pasokhyar": ("Pasokhyar", ["httpx"]), "nameyar": ("Nameyar", ["httpx"]),
        "khaneyar": ("Khaneyar", ["httpx", "jdatetime==6.1.1"]), "paksaz": ("Paksaz", ["send2trash"]),
        "ideh": ("Ideh", ["httpx"]), "hesab": ("Hesab", ["httpx", "jdatetime==6.1.1"]),
        "tamarkoz": ("Tamarkoz", ["httpx"]), "abzar": ("Abzar", ["httpx", "dnspython"]),
        "personel": ("Personel", ["httpx", "jdatetime==6.1.1"]),
        "rahkar": ("Rahkar", ["httpx", "jdatetime==6.1.1"]),
        "emza": ("Emza", ["httpx", "jdatetime==6.1.1"]),
        "safar": ("Safar", ["httpx", "jdatetime==6.1.1"]),
        "madarek": ("Madarek", ["httpx", "jdatetime==6.1.1"]),
        "monasebat": ("Monasebat", ["httpx", "jdatetime==6.1.1"]),
        "enteghal": ("Enteghal", ["segno"]),
        "qrsaz": ("Qrsaz", ["httpx", "segno", "jdatetime==6.1.1"]),
        "pdfkar": ("Pdfkar", ["pypdf", "pillow"]),
        "clipyar": ("Clipyar", ["httpx", "jdatetime==6.1.1"]),
        "rahnama": ("Rahnama", ["httpx", "pillow", "jdatetime==6.1.1"]),
        "sorat": ("Sorat", ["httpx", "flet-geolocator==1.1.4", "jdatetime==6.1.1"]),
        "prompter": ("Prompter", ["httpx", "jdatetime==6.1.1"]),
        "bazi": ("Bazi", ["httpx", "jdatetime==6.1.1"])}
APPS.update({
        "jalase": ("Jalase", ["httpx", "jdatetime==6.1.1"]),
        "nazar": ("Nazar", ["httpx", "jdatetime==6.1.1", "segno"]),
        "amoozesh": ("Amoozesh", ["httpx", "jdatetime==6.1.1"]),
        "khaterat": ("Khaterat", ["httpx", "jdatetime==6.1.1", "cryptography"]),
        "varzesh": ("Varzesh", ["httpx", "jdatetime==6.1.1"]),
        "ghaza": ("Ghaza", ["httpx", "jdatetime==6.1.1"]),
        "ketabkhane": ("Ketabkhane", ["httpx", "jdatetime==6.1.1"]),
        "kart": ("Kart", ["httpx", "jdatetime==6.1.1"]),
        "dong": ("Dong", ["httpx", "jdatetime==6.1.1"])})
APPS.update({name: (name.title(), ["httpx", "jdatetime==6.1.1"]) for name in ("itbox", "tayp", "roydad", "taraz")})
root = Path(__file__).parent
app = sys.argv[1]
product, extra = APPS[app]
out = root / "out" / app
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(root / "common", out / "src", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copytree(root / "apps" / app, out / "src", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
deps = ", ".join(f'"{d}"' for d in ["flet==1.1.4", *extra])
(out / "pyproject.toml").write_text(
    f'[project]\nname = "{app}"\nversion = "1.0.0"\nrequires-python = ">=3.11"\ndependencies = [{deps}]\n\n'
    f'[tool.flet]\norg = "ir.askari"\nproduct = "{product}"\n\n[tool.flet.app]\npath = "src"\n'
    + ('\n[tool.flet.android.permission]\n"android.permission.ACCESS_FINE_LOCATION" = true\n"android.permission.ACCESS_COARSE_LOCATION" = true\n' if app == "sorat" else ""), encoding="utf-8")
