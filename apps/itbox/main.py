import asyncio
from pathlib import Path

import flet as ft

import core
from appbase import AMBER, GREEN, RED, App, box, heading, muted
from ui import field


def main(page: ft.Page):
    app = App(page, "itbox", "جعبه‌ی IT")
    mobile = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    state = {"report": "", "warnings": [], "busy": False, "auto": False, "plan": [], "sorter": False}
    folder = field("مسیر پوشه", str(Path.home() / "Downloads"), rtl=False)
    find, replace, prefix = field("متن قدیم"), field("متن جدید"), field("پیشوند")
    number = ft.Checkbox(label="شماره‌گذاری")
    picker = ft.FilePicker()

    def safely(action):
        def click(e):
            try:
                action(e)
            except (ValueError, OSError) as error:
                app.toast(str(error))

        return click

    # ---------- health ----------
    def run_health(_):
        state["report"], state["warnings"] = core.health()
        app.render()

    def health_view():
        async def copy(_):
            await ft.Clipboard().set(state["report"])
            app.toast("کپی شد؛ در تیکت بچسبانید")

        out = [heading("سلامت دستگاه", "بررسی", run_health)]
        if state["report"]:
            out += [ft.Text("⚠ " + w, color=AMBER) for w in state["warnings"]] or [ft.Text("مشکل آشکاری دیده نشد ✓", color=GREEN)]
            out += [box(ft.Text(state["report"], selectable=True, rtl=False, size=13)), ft.FilledButton("کپی گزارش", on_click=copy)]
        return out

    # ---------- speed ----------
    async def measure(_=None):
        if state["busy"]:
            return
        state["busy"] = True
        try:
            record = await asyncio.to_thread(core.speed_test)
            app.data["speeds"].insert(0, record)
            del app.data["speeds"][500:]
            app.save()
        except ValueError as e:
            app.toast(str(e))
        state["busy"] = False
        if page.navigation_bar.selected_index == 1:
            app.render()

    def auto(e):
        state["auto"] = e.control.value

    def speed_view():
        rows = app.data["speeds"]
        top = max((r["down"] for r in rows[:40]), default=1) or 1

        async def export(_):
            from ui import csv_bytes
            await app.export("speed.csv", csv_bytes([["time", "ok", "download", "upload", "ping"],
                             *[[r["time"], r["ok"], r["down"], r["up"], r["ping"]] for r in rows]]))

        return [heading("سرعت اینترنت", "تست", measure),
                muted("هر تست حدود ۶ مگابایت مصرف می‌کند (سرور تست Cloudflare)."),
                ft.Switch(label="تست خودکار هر ۱۵ دقیقه (تا برنامه باز است)", value=state["auto"], on_change=auto),
                muted(f"قطعی‌ها: {sum(not r['ok'] for r in rows)} از {len(rows)} تست"),
                ft.TextButton("خروجی Excel", on_click=export),
                *[box(ft.Text(f"↓ {r['down']}  ↑ {r['up']} Mbps  |  {r['ping']} ms" if r["ok"] else "قطع", rtl=False, color=None if r["ok"] else RED),
                      ft.ProgressBar(value=min(1, r["down"] / top), color=GREEN), muted(r["time"].replace("T", " "))) for r in rows[:40]]]

    # ---------- files ----------
    async def browse(_):
        path = await picker.get_directory_path()
        if path:
            folder.value = path
            page.update()

    def preview_rename(_):
        state["plan"] = core.rename_plan(folder.value.strip(), find.value, replace.value, prefix.value, number.value)
        if not state["plan"]:
            app.toast("تغییری پیدا نشد")
        app.render()

    def preview_sort(_):
        state["plan"] = core.sort_plan(folder.value.strip())
        if not state["plan"]:
            app.toast("فایلی برای مرتب‌سازی نیست")
        app.render()

    def record(done):
        if done:
            app.data["history"].insert(0, {"id": core.new_id(), "moves": done})
            del app.data["history"][20:]
            app.save()

    def apply_plan(_):
        done = core.move(state["plan"])
        record(done)
        app.toast(f"{len(done)} فایل از {len(state['plan'])} تغییر کرد")
        state["plan"] = []
        app.render()

    def undo(_):
        if not app.data["history"]:
            return
        batch = app.data["history"][0]

        def go():
            try:
                done = core.undo(batch["moves"])
            except (ValueError, OSError) as e:
                app.toast(str(e))
                return
            app.data["history"].pop(0)
            app.commit()
            app.toast(f"{len(done)} فایل برگشت")

        app.confirm(f"آخرین تغییر ({len(batch['moves'])} فایل) برگردد؟", go)

    def sorter(e):
        state["sorter"] = e.control.value

    def files_view():
        if mobile:
            return [heading("فایل‌ها"), muted("تغییر نام و مرتب‌سازی فقط در نسخه‌ی ویندوز است.")]
        plan = state["plan"]
        out = [heading("تغییر نام و مرتب‌سازی"),
               ft.Row([ft.Container(folder, expand=True), ft.IconButton(ft.Icons.FOLDER_OPEN, on_click=browse)]),
               box(ft.Text("تغییر نام گروهی"), find, replace, prefix, number, ft.FilledButton("پیش‌نمایش", on_click=safely(preview_rename))),
               box(ft.Text("مرتب‌سازی بر اساس نوع"), ft.Row([ft.FilledButton("پیش‌نمایش", on_click=safely(preview_sort))]),
                   ft.Switch(label="خودکار هر ۵ دقیقه", value=state["sorter"], on_change=sorter))]
        if plan:
            out += [box(*[ft.Text(f"{a.name}  →  {b.relative_to(a.parent)}", size=12, rtl=False) for a, b in plan[:50]],
                        muted(f"{len(plan)} تغییر"), ft.FilledButton("اعمال", on_click=safely(apply_plan)))]
        out.append(ft.OutlinedButton("برگرداندن آخرین تغییر", on_click=undo, disabled=not app.data["history"]))
        return out

    # ---------- calculators ----------
    def calculator(title, fields, run):
        result = ft.Text("", size=18, color=GREEN)

        def click(_):
            try:
                result.value = run()
            except ValueError as e:
                result.value = str(e)
            page.update()

        return box(ft.Text(title, weight=ft.FontWeight.BOLD), *fields, ft.FilledButton("محاسبه", on_click=click), result)

    volts, hours, count, load = field("ولتاژ هر باتری", 12), field("آمپرساعت", 9), field("تعداد باتری", 2), field("بار (وات)", 200)
    level = ft.Dropdown(label="نوع RAID", value="5", options=[ft.DropdownOption(key=k, text=f"RAID {k}") for k in ("0", "1", "5", "6", "10")])
    disks, size = field("تعداد دیسک", 4), field("ظرفیت هر دیسک (TB)", 4)
    data_size, speed = field("حجم (GB)", 100), field("سرعت (Mbps)", 100)

    def transfer():
        s = core.transfer_seconds(core.decimal(data_size.value), core.decimal(speed.value))
        return f"حدود {int(s // 3600)} ساعت و {int(s % 3600 // 60)} دقیقه"

    calculators = [
        calculator("زمان UPS", [volts, hours, count, load], lambda: f"حدود {core.ups_minutes(*[core.decimal(f.value) for f in (volts, hours, count, load)]):.0f} دقیقه (تخمینی)"),
        calculator("فضای RAID", [level, disks, size], lambda: f"فضای مفید: {core.raid(level.value, int(core.decimal(disks.value)), core.decimal(size.value)):g} TB"),
        calculator("زمان انتقال", [data_size, speed], transfer)]

    def calc_view():
        return [heading("ماشین‌حساب IT"), *calculators]

    async def background():
        ticks = 0
        while True:
            await asyncio.sleep(60)
            ticks += 1
            if state["auto"] and ticks % 15 == 0:
                await measure()
            if state["sorter"] and ticks % 5 == 0:
                try:
                    done = core.move(core.sort_plan(folder.value.strip()))
                    record(done)
                except (ValueError, OSError) as e:
                    app.toast(str(e))

    app.start([(ft.Icons.MONITOR_HEART, "سلامت", health_view), (ft.Icons.SPEED, "سرعت", speed_view),
               (ft.Icons.FOLDER, "فایل‌ها", files_view), (ft.Icons.CALCULATE, "حساب", calc_view)])
    page.run_task(background)


ft.run(main, assets_dir="assets")
