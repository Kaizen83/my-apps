"""Template manager used by both the help desk reply app and the email template app."""
import re
from pathlib import Path

import flet as ft

import core
from appbase import App, MUTED, box, heading, muted

FIELD = re.compile(r"\{([^{}\n]{1,30})\}")


def run(page, name, title):
    app = App(page, name, title)
    state = {"q": "", "lang": "all"}
    results = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def edit(item=None, preset=None):
        source = item or preset or {}
        name_f = ft.TextField(label="نام قالب", value=source.get("title", ""))
        category = ft.TextField(label="دسته", value=source.get("category", "عمومی"))
        lang = ft.Dropdown(label="زبان", value=source.get("lang", "fa"), options=[
            ft.DropdownOption(key="fa", text="فارسی"), ft.DropdownOption(key="en", text="English")])
        subject = ft.TextField(label="موضوع (Subject)", value=source.get("subject", ""))
        text = ft.TextField(label="متن؛ جای خالی مثل {نام}", value=source.get("body", ""), multiline=True, min_lines=6, max_lines=12)

        def ok():
            if not (name_f.value.strip() and subject.value.strip() and text.value.strip()):
                raise ValueError("نام، موضوع و متن لازم است")
            new = core.template(name_f.value, category.value, lang.value, subject.value, text.value)
            if item:
                new["id"] = item["id"]
                app.data["templates"][app.data["templates"].index(item)] = new
            else:
                app.data["templates"].append(new)

        extra = []
        if item:
            def delete(_):
                app.close()

                def apply():
                    app.data["templates"].remove(item)
                    app.commit()

                app.confirm("این قالب حذف شود؟", apply)

            extra.append(ft.TextButton("حذف", on_click=delete))
        app.form("ویرایش قالب" if item else "قالب جدید", [name_f, category, lang, subject, text], ok, extra)

    def use(item):
        names = list(dict.fromkeys(FIELD.findall(item["subject"] + "\n" + item["body"])))
        inputs = {n: ft.TextField(label=n, on_change=lambda _: refresh()) for n in names}
        subject = ft.TextField(label="موضوع", read_only=True, rtl=item["lang"] == "fa")
        text = ft.TextField(label="متن آماده", read_only=True, multiline=True, min_lines=5, max_lines=10, rtl=item["lang"] == "fa")

        def fill(source):
            return FIELD.sub(lambda m: inputs[m[1]].value or m[0], source)

        def refresh(update=True):
            subject.value, text.value = fill(item["subject"]), fill(item["body"])
            if update:
                page.update()

        def copier(field, label):
            async def click(_):
                await ft.Clipboard().set(field.value)
                missing = [n for n in names if not inputs[n].value]
                app.toast(f"{label} کپی شد" + (f"؛ هنوز خالی است: {'، '.join(missing)}" if missing else ""))

            return click

        def modify(_):
            app.close()
            edit(item)

        refresh(update=False)
        page.show_dialog(ft.AlertDialog(
            title=ft.Text(item["title"]),
            content=ft.Column([*inputs.values(), subject, text], tight=True, scroll=ft.ScrollMode.AUTO, width=340),
            actions=[ft.FilledButton("کپی متن", on_click=copier(text, "متن")),
                     ft.OutlinedButton("کپی موضوع", on_click=copier(subject, "موضوع")),
                     ft.TextButton("ویرایش", on_click=modify), ft.TextButton("بستن", on_click=app.close)]))

    def fill_results():
        q = state["q"].lower()
        found = [t for t in app.data["templates"]
                 if (state["lang"] == "all" or t["lang"] == state["lang"])
                 and q in f"{t['title']} {t['category']} {t['subject']} {t['body']}".lower()]
        results.controls = [box(ft.Text(t["title"]), muted(f"{t['category']}  |  {t['subject']}"),
                                on_click=lambda _, t=t: use(t)) for t in found]
        if not found:
            results.controls = [ft.Text("قالبی پیدا نشد.", color=MUTED)]

    def list_view():
        def search(e):
            state["q"] = e.control.value
            fill_results()
            page.update()

        def choose(e):
            state["lang"] = e.control.value
            fill_results()
            page.update()

        async def import_text(_):
            try:
                picked = await app.pick(["txt"])
                if not picked:
                    return
                text = picked[1].decode("utf-8-sig").strip()
            except Exception:
                app.toast("فایل خوانده نشد؛ با UTF-8 ذخیره کنید")
                return
            first, _, rest = text.partition("\n")
            if first.lower().startswith(("subject:", "موضوع:")):
                subject, text = first.split(":", 1)[1].strip(), rest.strip()
            else:
                subject = Path(picked[0]).stem
            edit(preset={"title": Path(picked[0]).stem, "subject": subject, "body": text})

        fill_results()
        return [heading(title, "+ قالب", lambda _: edit()),
                ft.TextField(label="جستجو", value=state["q"], on_change=search),
                ft.Row([ft.Dropdown(value=state["lang"], on_select=choose, options=[
                    ft.DropdownOption(key="all", text="همه‌ی زبان‌ها"), ft.DropdownOption(key="fa", text="فارسی"),
                    ft.DropdownOption(key="en", text="English")]),
                    ft.TextButton("ورود از فایل txt", on_click=import_text)], wrap=True),
                results]

    app.start([(ft.Icons.MAIL, "قالب‌ها", list_view)])
