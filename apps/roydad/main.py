import asyncio
from datetime import date

import flet as ft

import core
from appbase import AMBER, GREEN, RED, App, box, heading, muted
from ui import area, delete_button, field, need


def main(page: ft.Page):
    app = App(page, "roydad", "رویداد و دورهمی")
    state = {"cup": None, "running": None}
    clock = ft.Text("", size=44, rtl=False)

    def go(cup_id):
        def click(_):
            state["cup"] = cup_id
            app.render()

        return click

    # ---------- tournament ----------
    def new_cup(_):
        title, teams = field("نام مسابقه"), area("تیم‌ها یا نفرات، هر خط یکی")
        kind = ft.Dropdown(label="نوع", value="league", options=[ft.DropdownOption(key="league", text="لیگ"), ft.DropdownOption(key="ko", text="حذفی")])

        def ok():
            names = list(dict.fromkeys(x.strip() for x in teams.value.splitlines() if x.strip()))
            if not 2 <= len(names) <= 32:
                raise ValueError("بین ۲ تا ۳۲ تیم")
            names = core.shuffled(names)
            make = core.league if kind.value == "league" else core.knockout
            cup = {"id": core.new_id(), "title": need(title.value.strip(), "نام را بنویسید"), "kind": kind.value, "teams": names, "matches": make(names)}
            app.data["cups"].insert(0, cup)
            state["cup"] = cup["id"]

        app.form("مسابقه‌ی جدید", [title, kind, teams], ok)

    def score(cup, match):
        a, b = field(match["a"], match["sa"] if match["sa"] is not None else ""), field(match["b"], match["sb"] if match["sb"] is not None else "")

        def ok():
            if not a.value.strip() or not b.value.strip():
                raise ValueError("هر دو نتیجه را بنویسید")
            x, y = core.number(a.value), core.number(b.value)
            if cup["kind"] == "ko":
                if x == y:
                    raise ValueError("در حذفی مساوی نداریم؛ نتیجه‌ی پنالتی را هم حساب کنید")
                # changing a result removes later rounds
                cup["matches"] = [m for m in cup["matches"] if m["round"] <= match["round"]]
            match["sa"], match["sb"] = x, y

        app.form("نتیجه", [a, b], ok)

    def cup_detail(cup):
        out = [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go(None)), heading(cup["title"])]
        if cup["kind"] == "ko":
            before = len(cup["matches"])
            champion = core.advance(cup)
            if len(cup["matches"]) != before:
                app.save()
            if champion:
                out.append(ft.Text(f"🏆 قهرمان: {champion}", size=24, color=GREEN))
        else:
            out.append(box(muted("تیم  |  بازی  |  امتیاز  |  تفاضل"),
                           *[ft.Text(f"{i}. {t}  |  {p}  |  {pts}  |  {d:+}") for i, (t, p, pts, d) in enumerate(core.table(cup), 1)]))
        for m in cup["matches"]:
            if m["b"] is None:
                out.append(muted(f"دور {m['round']}: {m['a']} بدون بازی بالا می‌رود"))
                continue
            result = "—" if m["sa"] is None else f"{m['sa']} - {m['sb']}"
            out.append(box(muted(f"دور {m['round']}"), ft.Text(f"{m['a']}  ×  {m['b']}"), ft.Text(result, rtl=False, color=AMBER),
                           on_click=lambda _, m=m: score(cup, m)))

        def remove(_):
            def apply():
                app.data["cups"].remove(cup)
                state["cup"] = None
                app.commit()

            app.confirm("مسابقه حذف شود؟", apply)

        return out + [ft.TextButton("حذف مسابقه", on_click=remove)]

    def cups_view():
        cup = next((c for c in app.data["cups"] if c["id"] == state["cup"]), None)
        if cup:
            return cup_detail(cup)
        return [heading("مسابقات", "+ مسابقه", new_cup),
                *[box(ft.Text(c["title"]), muted(f"{'لیگ' if c['kind'] == 'league' else 'حذفی'}  |  {len(c['teams'])} تیم"), on_click=go(c["id"]))
                  for c in app.data["cups"]]]

    # ---------- seating ----------
    def edit_event(event=None):
        v = event or {}
        title = field("نام رویداد", v.get("title"))
        guests = area("مهمان‌ها، هر خط: نام | گروه (اختیاری)", v.get("guests"), 5)
        tables, seats = field("تعداد میز", v.get("tables", 3)), field("صندلی هر میز", v.get("seats", 8))

        def ok():
            t, s = core.number(tables.value), core.number(seats.value)
            if not (0 < t <= 100 and 0 < s <= 50):
                raise ValueError("تعداد میز یا صندلی درست نیست")
            people = core.parse_guests(guests.value)
            if not people:
                raise ValueError("مهمان‌ها را بنویسید")
            values = {"title": need(title.value.strip(), "نام را بنویسید"), "guests": guests.value.strip(), "tables": t, "seats": s,
                      "plan": core.seat(people, t, s)}
            if event:
                event.update(values)
            else:
                app.data["events"].insert(0, {"id": core.new_id(), **values})

        app.form("چیدمان", [title, guests, tables, seats], ok)

    def seating_view():
        out = [heading("چیدمان مهمان‌ها", "+ رویداد", lambda _: edit_event())]
        for event in app.data["events"]:
            text = "\n".join(f"میز {i}: {'، '.join(t) or 'خالی'}" for i, t in enumerate(event["plan"], 1))

            async def copy(_, text=text):
                await ft.Clipboard().set(text)
                app.toast("کپی شد")

            out.append(box(ft.Row([ft.Text(event["title"], expand=True), delete_button(app, app.data["events"], event)]),
                           ft.Text(text, selectable=True),
                           ft.Row([ft.OutlinedButton("ویرایش و چیدن دوباره", on_click=lambda _, e=event: edit_event(e)),
                                   ft.TextButton("کپی", on_click=copy)], wrap=True)))
        return out

    # ---------- screen time ----------
    def used(kid):
        return kid["used"] if kid.get("day") == date.today().isoformat() else 0

    def add_kid(_):
        name, limit = field("نام"), field("سقف روزانه (دقیقه)", 60)

        def ok():
            if not 0 < core.number(limit.value) <= 1440:
                raise ValueError("دقیقه درست نیست")
            app.data["kids"].append({"id": core.new_id(), "name": need(name.value.strip(), "نام را بنویسید"),
                                     "limit": core.number(limit.value), "used": 0, "day": ""})

        app.form("عضو جدید", [name, limit], ok)

    def stop_timer():
        running = state["running"]
        if running:
            state["running"] = None
            kid, start = running
            kid["used"] = used(kid) + (asyncio.get_running_loop().time() - start)
            kid["day"] = date.today().isoformat()
            app.save()

    async def toggle(kid):
        was = state["running"] and state["running"][0] is kid
        stop_timer()
        if not was:
            state["running"] = (kid, asyncio.get_running_loop().time())
        app.render()

    def time_view():
        out = [heading("نوبت و زمان", "+ عضو", add_kid), muted("هشدار فقط وقتی برنامه باز است. این برنامه دستگاه را قفل نمی‌کند.")]
        running = state["running"]
        if running:
            out.append(box(ft.Text(running[0]["name"]), clock))
        for kid in app.data["kids"]:
            active = bool(running and running[0] is kid)

            async def press(_, kid=kid):
                await toggle(kid)

            out.append(box(ft.Row([ft.Column([ft.Text(kid["name"]), muted(f"امروز {used(kid) / 60:.0f} از {kid['limit']} دقیقه")], expand=True, spacing=0),
                                   ft.FilledButton("توقف" if active else "شروع", on_click=press),
                                   delete_button(app, app.data["kids"], kid, after=lambda active=active: state.update(running=None) if active else None)])))
        return out

    async def tick():
        alerted = None
        while True:
            await asyncio.sleep(1)
            if not state["running"]:
                continue
            kid, start = state["running"]
            left = kid["limit"] * 60 - used(kid) - (asyncio.get_running_loop().time() - start)
            clock.value = f"{int(max(left, 0) // 60):02d}:{int(max(left, 0) % 60):02d}"
            clock.color = RED if left < 60 else GREEN
            if left <= 0 and alerted != (kid["id"], start):
                alerted = (kid["id"], start)
                app.toast(f"وقت {kid['name']} تمام شد")
            if page.navigation_bar.selected_index == 2:
                page.update()

    app.start([(ft.Icons.EMOJI_EVENTS, "مسابقه", cups_view), (ft.Icons.TABLE_RESTAURANT, "میزها", seating_view),
               (ft.Icons.HOURGLASS_BOTTOM, "زمان", time_view)])
    page.run_task(tick)


ft.run(main, assets_dir="assets")
