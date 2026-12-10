import flet as ft

import templates_ui


def main(page: ft.Page):
    templates_ui.run(page, "nameyar", "نامه‌یار")


ft.run(main, assets_dir="assets")
