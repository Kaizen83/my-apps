from datetime import date

import flet as ft

import core
from appbase import GREEN, MUTED, App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "personel", "ورود و خروج پرسنل")

    def new_case(_):
        person = ft.TextField(label="نام همکار")
        kind = ft.Dropdown(label="نوع", value=app.data["templates"][0]["id"], options=[
            ft.DropdownOption(key=t["id"], text=t["title"]) for t in app.data["templates"]])
        when = ft.TextField(label="تاریخ", value=core.shamsi(date.today().isoformat()))

        def ok():
            if not person.value.strip():
                raise ValueError("نام را بنویسید")
            template = next(t for t in app.data["templates"] if t["id"] == kind.value)
            app.data["cases"].insert(0, core.new_case(template, person.value.strip(), core.parse_shamsi(when.value)))

        app.form("پرونده‌ی جدید", [person, kind, when], ok)

    def card(case):
        def toggle(step):
            def change(e):
                step["done"] = e.control.value
                app.commit()

            return change

        async def export(_):
            await app.export(f"checklist-{case['id']}.html", core.report(case))

        def delete(_):
            def apply():
                app.data["cases"].remove(case)
                app.commit()

            app.confirm("پرونده حذف شود؟", apply)

        done = core.progress(case)
        return ft.Container(ft.ExpansionTile(
            title=ft.Text(f"{case['kind']}: {case['person']}"),
            subtitle=ft.Text(f"{core.shamsi(case['date'])}  |  {done:.0%}", color=GREEN if done == 1 else MUTED),
            key=case["id"], maintain_state=True,
            controls=[ft.ProgressBar(value=done, color=GREEN),
                      *[ft.Checkbox(label=s["title"], value=s["done"], on_change=toggle(s)) for s in case["steps"]],
                      ft.Row([ft.TextButton("فرم چاپی", on_click=export), ft.TextButton("حذف", on_click=delete)])]),
            bgcolor="#18202c", border_radius=16)

    def cases_view():
        return [heading("پرونده‌ها", "+ پرونده", new_case),
                muted("فرم چاپی را در مرورگر باز کنید و Print یا Save as PDF بزنید."),
                *[card(c) for c in app.data["cases"]]]

    def edit(template):
        steps = ft.TextField(label="هر مرحله در یک خط", value="\n".join(template["steps"]), multiline=True, min_lines=8, max_lines=14)

        def ok():
            lines = [x.strip() for x in steps.value.splitlines() if x.strip()]
            if not lines:
                raise ValueError("حداقل یک مرحله")
            template["steps"] = lines

        app.form(f"مراحل {template['title']}", [steps], ok)

    def templates_view():
        return [heading("مراحل استاندارد"), muted("تغییرها روی پرونده‌های بعدی اعمال می‌شود."),
                *[box(ft.Text(t["title"], weight=ft.FontWeight.BOLD), muted("، ".join(t["steps"])),
                      ft.OutlinedButton("ویرایش", on_click=lambda _, t=t: edit(t))) for t in app.data["templates"]]]

    app.start([(ft.Icons.BADGE, "پرونده‌ها", cases_view), (ft.Icons.CHECKLIST, "مراحل", templates_view)])


ft.run(main, assets_dir="assets")
