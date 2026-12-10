import time
from datetime import datetime

import flet as ft
import flet_geolocator as fg

import core
from appbase import GREEN, RED, App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "sorat", "سرعت‌سنج")
    state = {"meter": None, "start": None}
    speed = ft.Text("0", size=96, color=GREEN, rtl=False)
    info = ft.Text("", text_align=ft.TextAlign.CENTER)
    status = muted("")
    awake = ft.Wakelock()

    def paint():
        m = state["meter"]
        if m:
            speed.value = f"{m.speed:.0f}"
            info.value = f"مسافت {m.km:.2f} km  |  بیشترین {m.top:.0f}  |  میانگین {m.average():.0f}"

    def position(e):
        if not state["meter"]:
            return
        p = e.position
        state["meter"].add(p.latitude, p.longitude, p.speed, p.accuracy, time.monotonic())
        status.value = f"دقت GPS: {p.accuracy:.0f} متر" if p.accuracy is not None else ""
        paint()
        page.update()

    geo = fg.Geolocator(configuration=fg.GeolocatorConfiguration(accuracy=fg.GeolocatorPositionAccuracy.BEST_FOR_NAVIGATION),
                        on_position_change=position,
                        on_error=lambda e: app.toast(f"خطای GPS: {e.data}"))

    async def start(_):
        try:
            allowed = await geo.request_permission()
            if allowed in (fg.GeolocatorPermissionStatus.DENIED, fg.GeolocatorPermissionStatus.DENIED_FOREVER):
                app.toast("دسترسی موقعیت مکانی داده نشد")
                return
            if not await geo.is_location_service_enabled():
                app.toast("Location گوشی را روشن کنید")
                return
            await awake.enable()
        except Exception as e:
            app.toast(f"GPS در دسترس نیست: {e}")
            return
        state.update(meter=core.Meter(), start=datetime.now().isoformat(timespec="minutes"))
        status.value = "در انتظار GPS…"
        paint()
        app.render()

    async def stop(_):
        m = state["meter"]
        state["meter"] = None
        try:
            await awake.disable()
        except Exception:
            pass
        if m and m.km > 0.05:
            app.data["rides"].insert(0, {"id": core.new_id(), "start": state["start"], "km": round(m.km, 2),
                                         "top": round(m.top), "average": round(m.average()), "minutes": round(m.moving / 60)})
            app.save()
        app.render()

    def meter_view():
        button = (ft.FilledButton("پایان و ذخیره", on_click=stop, height=56, bgcolor=RED) if state["meter"]
                  else ft.FilledButton("شروع", on_click=start, height=56))
        return [heading("سرعت‌سنج"), muted("گوشی را روی پایه ببندید، صفحه را روشن و برنامه را جلو نگه دارید. حین حرکت به آن دست نزنید."),
                ft.Container(ft.Column([speed, ft.Text("km/h"), info, status], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                             padding=20, bgcolor="#18202c", border_radius=24),
                button]

    def rides_view():
        out = [heading("سفرهای ثبت‌شده"), muted(f"جمع مسافت: {sum(r['km'] for r in app.data['rides']):.1f} کیلومتر")]
        for ride in app.data["rides"][:100]:
            def delete(_, ride=ride):
                def apply():
                    app.data["rides"].remove(ride)
                    app.commit()

                app.confirm("حذف شود؟", apply)

            out.append(box(ft.Row([ft.Column([ft.Text(f"{ride['km']} کیلومتر"),
                                              muted(f"{ride['start'].replace('T', ' ')}  |  {ride['minutes']} دقیقه  |  بیشترین {ride['top']}  |  میانگین {ride['average']}")],
                                             expand=True, spacing=0),
                                   ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=delete)])))
        return out

    app.start([(ft.Icons.SPEED, "سرعت", meter_view), (ft.Icons.ROUTE, "سفرها", rides_view)])


ft.run(main, assets_dir="assets")
