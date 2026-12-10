import flet as ft

import core
from appbase import App, box, heading, muted

KINDS = {"text": "متن یا لینک", "wifi": "Wi-Fi", "card": "کارت ویزیت"}


def main(page: ft.Page):
    app = App(page, "qrsaz", "استودیوی QR")
    form = {"kind": "text", "result": None}
    fields = {"text": [ft.TextField(label="متن یا لینک", multiline=True, max_lines=4)],
              "wifi": [ft.TextField(label="نام شبکه (SSID)"), ft.TextField(label="رمز (خالی = بدون رمز)")],
              "card": [ft.TextField(label=x) for x in ("نام", "تلفن", "ایمیل", "سازمان")]}

    def content():
        values = [f.value.strip() for f in fields[form["kind"]]]
        if not values[0]:
            raise ValueError("فیلد اول را پر کنید")
        if form["kind"] == "wifi":
            return core.wifi(values[0], fields["wifi"][1].value)
        return core.vcard(*values) if form["kind"] == "card" else values[0]

    def make(_):
        try:
            text = content()
            core.png(text)
        except ValueError as e:
            app.toast(str(e))
            return
        form["result"] = (fields[form["kind"]][0].value.strip()[:40], text)
        app.render()

    def preview(title, text, saved=None):
        async def export(_):
            await app.export("qr.png", core.png(text, 16))

        def keep(_):
            app.data["codes"].insert(0, {"id": core.new_id(), "title": title, "text": text})
            app.commit()

        def delete(_):
            def apply():
                app.data["codes"].remove(saved)
                app.commit()

            app.confirm("حذف شود؟", apply)

        buttons = [ft.FilledButton("ذخیره‌ی PNG", on_click=export),
                   ft.TextButton("حذف", on_click=delete) if saved else ft.OutlinedButton("نگه‌داشتن", on_click=keep)]
        return box(ft.Text(title), ft.Image(src=core.png(text), width=220, height=220), ft.Row(buttons, wrap=True))

    def create_view():
        def choose(e):
            form.update(kind=e.control.value, result=None)
            app.render()

        out = [heading("ساخت QR"), ft.Dropdown(value=form["kind"], on_select=choose, options=[
            ft.DropdownOption(key=k, text=v) for k, v in KINDS.items()]), *fields[form["kind"]],
            ft.FilledButton("ساخت", on_click=make)]
        if form["result"]:
            out.append(preview(*form["result"]))
        return out

    def saved_view():
        return [heading("ذخیره‌شده‌ها"), muted("رمز Wi-Fi ذخیره‌شده، رمزنگاری نمی‌شود."),
                *[preview(c["title"], c["text"], c) for c in app.data["codes"][:30]]]

    app.start([(ft.Icons.QR_CODE_2, "ساخت", create_view), (ft.Icons.BOOKMARKS, "ذخیره‌ها", saved_view)])


ft.run(main, assets_dir="assets")
