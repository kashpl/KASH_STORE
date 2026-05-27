from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

import db


COLORS = {
    "red": "#c5161d",
    "red_dark": "#7f0d12",
    "red_deep": "#4f070a",
    "red_light": "#ef4444",
    "white": "#ffffff",
    "paper": "#f4f5f7",
    "surface": "#fbfbfc",
    "gray": "#dde1e7",
    "gray_soft": "#eef0f3",
    "gray_dark": "#6b7280",
    "text": "#1f2328",
    "muted": "#5f6368",
    "ink": "#111827",
}


def money(value: float) -> str:
    formatted = f"R$ {value:,.2f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def platforms_text(product: dict) -> str:
    platforms = product.get("platforms", [])
    if isinstance(platforms, str):
        return platforms
    return ", ".join(platforms)


class LojaGamesApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("KASH STORE - Games, Peças e PCs")
        self.geometry("1220x760")
        self.minsize(1040, 640)
        self.configure(bg=COLORS["paper"])

        self.products: list[dict] = []
        self.filtered_products: list[dict] = []
        self.active_category = "Todos"
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Catálogo pronto para consulta.")
        self.data_source_var = tk.StringVar(value="Banco: Aiven")

        self.category_buttons: dict[str, tk.Button] = {}

        self._configure_styles()
        self._load_initial_products()
        self._build_layout()
        self.search_var.trace_add("write", lambda *_: self._apply_filters())
        self._apply_filters()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Catalog.Treeview",
            background=COLORS["white"],
            fieldbackground=COLORS["white"],
            foreground=COLORS["text"],
            rowheight=38,
            bordercolor=COLORS["gray"],
            borderwidth=1,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Catalog.Treeview.Heading",
            background=COLORS["red_dark"],
            foreground=COLORS["white"],
            font=("Segoe UI Semibold", 10),
            padding=(10, 8),
        )
        style.map(
            "Catalog.Treeview",
            background=[("selected", COLORS["red_light"])],
            foreground=[("selected", COLORS["white"])],
        )

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_body()
        self._build_footer()

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=COLORS["red_dark"], height=146)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(2, weight=1)

        tk.Frame(header, bg=COLORS["red_light"], width=7).grid(row=0, column=0, sticky="ns")

        mark = tk.Frame(header, bg=COLORS["white"], width=82, height=82)
        mark.grid(row=0, column=1, sticky="w", padx=(24, 18), pady=28)
        mark.grid_propagate(False)
        tk.Label(
            mark,
            text="KS",
            bg=COLORS["white"],
            fg=COLORS["red_dark"],
            font=("Segoe UI Black", 27),
        ).place(relx=0.5, rely=0.47, anchor="center")
        tk.Frame(mark, bg=COLORS["red"], height=5).pack(side="bottom", fill="x")

        title_box = tk.Frame(header, bg=COLORS["red_dark"])
        title_box.grid(row=0, column=2, sticky="w", pady=22)

        tk.Label(
            title_box,
            text="KASH STORE",
            bg=COLORS["red_dark"],
            fg=COLORS["white"],
            font=("Segoe UI Black", 34),
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="Consoles, jogos, controles, upgrades, notebooks e PCs montados",
            bg=COLORS["red_dark"],
            fg="#f9d7d8",
            font=("Segoe UI Semibold", 11),
        ).pack(anchor="w")
        tk.Frame(title_box, bg=COLORS["red_light"], height=3, width=420).pack(anchor="w", pady=(12, 0))

        tag_box = tk.Frame(header, bg=COLORS["red_dark"])
        tag_box.grid(row=0, column=3, sticky="e", padx=24)
        for text in ("PlayStation", "Xbox", "PC Gamer"):
            self._tag_label(tag_box, text).pack(side="left", padx=4)

    def _tag_label(self, parent: tk.Widget, text: str) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=COLORS["red_deep"],
            fg=COLORS["white"],
            padx=12,
            pady=7,
            font=("Segoe UI Semibold", 9),
        )

    def _quick_button(self, parent: tk.Widget, text: str, query: str) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=lambda value=query: self._set_search(value),
            bg=COLORS["surface"],
            fg=COLORS["red_dark"],
            activebackground="#fbe6e7",
            activeforeground=COLORS["red_dark"],
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI Semibold", 9),
            cursor="hand2",
        )

    def _set_search(self, query: str) -> None:
        self.search_var.set(query)

    def _build_body(self) -> None:
        body = tk.Frame(self, bg=COLORS["paper"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._build_sidebar(body)
        self._build_content(body)

    def _build_sidebar(self, parent: tk.Widget) -> None:
        sidebar = tk.Frame(parent, bg=COLORS["white"], width=270, highlightbackground=COLORS["gray"], highlightthickness=1)
        sidebar.grid(row=0, column=0, sticky="nsw", padx=(16, 8), pady=16)
        sidebar.grid_propagate(False)

        tk.Frame(sidebar, bg=COLORS["red"], height=5).pack(fill="x")
        tk.Label(
            sidebar,
            text="Categorias da loja",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 16),
        ).pack(anchor="w", padx=18, pady=(18, 2))
        tk.Label(
            sidebar,
            text="linhas e famílias do catálogo",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=18, pady=(0, 12))

        categories = ["Todos"] + self._category_names()
        for category in categories:
            button = tk.Button(
                sidebar,
                text=self._category_label(category),
                anchor="w",
                command=lambda value=category: self._set_category(value),
                bg=COLORS["white"],
                fg=COLORS["text"],
                activebackground="#fbe6e7",
                activeforeground=COLORS["red"],
                relief="flat",
                padx=13,
                pady=7,
                font=("Segoe UI", 10),
                cursor="hand2",
            )
            button.pack(fill="x", padx=14, pady=1)
            self.category_buttons[category] = button

        tk.Frame(sidebar, bg=COLORS["gray"], height=1).pack(fill="x", padx=18, pady=12)

        tk.Label(
            sidebar,
            text="Destaques",
            bg=COLORS["white"],
            fg=COLORS["red"],
            font=("Segoe UI Black", 11),
        ).pack(anchor="w", padx=18)
        for text in ("PlayStation e Xbox", "Controles originais", "SSDs e PCs gamer"):
            tk.Label(
                sidebar,
                text=text,
                bg=COLORS["surface"],
                fg=COLORS["text"],
                font=("Segoe UI Semibold", 9),
                padx=10,
                pady=5,
            ).pack(anchor="w", fill="x", padx=18, pady=(6, 0))
        tk.Label(
            sidebar,
            text="KASH STORE",
            bg=COLORS["white"],
            fg=COLORS["red_dark"],
            font=("Segoe UI Black", 10),
            wraplength=190,
            justify="left",
        ).pack(anchor="w", padx=18, pady=(14, 0))

    def _build_content(self, parent: tk.Widget) -> None:
        content = tk.Frame(parent, bg=COLORS["paper"])
        content.grid(row=0, column=1, sticky="nsew", padx=(0, 16), pady=16)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)

        self._build_filters(content)
        self._build_catalog_area(content)

    def _build_filters(self, parent: tk.Widget) -> None:
        filters = tk.Frame(parent, bg=COLORS["white"], highlightbackground=COLORS["gray"], highlightthickness=1)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        filters.grid_columnconfigure(2, weight=1)
        tk.Frame(filters, bg=COLORS["red"], width=5).grid(row=0, column=0, rowspan=2, sticky="nsw")

        tk.Label(
            filters,
            text="Busca rápida",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 12),
        ).grid(row=0, column=1, sticky="w", padx=(16, 10), pady=(12, 2))
        tk.Label(
            filters,
            text="SKU, console, jogo, controle, SSD...",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
        ).grid(row=1, column=1, sticky="w", padx=(16, 10), pady=(0, 12))

        entry = tk.Entry(
            filters,
            textvariable=self.search_var,
            bg=COLORS["gray_soft"],
            fg=COLORS["text"],
            insertbackground=COLORS["red"],
            relief="flat",
            font=("Segoe UI", 11),
        )
        entry.grid(row=0, column=2, sticky="ew", padx=(0, 16), pady=(12, 2), ipady=8)

        chips = tk.Frame(filters, bg=COLORS["white"])
        chips.grid(row=1, column=2, sticky="w", padx=(0, 16), pady=(0, 10))
        for label, value in (
            ("PlayStation 5", "playstation 5"),
            ("Xbox Series", "xbox series"),
            ("Controle", "controle"),
            ("SSD NVMe", "ssd nvme"),
            ("FIFA 26", "fifa 26"),
        ):
            self._quick_button(chips, label, value).pack(side="left", padx=(0, 6))

    def _build_catalog_area(self, parent: tk.Widget) -> None:
        area = tk.Frame(parent, bg=COLORS["paper"])
        area.grid(row=1, column=0, sticky="nsew")
        area.grid_columnconfigure(0, weight=1)
        area.grid_columnconfigure(1, weight=0)
        area.grid_rowconfigure(0, weight=1)

        table_wrap = tk.Frame(area, bg=COLORS["white"], highlightbackground=COLORS["gray"], highlightthickness=1)
        table_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        table_wrap.grid_columnconfigure(0, weight=1)
        table_wrap.grid_rowconfigure(1, weight=1)

        table_head = tk.Frame(table_wrap, bg=COLORS["white"])
        table_head.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Frame(table_head, bg=COLORS["red"], width=5).pack(side="left", fill="y")
        tk.Label(
            table_head,
            text="Vitrine de produtos",
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=("Segoe UI Semibold", 13),
            padx=14,
            pady=12,
        ).pack(side="left")

        columns = ("name", "platforms", "price", "stock")
        self.tree = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings",
            style="Catalog.Treeview",
            selectmode="browse",
        )
        headings = {
            "name": ("Produto", 300),
            "platforms": ("Linha", 140),
            "price": ("Preço", 100),
            "stock": ("Qtd", 56),
        }
        for column, (heading, width) in headings.items():
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=52, anchor="w", stretch=column == "name")
        self.tree.column("price", anchor="e")
        self.tree.column("stock", anchor="center")

        scrollbar = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._show_selected_product)

        self._build_details(area)

    def _build_details(self, parent: tk.Widget) -> None:
        details = tk.Frame(parent, bg=COLORS["white"], width=334, highlightbackground=COLORS["gray"], highlightthickness=1)
        details.grid(row=0, column=1, sticky="ns")
        details.grid_propagate(False)

        tk.Frame(details, bg=COLORS["red_dark"], height=6).pack(fill="x")
        tk.Label(
            details,
            text="Produto selecionado",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 15),
        ).pack(anchor="w", padx=18, pady=(18, 12))

        self.detail_name = tk.Label(
            details,
            text="Selecione um produto",
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=("Segoe UI Semibold", 15),
            wraplength=292,
            justify="left",
        )
        self.detail_name.pack(anchor="w", padx=18)

        self.detail_price = tk.Label(
            details,
            text="",
            bg=COLORS["white"],
            fg=COLORS["red"],
            font=("Segoe UI Black", 19),
            justify="left",
        )
        self.detail_price.pack(anchor="w", padx=18, pady=(8, 0))

        self.product_visual = tk.Canvas(
            details,
            width=292,
            height=98,
            bg=COLORS["surface"],
            highlightthickness=0,
        )
        self.product_visual.pack(anchor="w", padx=18, pady=(12, 0))

        self.detail_meta = tk.Label(
            details,
            text="",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 10),
            wraplength=292,
            justify="left",
        )
        self.detail_meta.pack(anchor="w", padx=18, pady=(8, 0))

        tk.Frame(details, bg=COLORS["gray"], height=1).pack(fill="x", padx=18, pady=16)

        self.detail_description = tk.Label(
            details,
            text="Use a busca ou clique em uma categoria para navegar pelo catálogo.",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI", 10),
            wraplength=292,
            justify="left",
        )
        self.detail_description.pack(anchor="w", padx=18)

        self.detail_specs = tk.Label(
            details,
            text="",
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
            wraplength=292,
            justify="left",
        )
        self.detail_specs.pack(anchor="w", padx=18, pady=(14, 0))

        tk.Label(
            details,
            text="KASH STORE | pronta entrega conforme estoque",
            bg=COLORS["surface"],
            fg=COLORS["red_dark"],
            font=("Segoe UI Semibold", 9),
            padx=10,
            pady=9,
        ).pack(side="bottom", fill="x", padx=18, pady=18)

    def _build_footer(self) -> None:
        footer = tk.Frame(self, bg=COLORS["white"], height=36, highlightbackground=COLORS["gray"], highlightthickness=1)
        footer.grid(row=2, column=0, sticky="ew")
        footer.grid_propagate(False)
        tk.Label(
            footer,
            textvariable=self.status_var,
            bg=COLORS["white"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
        ).pack(side="left", padx=16)
        tk.Label(
            footer,
            textvariable=self.data_source_var,
            bg=COLORS["white"],
            fg=COLORS["red_dark"],
            font=("Segoe UI Semibold", 9),
        ).pack(side="right", padx=16)

    def _category_names(self) -> list[str]:
        names: list[str] = []
        for product in self.products:
            category = str(product.get("category", "")).strip()
            if category and category not in names:
                names.append(category)
        return names

    def _set_category(self, category: str) -> None:
        self.active_category = category
        self._apply_filters()

    def _category_label(self, category: str) -> str:
        if not self.products:
            return category
        if category == "Todos":
            count = len(self.products)
        else:
            count = sum(1 for product in self.products if product.get("category") == category)
        return f"{category}  ({count})"

    def _apply_filters(self) -> None:
        query = self.search_var.get().strip().lower()
        filtered = []
        for product in self.products:
            haystack = " ".join(
                [
                    product.get("sku", ""),
                    product.get("name", ""),
                    product.get("category", ""),
                    product.get("brand", ""),
                    product.get("generation", ""),
                    platforms_text(product),
                    product.get("description", ""),
                ]
            ).lower()
            matches_query = not query or query in haystack
            matches_category = self.active_category == "Todos" or product.get("category") == self.active_category
            if matches_query and matches_category:
                filtered.append(product)
        self.filtered_products = filtered
        self._paint_category_buttons()
        self._refresh_tree()
        self._refresh_status()

    def _paint_category_buttons(self) -> None:
        for category, button in self.category_buttons.items():
            button.configure(text=self._category_label(category))
            if category == self.active_category:
                button.configure(bg=COLORS["red"], fg=COLORS["white"], font=("Segoe UI Semibold", 10))
            else:
                button.configure(bg=COLORS["white"], fg=COLORS["text"], font=("Segoe UI", 10))

    def _refresh_tree(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        for index, product in enumerate(self.filtered_products):
            tag = "even" if index % 2 == 0 else "odd"
            self.tree.insert(
                "",
                "end",
                iid=product["sku"],
                values=(
                    product["name"],
                    platforms_text(product),
                    money(float(product["price"])),
                    product["stock"],
                ),
                tags=(tag,),
            )
        self.tree.tag_configure("even", background=COLORS["white"])
        self.tree.tag_configure("odd", background="#fbfbfc")

        if self.filtered_products:
            first = self.filtered_products[0]["sku"]
            self.tree.selection_set(first)
            self.tree.focus(first)
            self._render_details(self.filtered_products[0])
        else:
            self._clear_details()

    def _refresh_status(self) -> None:
        total_products = len(self.filtered_products)
        self.status_var.set(f"KASH STORE | {total_products} produtos exibidos")

    def _show_selected_product(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        sku = selected[0]
        product = next((item for item in self.products if item["sku"] == sku), None)
        if product:
            self._render_details(product)

    def _render_details(self, product: dict) -> None:
        self.detail_name.configure(text=product["name"])
        self.detail_price.configure(text=money(float(product["price"])))
        self._draw_product_visual(product)
        self.detail_meta.configure(
            text=(
                f"SKU: {product['sku']}\n"
                f"{product['category']} | {product['brand']}\n"
                f"Linha: {platforms_text(product)} | {product['generation']}\n"
                f"Estoque: {product['stock']} | {product['condition']}"
            )
        )
        self.detail_description.configure(text=product.get("description", ""))

        if "specs_text" in product:
            specs_text = product.get("specs_text", "")
        else:
            specs = product.get("specs", {})
            specs_text = " | ".join(f"{key}: {value}" for key, value in specs.items())
        self.detail_specs.configure(text=specs_text)

    def _clear_details(self) -> None:
        self.detail_name.configure(text="Nenhum produto encontrado")
        self.detail_price.configure(text="")
        self.detail_meta.configure(text="")
        self.detail_description.configure(text="Tente outra busca ou selecione outra categoria.")
        self.detail_specs.configure(text="")
        self.product_visual.delete("all")

    def _draw_product_visual(self, product: dict) -> None:
        canvas = self.product_visual
        canvas.delete("all")
        category = product.get("category", "")
        brand = product.get("brand", "")
        line = platforms_text(product) or product.get("generation", "")

        canvas.create_rectangle(0, 0, 292, 98, fill=COLORS["surface"], outline="")
        canvas.create_rectangle(0, 0, 7, 98, fill=COLORS["red"], outline="")
        canvas.create_text(22, 18, text=category.upper(), anchor="w", fill=COLORS["red_dark"], font=("Segoe UI Black", 9))
        canvas.create_text(22, 40, text=brand, anchor="w", fill=COLORS["ink"], font=("Segoe UI Semibold", 16))
        canvas.create_text(22, 66, text=line[:36], anchor="w", fill=COLORS["muted"], font=("Segoe UI", 9))

        if category == "Consoles":
            canvas.create_rectangle(190, 28, 260, 70, fill=COLORS["red_dark"], outline="")
            canvas.create_rectangle(206, 38, 244, 60, fill=COLORS["white"], outline="")
            canvas.create_oval(172, 58, 188, 74, fill=COLORS["red"], outline="")
            canvas.create_oval(264, 58, 280, 74, fill=COLORS["red"], outline="")
            canvas.create_line(188, 66, 264, 66, fill=COLORS["red"], width=5)
        elif "Jogos" in category:
            canvas.create_rectangle(204, 18, 260, 78, fill=COLORS["red_dark"], outline="")
            canvas.create_rectangle(212, 26, 252, 70, fill=COLORS["white"], outline="")
            canvas.create_rectangle(218, 32, 246, 40, fill=COLORS["red"], outline="")
        elif category in {"Armazenamento", "Memória RAM", "Placas de vídeo", "Placas-mãe", "Processadores"}:
            canvas.create_rectangle(188, 28, 268, 66, fill=COLORS["red_dark"], outline="")
            for x in range(198, 256, 14):
                canvas.create_rectangle(x, 68, x + 7, 78, fill=COLORS["red"], outline="")
            canvas.create_rectangle(206, 38, 250, 52, fill=COLORS["white"], outline="")
        else:
            canvas.create_rectangle(190, 30, 264, 72, fill=COLORS["red_dark"], outline="")
            canvas.create_rectangle(200, 38, 254, 62, fill=COLORS["white"], outline="")
            canvas.create_rectangle(212, 74, 244, 80, fill=COLORS["red"], outline="")

    def _load_initial_products(self) -> None:
        try:
            url = db.database_url()
            if not url:
                self.products = []
                self.data_source_var.set("Banco: Aiven não configurado")
                messagebox.showerror(
                    "KASH STORE - Aiven",
                    "Credenciais DB_* não encontradas no arquivo .env.\n\n"
                    "O catálogo não será carregado em modo local. Configure a conexão da Aiven.",
                )
                return

            self.products = db.fetch_products(url)
            self.data_source_var.set("Banco: Aiven online")
        except Exception as exc:
            self.products = []
            self.data_source_var.set("Banco: Aiven indisponível")
            messagebox.showerror(
                "KASH STORE - Aiven",
                "Não foi possível carregar os produtos da Aiven.\n\n"
                f"Detalhe técnico: {exc}",
            )


def main() -> int:
    app = LojaGamesApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
