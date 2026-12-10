import math

import flet as ft

import core
from appbase import AMBER, GREEN, box, heading, muted, setup


def main(page: ft.Page):
    setup(page, "تراز و قطب‌نما")
    state = {"zero": (0.0, 0.0), "last": (0.0, 0.0), "mag": None}
    angles = ft.Text("—", size=36, rtl=False)
    bubble = ft.Container(width=44, height=44, border_radius=22, bgcolor=GREEN, left=88, top=88)
    compass = ft.Text("—", size=40, rtl=False)
    name = ft.Text("")

    def gravity(e):
        state["last"] = core.tilt(e.x, e.y, e.z)
        a, b = (v - z for v, z in zip(state["last"], state["zero"]))
        angles.value = f"{a:+.1f}°   {b:+.1f}°"
        bubble.left = 88 + max(-88, min(88, a * 6))
        bubble.top = 88 - max(-88, min(88, b * 6))
        bubble.bgcolor = GREEN if abs(a) < 0.7 and abs(b) < 0.7 else AMBER
        page.update()

    def magnet(e):
        # smooth the noisy sensor
        old = state["mag"] or (e.x, e.y)
        state["mag"] = (old[0] * 0.8 + e.x * 0.2, old[1] * 0.8 + e.y * 0.2)
        value = core.heading(*state["mag"])
        compass.value = f"{value:.0f}°"
        name.value = core.direction(value)

    def failed(_):
        page.show_dialog(ft.SnackBar(ft.Text("این دستگاه حسگر لازم را ندارد")))

    interval = ft.Duration(milliseconds=150)
    if page.platform == ft.PagePlatform.ANDROID:
        page.services.append(ft.Accelerometer(interval=interval, on_reading=gravity, on_error=failed))
        page.services.append(ft.Magnetometer(interval=interval, on_reading=magnet, on_error=failed))

    def zero(_):
        state["zero"] = state["last"]

    def reset(_):
        state["zero"] = (0.0, 0.0)

    page.add(ft.SafeArea(expand=True, content=ft.ListView(expand=True, spacing=10, controls=[
        heading("تراز"), muted("گوشی را صاف روی سطح بگذارید."),
        box(ft.Row([ft.Stack([ft.Container(width=220, height=220, border_radius=110, border=ft.Border.all(2, "#273244")), bubble],
                             width=220, height=220)], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([angles], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([ft.OutlinedButton("صفر کردن روی این سطح", on_click=zero), ft.TextButton("حالت عادی", on_click=reset)], wrap=True)),
        heading("قطب‌نما"),
        box(ft.Row([compass, name], alignment=ft.MainAxisAlignment.CENTER),
            muted("شمال مغناطیسی. دور از فلز و آهنربا نگه دارید و اگر پرت بود، گوشی را به شکل عدد ۸ حرکت دهید."))])))


ft.run(main, assets_dir="assets")
