from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

import db


COLORS = {
    "red": "#c5161d",
    "red_dark": "#7f0d12",
    "white": "#ffffff",
    "paper": "#f4f5f7",
    "gray": "#dde1e7",
    "text": "#1f2328",
    "muted": "#5f6368",
}


def parse_price(value: str) -> float:
    normalized = value.strip().replace(".", "").replace(",", ".")
    return float(normalized or 0)


def specs_to_lines(specs_text: str) -> str:
    if not specs_text:
        return ""
    return "\n".join(part.strip() for part in specs_text.split("|") if part.strip())


class AdminApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("KASH STORE - Administração")
        self.geometry("1160x720")
        self.minsize(980, 620)
        self.configure(bg=COLORS["paper"])

        self.products: list[dict] = []
        self.lookups: dict[str, list[str]] = {"categories": [], "brands": [], "platforms": []}
        self.vars = {
            "sku": tk.StringVar(),
            "name": tk.StringVar(),
            "category": tk.StringVar(),
            "brand": tk.StringVar(),
            "generation": tk.StringVar(),
            "price": tk.StringVar(),
            "stock": tk.StringVar(),
            "condition": tk.StringVar(value="novo"),
            "status": tk.StringVar(value="ativo"),
            "platforms": tk.StringVar(),
        }

        self._configure_styles()
        self._build_layout()
        self._load()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Admin.Treeview", rowheight=32, font=("Segoe UI", 10))
        style.configure(
            "Admin.Treeview.Heading",
            background=COLORS["red_dark"],
            foreground=COLORS["white"],
            font=("Segoe UI Semibold", 10),
        )
        style.map("Admin.Treeview", background=[("selected", "#ef4444")], foreground=[("selected", COLORS["white"])])

    def _build_layout(self) -> None:
        header = tk.Frame(self, bg=COLORS["red_dark"], height=86)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="KASH STORE ADMIN",
            bg=COLORS["red_dark"],
            fg=COLORS["white"],
            font=("Segoe UI Black", 24),
        ).pack(side="left", padx=22)
        tk.Label(
            header,
            text="Cadastro e edição direto no banco Aiven",
            bg=COLORS["red_dark"],
            fg="#f9d7d8",
            font=("Segoe UI Semibold", 10),
        ).pack(side="left", padx=8, pady=(10, 0))

        body = tk.Frame(self, bg=COLORS["paper"])
        body.pack(fill="both", expand=True, padx=16, pady=16)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0)
        body.grid_rowconfigure(0, weight=1)

        self._build_table(body)
        self._build_form(body)

    def _build_table(self, parent: tk.Widget) -> None:
        table_box = tk.Frame(parent, bg=COLORS["white"], highlightbackground=COLORS["gray"], highlightthickness=1)
        table_box.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        table_box.grid_columnconfigure(0, weight=1)
        table_box.grid_rowconfigure(1, weight=1)

        top = tk.Frame(table_box, bg=COLORS["white"])
        top.grid(row=0, column=0, sticky="ew")
        tk.Label(
            top,
            text="Produtos cadastrados",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 14),
        ).pack(side="left", padx=14, pady=12)
        tk.Button(top, text="Recarregar", command=self._load, bg=COLORS["red"], fg=COLORS["white"], relief="flat").pack(
            side="right", padx=14
        )

        columns = ("sku", "name", "category", "stock", "status")
        self.tree = ttk.Treeview(table_box, columns=columns, show="headings", style="Admin.Treeview", selectmode="browse")
        headings = {
            "sku": ("SKU", 160),
            "name": ("Produto", 260),
            "category": ("Categoria", 130),
            "stock": ("Qtd", 58),
            "status": ("Status", 78),
        }
        for column, (label, width) in headings.items():
            self.tree.heading(column, text=label)
            self.tree.column(column, width=width, anchor="w", stretch=column == "name")
        self.tree.column("stock", anchor="center")
        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _build_form(self, parent: tk.Widget) -> None:
        form = tk.Frame(parent, bg=COLORS["white"], width=380, highlightbackground=COLORS["gray"], highlightthickness=1)
        form.grid(row=0, column=1, sticky="ns")
        form.grid_propagate(False)

        tk.Frame(form, bg=COLORS["red"], height=5).pack(fill="x")
        tk.Label(
            form,
            text="Produto",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI Semibold", 15),
        ).pack(anchor="w", padx=16, pady=(14, 8))

        self.fields = tk.Frame(form, bg=COLORS["white"])
        self.fields.pack(fill="x", padx=16)

        self._entry("SKU", "sku")
        self._entry("Nome", "name")
        self.category_combo = self._combo("Categoria", "category")
        self.brand_combo = self._combo("Marca", "brand")
        self._entry("Geração/linha", "generation")
        self._entry("Preço", "price")
        self._entry("Estoque", "stock")
        self._combo("Condição", "condition", ["novo", "seminovo revisado", "usado"])
        self._combo("Status", "status", ["ativo", "inativo"])
        self.platform_combo = self._entry("Linhas/plataformas", "platforms")

        tk.Label(self.fields, text="Descrição", bg=COLORS["white"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(
            anchor="w", pady=(8, 2)
        )
        self.description = tk.Text(self.fields, height=4, wrap="word", font=("Segoe UI", 9), relief="solid", borderwidth=1)
        self.description.pack(fill="x")

        tk.Label(self.fields, text="Especificações", bg=COLORS["white"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(
            anchor="w", pady=(8, 2)
        )
        self.specs = tk.Text(self.fields, height=5, wrap="word", font=("Segoe UI", 9), relief="solid", borderwidth=1)
        self.specs.pack(fill="x")

        buttons = tk.Frame(form, bg=COLORS["white"])
        buttons.pack(side="bottom", fill="x", padx=16, pady=16)
        tk.Button(buttons, text="Novo", command=self._clear_form, bg="#eef0f3", relief="flat", padx=12, pady=7).pack(
            side="left"
        )
        tk.Button(buttons, text="Excluir", command=self._delete, bg="#f3d8d9", fg=COLORS["red_dark"], relief="flat", padx=12, pady=7).pack(
            side="left", padx=6
        )
        tk.Button(buttons, text="Salvar", command=self._save, bg=COLORS["red"], fg=COLORS["white"], relief="flat", padx=14, pady=7).pack(
            side="right"
        )

    def _entry(self, label: str, key: str) -> tk.Entry:
        tk.Label(self.fields, text=label, bg=COLORS["white"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(
            anchor="w", pady=(7, 2)
        )
        entry = tk.Entry(self.fields, textvariable=self.vars[key], font=("Segoe UI", 10), relief="solid", borderwidth=1)
        entry.pack(fill="x")
        return entry

    def _combo(self, label: str, key: str, values: list[str] | None = None) -> ttk.Combobox:
        tk.Label(self.fields, text=label, bg=COLORS["white"], fg=COLORS["muted"], font=("Segoe UI", 9)).pack(
            anchor="w", pady=(7, 2)
        )
        combo = ttk.Combobox(self.fields, textvariable=self.vars[key], values=values or [], font=("Segoe UI", 10))
        combo.pack(fill="x")
        return combo

    def _load(self) -> None:
        try:
            self.lookups = db.fetch_lookup_values()
            self.products = db.fetch_products(include_inactive=True)
        except Exception as exc:
            messagebox.showerror("Aiven", f"Não foi possível carregar o banco.\n\n{exc}")
            return

        self.category_combo.configure(values=self.lookups["categories"])
        self.brand_combo.configure(values=self.lookups["brands"])
        for row in self.tree.get_children():
            self.tree.delete(row)
        for product in self.products:
            self.tree.insert(
                "",
                "end",
                iid=product["sku"],
                values=(product["sku"], product["name"], product["category"], product["stock"], product["status"]),
            )

    def _on_select(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        product = next((item for item in self.products if item["sku"] == selected[0]), None)
        if not product:
            return
        for key in self.vars:
            if key == "platforms":
                self.vars[key].set(", ".join(product.get("platforms", [])))
            elif key == "condition":
                self.vars[key].set(product.get("condition", "novo"))
            else:
                self.vars[key].set(str(product.get(key, "")))
        self.vars["price"].set(str(product.get("price", "")).replace(".", ","))
        self.description.delete("1.0", "end")
        self.description.insert("1.0", product.get("description", ""))
        self.specs.delete("1.0", "end")
        self.specs.insert("1.0", specs_to_lines(product.get("specs_text", "")))

    def _clear_form(self) -> None:
        self.tree.selection_remove(self.tree.selection())
        for key, var in self.vars.items():
            var.set("ativo" if key == "status" else "novo" if key == "condition" else "")
        self.description.delete("1.0", "end")
        self.specs.delete("1.0", "end")

    def _save(self) -> None:
        try:
            product = {
                "sku": self.vars["sku"].get(),
                "name": self.vars["name"].get(),
                "category": self.vars["category"].get(),
                "brand": self.vars["brand"].get(),
                "generation": self.vars["generation"].get(),
                "price": parse_price(self.vars["price"].get()),
                "stock": int(self.vars["stock"].get() or 0),
                "condition": self.vars["condition"].get(),
                "status": self.vars["status"].get(),
                "platforms": self.vars["platforms"].get(),
                "description": self.description.get("1.0", "end").strip(),
                "specs": self.specs.get("1.0", "end").strip(),
            }
            db.save_product(product)
        except Exception as exc:
            messagebox.showerror("Salvar produto", str(exc))
            return
        messagebox.showinfo("Salvar produto", "Produto salvo na Aiven.")
        self._load()

    def _delete(self) -> None:
        sku = self.vars["sku"].get().strip()
        if not sku:
            return
        if not messagebox.askyesno("Excluir produto", f"Excluir o produto {sku}?"):
            return
        try:
            db.delete_product(sku)
        except Exception as exc:
            messagebox.showerror("Excluir produto", str(exc))
            return
        self._clear_form()
        self._load()


def main() -> int:
    app = AdminApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
