from datetime import date

import flet as ft

import core
from appbase import AMBER, GREEN, RED, App, box, heading, muted
from ui import area, delete_button, field, need, today_text


def main(page: ft.Page):
    app = App(page, "jalase", "صورت‌جلسه")
    state = {"open": None}

    def go(meeting_id):
        def click(_):
            state["open"] = meeting_id
            app.render()

        return click

    def edit(m=None):
        v = m or {}
        title = field("موضوع جلسه", v.get("title"))
        when = field("تاریخ", core.shamsi(v["date"]) if v else today_text())
        who = field("حاضران", v.get("attendees"))
        notes = area("تصمیم‌ها و خلاصه", v.get("notes"))

        def ok():
            values = {"title": need(title.value.strip(), "موضوع را بنویسید"), "date": core.parse_shamsi(when.value),
                      "attendees": who.value.strip(), "notes": notes.value.strip()}
            if m:
                m.update(values)
            else:
                new = {"id": core.new_id(), "actions": [], **values}
                app.data["meetings"].insert(0, new)
                state["open"] = new["id"]

        app.form("ویرایش" if m else "جلسه‌ی جدید", [title, when, who, notes], ok)

    def add_action(m):
        what, owner, due = field("کار"), field("مسئول"), field("موعد (اختیاری)")

        def ok():
            m["actions"].append({"what": need(what.value.strip(), "کار را بنویسید"), "owner": need(owner.value.strip(), "مسئول را بنویسید"),
                                 "due": core.parse_shamsi(due.value) if due.value.strip() else None, "done": False})

        app.form("اقدام جدید", [what, owner, due], ok)

    def action_row(m, a, with_title=False):
        def check(e):
            a["done"] = e.control.value
            app.commit()

        late = a.get("due") and not a["done"] and a["due"] < date.today().isoformat()
        note = a["owner"] + (f"  |  {core.shamsi(a['due'])}" if a.get("due") else "") + (f"  |  {m['title']}" if with_title else "")
        return box(ft.Row([ft.Checkbox(value=a["done"], on_change=check),
                           ft.Column([ft.Text(a["what"]), ft.Text(note, size=12, color=RED if late else AMBER)], expand=True, spacing=0),
                           delete_button(app, m["actions"], a)]))

    def detail(m):
        subject, body = core.email(m)

        def copier(text, label):
            async def click(_):
                await ft.Clipboard().set(text)
                app.toast(f"{label} کپی شد")

            return click

        async def export(_):
            await app.export("minutes.html", core.html(m))

        def remove(_):
            def apply():
                app.data["meetings"].remove(m)
                state["open"] = None
                app.commit()

            app.confirm("جلسه حذف شود؟", apply)

        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go(None)), heading(m["title"]),
                box(muted(f"{core.shamsi(m['date'])}  |  {m['attendees']}"), ft.Text(m["notes"], selectable=True),
                    ft.TextButton("ویرایش", on_click=lambda _: edit(m))),
                heading("اقدام‌ها", "+ اقدام", lambda _: add_action(m)),
                *[action_row(m, a) for a in m["actions"]],
                box(ft.Text("ایمیل پیگیری"), muted("Subject: " + subject), ft.Row([
                    ft.FilledButton("کپی متن", on_click=copier(body, "متن")), ft.OutlinedButton("کپی موضوع", on_click=copier(subject, "موضوع")),
                    ft.TextButton("نسخه‌ی چاپی", on_click=export), ft.TextButton("حذف جلسه", on_click=remove)], wrap=True))]

    def meetings_view():
        m = next((x for x in app.data["meetings"] if x["id"] == state["open"]), None)
        if m:
            return detail(m)
        return [heading("جلسه‌ها", "+ جلسه", lambda _: edit()),
                *[box(ft.Text(x["title"]), muted(f"{core.shamsi(x['date'])}  |  {sum(not a['done'] for a in x['actions'])} کار باز"),
                      on_click=go(x["id"])) for x in app.data["meetings"]]]

    def open_view():
        rows = [(m, a) for m in app.data["meetings"] for a in m["actions"] if not a["done"]]
        rows.sort(key=lambda r: r[1].get("due") or "9999")
        return [heading("کارهای باز"), *[action_row(m, a, True) for m, a in rows],
                *([ft.Text("کار بازی نیست ✓", color=GREEN)] if not rows else [])]

    app.start([(ft.Icons.GROUPS, "جلسه‌ها", meetings_view), (ft.Icons.TASK_ALT, "کارهای باز", open_view)])


ft.run(main, assets_dir="assets")
