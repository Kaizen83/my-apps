import flet as ft

import templates_ui


def main(page: ft.Page):
    templates_ui.run(page, "pasokhyar", "پاسخ‌یار")


ft.run(main, assets_dir="assets")
