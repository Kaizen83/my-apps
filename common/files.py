"""Attachments: stored next to the data, included in zip backups."""
import io
import uuid
import zipfile
from pathlib import Path

import flet as ft

import records

IMAGES = ("jpg", "jpeg", "png", "webp")
LIMIT = 15 * 1024 * 1024


def directory(app):
    path = app.folder / "files"
    path.mkdir(exist_ok=True)
    return path


def make_zip(app, text):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("data.json", text)
        for path in directory(app).iterdir():
            if records.FILE_NAME.fullmatch(path.name):
                z.write(path, "files/" + path.name)
    return out.getvalue()


def read_zip(app, raw):
    """Returns the data text and writes the attachments (only names in our own format)."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read("data.json").decode("utf-8")
        for info in z.infolist():
            name = info.filename.removeprefix("files/")
            if info.filename == "files/" + name and records.FILE_NAME.fullmatch(name) and info.file_size <= LIMIT:
                (directory(app) / name).write_bytes(z.read(info))
    return text


async def attach(app, row):
    picked = await app.pick([*IMAGES, "pdf"])
    if not picked:
        return
    name, raw = picked
    ext = Path(name).suffix.lower().lstrip(".")
    if ext not in (*IMAGES, "pdf") or len(raw) > LIMIT:
        app.toast("فقط عکس یا PDF تا ۱۵ مگابایت")
        return
    stored = f"{uuid.uuid4().hex}.{ext}"
    (directory(app) / stored).write_bytes(raw)
    row.setdefault("files", []).append(stored)
    app.commit()


def remove(app, row):
    for name in row.get("files", []):
        (directory(app) / name).unlink(missing_ok=True)


def strip(app, row):
    """Thumbnails with save and delete buttons, plus an add button."""
    controls = []
    for name in row.get("files", []):
        path = directory(app) / name
        if not path.exists():
            controls.append(ft.Text("فایل روی این دستگاه نیست", size=12))
            continue

        async def save(_, path=path):
            await app.export("file" + path.suffix, path.read_bytes())

        def delete(_, name=name, path=path):
            def apply():
                row["files"].remove(name)
                path.unlink(missing_ok=True)
                app.commit()

            app.confirm("فایل حذف شود؟", apply)

        preview = (ft.Image(src=path.read_bytes(), width=120, height=120, fit=ft.BoxFit.CONTAIN)
                   if path.suffix.lstrip(".") in IMAGES else ft.Icon(ft.Icons.PICTURE_AS_PDF, size=60))
        controls.append(ft.Column([preview, ft.Row([ft.IconButton(ft.Icons.DOWNLOAD, on_click=save),
                                                    ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=delete)], tight=True)],
                                  tight=True))

    async def add(_):
        await attach(app, row)

    controls.append(ft.TextButton("+ عکس یا PDF", on_click=add))
    return ft.Row(controls, wrap=True)
