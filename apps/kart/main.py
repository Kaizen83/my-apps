import flet as ft

import core
from appbase import App, box, heading, muted
from ui import area, delete_button, field

STYLES = {"gold": ("شب طلایی", ["#141e30", "#243b55"], "#ffd479", "✨"), "rose": ("گلبهی", ["#ff9a9e", "#fecfef"], "#4a1030", "🌸"),
          "green": ("بهاری", ["#134e5e", "#71b280"], "#ffffff", "🌿"), "party": ("جشن", ["#7f00ff", "#e100ff"], "#ffffff", "🎉"),
          "night": ("یلدا", ["#42041a", "#8e0e00"], "#ffe3e3", "🍉")}
TEXTS = {"تولد": "تولدت مبارک!\nسالی پر از سلامتی و شادی برایت آرزو می‌کنم.", "نوروز": "نوروزتان پیروز\nسال نو پر از خیر و برکت باشد.",
         "تبریک": "تبریک می‌گویم!\nموفقیت‌هایت پایدار باشد.", "تشکر": "از لطف و همراهی شما صمیمانه سپاسگزارم.",
         "یلدا": "شب یلدا مبارک\nدلتان گرم و شادی‌هایتان بلند."}


def main(page: ft.Page):
    app = App(page, "kart", "کارت‌ساز")
    form = {"style": "gold"}
    to, sender = field("برای"), field("از طرف")
    text = area("متن", TEXTS["تولد"], 3)
    holder = ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    shot = ft.Screenshot(ft.Container())

    def preview():
        _, colors, ink, emoji = STYLES[form["style"]]
        line = lambda value, size, **kw: ft.Text(value, size=size, color=ink, text_align=ft.TextAlign.CENTER, **kw)
        shot.content = ft.Container(
            width=330, height=440, padding=24, border_radius=20, alignment=ft.Alignment.CENTER,
            gradient=ft.LinearGradient(colors=colors, begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT),
            content=ft.Column([line(emoji, 54), line(to.value, 24, weight=ft.FontWeight.BOLD), line(text.value, 18),
                               line(emoji * 3, 18), line(sender.value, 14)], spacing=14, tight=True,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER))

    def changed(_=None):
        preview()
        page.update()

    to.on_change = sender.on_change = text.on_change = changed

    def style(e):
        form["style"] = e.control.value
        changed()

    def preset(e):
        text.value = TEXTS[e.control.value]
        changed()

    async def save_image(_):
        try:
            content = await shot.capture(pixel_ratio=3)
        except Exception as e:
            app.toast(f"تصویر ساخته نشد: {e}")
            return
        await app.export("card.png", content)

    def keep(_):
        app.data["cards"].insert(0, {"id": core.new_id(), "to": to.value, "sender": sender.value, "text": text.value, "style": form["style"]})
        app.commit()
        app.toast("نگه داشته شد")

    def make_view():
        preview()
        holder.controls = [shot]
        return [heading("کارت‌ساز"),
                ft.Dropdown(label="طرح", value=form["style"], on_select=style, options=[ft.DropdownOption(key=k, text=v[0]) for k, v in STYLES.items()]),
                ft.Dropdown(label="متن آماده", on_select=preset, options=[ft.DropdownOption(key=k, text=k) for k in TEXTS]),
                to, text, sender, holder,
                ft.Row([ft.FilledButton("ذخیره‌ی تصویر", on_click=save_image), ft.OutlinedButton("نگه‌داشتن", on_click=keep)], wrap=True)]

    def saved_view():
        def use(card):
            def click(_):
                to.value, sender.value, text.value, form["style"] = card["to"], card["sender"], card["text"], card["style"]
                page.navigation_bar.selected_index = 0
                app.render()

            return click

        return [heading("کارت‌های من"),
                *[box(ft.Row([ft.Column([ft.Text(c["to"] or "بدون نام"), muted(c["text"][:60])], expand=True, spacing=0),
                              ft.FilledButton("باز کردن", on_click=use(c)), delete_button(app, app.data["cards"], c)])) for c in app.data["cards"]]]

    app.start([(ft.Icons.CARD_GIFTCARD, "ساخت", make_view), (ft.Icons.COLLECTIONS, "کارت‌ها", saved_view)])


ft.run(main, assets_dir="assets")
