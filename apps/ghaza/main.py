import flet as ft

import core
from appbase import App, box, heading, muted
from ui import area, delete_button, field, need


def main(page: ft.Page):
    app = App(page, "ghaza", "غذای هفته")

    def edit(recipe=None):
        v = recipe or {}
        name = field("نام غذا", v.get("name"))
        items = area("مواد، هر خط: نام | مقدار (مثل 2 عدد)", v.get("ingredients"), 5)
        steps = area("طرز تهیه", v.get("steps"), 4)

        def ok():
            values = {"name": need(name.value.strip(), "نام را بنویسید"), "ingredients": items.value.strip(), "steps": steps.value.strip()}
            if recipe:
                recipe.update(values)
            else:
                app.data["recipes"].append({"id": core.new_id(), **values})

        app.form("دستور پخت", [name, items, steps], ok)

    def choose(day):
        def change(e):
            app.data["week"] = [s for s in app.data["week"] if s["day"] != day]
            if e.control.value != "-":
                app.data["week"].append({"day": day, "recipe": e.control.value})
            app.commit()

        return change

    def week_view():
        planned = {s["day"]: s["recipe"] for s in app.data["week"]}
        known = {r["id"] for r in app.data["recipes"]}
        options = lambda: [ft.DropdownOption(key="-", text="—"), *[ft.DropdownOption(key=r["id"], text=r["name"]) for r in app.data["recipes"]]]
        return [heading("برنامه‌ی هفته"),
                *[ft.Dropdown(label=name, value=planned.get(i) if planned.get(i) in known else "-", options=options(), on_select=choose(i), width=340)
                  for i, name in enumerate(core.DAYS)]]

    def shop_view():
        items = core.shopping(app.data)
        checked = {c["item"] for c in app.data["checked"]}

        def toggle(item):
            def change(e):
                app.data["checked"] = [c for c in app.data["checked"] if c["item"] != item]
                if e.control.value:
                    app.data["checked"].append({"item": item})
                app.save()

            return change

        async def copy(_):
            await ft.Clipboard().set("\n".join(i for i in items if i not in {c["item"] for c in app.data["checked"]}))
            app.toast("لیست کپی شد")

        def clear(_):
            app.data["checked"] = []
            app.commit()

        return [heading("لیست خرید", "کپی", copy),
                box(*[ft.Checkbox(label=i, value=i in checked, on_change=toggle(i)) for i in items]) if items
                else muted("اول در «هفته» غذا انتخاب کنید."),
                ft.TextButton("برداشتن همه‌ی تیک‌ها", on_click=clear)]

    def recipes_view():
        return [heading("دستورها", "+ غذا", lambda _: edit()),
                *[box(ft.Row([ft.Text(r["name"], expand=True), ft.IconButton(ft.Icons.EDIT, on_click=lambda _, r=r: edit(r)),
                              delete_button(app, app.data["recipes"], r)]),
                      muted(r["ingredients"]), ft.Text(r["steps"], selectable=True)) for r in app.data["recipes"]]]

    app.start([(ft.Icons.CALENDAR_MONTH, "هفته", week_view), (ft.Icons.SHOPPING_CART, "خرید", shop_view),
               (ft.Icons.RESTAURANT, "دستورها", recipes_view)])


ft.run(main, assets_dir="assets")
