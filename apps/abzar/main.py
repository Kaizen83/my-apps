import asyncio

import flet as ft

import core
from appbase import App, box, heading


def main(page: ft.Page):
    app = App(page, "abzar", "ابزار IT")

    def tool(title, fields, run):
        output = ft.Text("", selectable=True, rtl=False, font_family="monospace", size=13)

        async def click(_):
            button.disabled = True
            output.value = "…"
            page.update()
            try:
                output.value = await asyncio.to_thread(run)
            except Exception as e:
                output.value = str(e)
            button.disabled = False
            page.update()

        async def copy(_):
            await ft.Clipboard().set(output.value)
            app.toast("کپی شد")

        button = ft.FilledButton("اجرا", on_click=click)
        return box(ft.Text(title, weight=ft.FontWeight.BOLD), *fields,
                   ft.Row([button, ft.TextButton("کپی نتیجه", on_click=copy)]), output)

    def field(label, value=""):
        return ft.TextField(label=label, value=value, rtl=False)

    ping_host, port_host, ports = field("میزبان"), field("میزبان"), field("پورت‌ها", "80,443,3389")
    cidr, name, server = field("IP/prefix", "192.168.1.10/24"), field("نام دامنه"), field("DNS سرور (اختیاری)")
    tools = [
        tool("Ping", [ping_host], lambda: core.ping(ping_host.value)),
        tool("بررسی پورت", [port_host, ports], lambda: core.check_ports(port_host.value, ports.value)),
        tool("محاسبه‌ی Subnet", [cidr], lambda: core.subnet(cidr.value)),
        tool("تست DNS", [name, server], lambda: core.dns(name.value, server.value)),
    ]

    def tools_view():
        return [heading("ابزار IT"), *tools]

    def add_host(_):
        label, address = ft.TextField(label="نام (مثلاً روتر دفتر)"), field("IP یا آدرس")

        def ok():
            if not label.value.strip():
                raise ValueError("نام را بنویسید")
            app.data["hosts"].append({"id": core.new_id(), "name": label.value.strip(),
                                      "address": core.clean_host(address.value)})

        app.form("میزبان ذخیره‌شده", [label, address], ok)

    def hosts_view():
        out = [heading("میزبان‌ها", "+ میزبان", add_host)]
        for h in app.data["hosts"]:
            def use(_, address=h["address"]):
                ping_host.value = port_host.value = address
                page.navigation_bar.selected_index = 0
                app.render()

            def delete(_, h=h):
                def apply():
                    app.data["hosts"].remove(h)
                    app.commit()

                app.confirm("حذف شود؟", apply)

            out.append(box(ft.Row([ft.Column([ft.Text(h["name"]), ft.Text(h["address"], rtl=False)], expand=True, spacing=0),
                                   ft.FilledButton("استفاده", on_click=use),
                                   ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=delete)])))
        return out

    app.start([(ft.Icons.BUILD, "ابزارها", tools_view), (ft.Icons.DNS, "میزبان‌ها", hosts_view)])


ft.run(main, assets_dir="assets")
