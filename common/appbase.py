"""Shared UI shell: theme, storage, automatic backups, export/restore and sync."""
import json
import os
from datetime import date
from pathlib import Path

import flet as ft

import core
import sync

BG, CARD = "#0f141c", "#18202c"
GREEN, RED, AMBER, BLUE, MUTED = "#36c98f", "#f0616d", "#f5b942", "#4f8cff", "#8d9bb0"


def setup(page, title):
    page.title = title
    page.rtl = True
    page.fonts = {"vazir": "Vazirmatn-Regular.ttf"}
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = page.dark_theme = ft.Theme(color_scheme_seed=BLUE, font_family="vazir")
    page.bgcolor = BG
    page.padding = 14


def box(*controls, **kw):
    return ft.Container(ft.Column(list(controls), spacing=8), bgcolor=CARD, padding=14, border_radius=16, **kw)


def muted(text):
    return ft.Text(text, color=MUTED, size=12)


def heading(text, button=None, action=None):
    row = [ft.Text(text, size=19, weight=ft.FontWeight.BOLD)]
    if button:
        row.append(ft.FilledButton(button, on_click=action))
    return ft.Row(row, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)


class App:
    def __init__(self, page, name, title):
        setup(page, title)
        self.page, self.name = page, name
        self.folder = Path(os.getenv("FLET_APP_STORAGE_DATA") or Path.home() / f".{name}")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.store = self.folder / "data.json"
        try:
            self.data = self._read()
        except (ValueError, OSError):
            self.store.replace(self.folder / "damaged.json")
            self.data = core.initial()
        self.picker = ft.FilePicker()
        self.body = ft.ListView(expand=True, spacing=10)
        self.views = []
        try:
            self.config = json.loads((self.folder / "sync.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.config = {}
        self.url = ft.TextField(label="آدرس همگام‌سازی", value=self.config.get("url", ""))
        self.token = ft.TextField(label="رمز", value=self.config.get("token", ""), password=True, can_reveal_password=True)

    def _read(self):
        if not self.store.exists():
            return core.initial()
        return core.parse_backup(self.store.read_text(encoding="utf-8"))

    def _write(self, path, data):
        tmp = Path(str(path) + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)

    def save(self):
        # one automatic copy per day of the previous state, last 14 kept
        if self.store.exists():
            copies = self.folder / "backups"
            copies.mkdir(exist_ok=True)
            today = copies / f"{date.today()}.json"
            if not today.exists():
                today.write_bytes(self.store.read_bytes())
                for old in sorted(copies.glob("*.json"))[:-14]:
                    old.unlink()
        self._write(self.store, self.data)

    def commit(self):
        self.save()
        self.render()

    def toast(self, text):
        self.page.show_dialog(ft.SnackBar(ft.Text(text)))

    def close(self, _=None):
        self.page.pop_dialog()

    def confirm(self, title, action, note=""):
        def yes(_):
            self.close()
            action()

        self.page.show_dialog(ft.AlertDialog(title=ft.Text(title), content=ft.Text(note) if note else None, actions=[
            ft.TextButton("بله", on_click=yes), ft.TextButton("خیر", on_click=self.close)]))

    def form(self, title, fields, on_ok, extra=()):
        error = ft.Text("", color=RED)

        def ok(_):
            try:
                on_ok()
            except ValueError as e:
                error.value = str(e)
                self.page.update()
                return
            self.close()
            self.commit()

        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text(title),
            content=ft.Column([*fields, error], tight=True, scroll=ft.ScrollMode.AUTO, width=340),
            actions=[ft.FilledButton("ذخیره", on_click=ok), ft.TextButton("انصراف", on_click=self.close), *extra]))

    async def export(self, name, content):
        try:
            path = await self.picker.save_file(file_name=name, src_bytes=content)
            mobile = self.page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
            if path and not self.page.web and not mobile:
                Path(path).write_bytes(content)
            if path:
                self.toast("ذخیره شد")
        except Exception as e:
            self.toast(f"ذخیره نشد: {e}")

    async def pick(self, extensions):
        files = await self.picker.pick_files(allowed_extensions=extensions, file_type=ft.FilePickerFileType.CUSTOM, with_data=True)
        if not files:
            return None
        return files[0].name, files[0].bytes or Path(files[0].path).read_bytes()

    def run_sync(self, choice=None):
        address = self.url.value.strip()
        state = self.config.get("state", {}) if address == self.config.get("url") else {}
        try:
            action, new, state = sync.sync(address, self.token.value, self.data, state, choice)
        except Exception as e:
            self.toast(f"همگام‌سازی نشد: {e}")
            return
        if action == "conflict":
            def pick(which):
                def click(_):
                    self.close()
                    self.run_sync(which)

                return click

            self.page.show_dialog(ft.AlertDialog(
                title=ft.Text("هر دو طرف تغییر کرده‌اند"),
                content=ft.Text("کدام نسخه بماند؟ نسخه‌ی دیگر جایگزین می‌شود."),
                actions=[ft.TextButton("این دستگاه", on_click=pick("local")),
                         ft.TextButton("ابر", on_click=pick("cloud")),
                         ft.TextButton("انصراف", on_click=self.close)]))
            return
        if action == "pulled":
            self._write(self.folder / "before-sync.json", self.data)
            self.data = new
            self.save()
        self.config = {"url": address, "token": self.token.value, "state": state}
        (self.folder / "sync.json").write_text(json.dumps(self.config), encoding="utf-8")
        self.render()
        self.toast({"pushed": "به ابر فرستاده شد", "pulled": "از ابر دریافت شد", "same": "به‌روز است"}[action])

    def backup_view(self):
        async def backup(_):
            text = json.dumps(self.data, ensure_ascii=False)
            if getattr(core, "FILES", False):
                import files
                await self.export(f"{self.name}-{date.today()}.zip", files.make_zip(self, text))
            else:
                await self.export(f"{self.name}-{date.today()}.json", text.encode("utf-8"))

        async def restore(_):
            try:
                with_files = getattr(core, "FILES", False)
                picked = await self.pick(["zip", "json"] if with_files else ["json"])
                if not picked:
                    return
                if with_files and picked[0].lower().endswith(".zip"):
                    import files
                    new = core.parse_backup(files.read_zip(self, picked[1]))
                else:
                    new = core.parse_backup(picked[1].decode("utf-8-sig"))
            except Exception:
                self.toast("فایل پشتیبان معتبر نیست")
                return

            def apply():
                self._write(self.folder / "before-restore.json", self.data)
                self.data = new
                self.commit()

            self.confirm("اطلاعات فعلی جایگزین شود؟", apply)

        out = [heading("پشتیبان و همگام‌سازی"),
               box(ft.Text("پشتیبان"), muted("هر روز یک نسخه‌ی خودکار داخل برنامه نگه داشته می‌شود. برای امنیت، گاهی فایل را در OneDrive هم ذخیره کنید."),
                    ft.Row([ft.FilledButton("گرفتن پشتیبان", on_click=backup), ft.OutlinedButton("بازیابی", on_click=restore)], wrap=True))]
        if getattr(core, "SYNC", True):
            out.append(box(ft.Text("همگام‌سازی گوشی و ویندوز"), self.url, self.token,
                           ft.FilledButton("همگام‌سازی", on_click=lambda _: self.run_sync())))
        return out

    def render(self):
        self.body.controls = self.views[self.page.navigation_bar.selected_index]()
        self.page.update()

    def start(self, tabs):
        """tabs: list of (icon, label, view function)."""
        tabs = [*tabs, (ft.Icons.CLOUD, "پشتیبان", self.backup_view)]
        self.views = [t[2] for t in tabs]
        self.page.navigation_bar = ft.NavigationBar(on_change=lambda _: self.render(), destinations=[
            ft.NavigationBarDestination(icon=icon, label=label) for icon, label, _ in tabs])
        self.page.add(ft.SafeArea(content=self.body, expand=True))
        self.render()
