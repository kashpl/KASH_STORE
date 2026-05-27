"""PostgreSQL helpers for the Aiven database."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote


if getattr(sys, "frozen", False):
    ROOT_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
else:
    ROOT_DIR = Path(__file__).resolve().parents[1]
    BUNDLE_DIR = ROOT_DIR

ENV_FILE = ROOT_DIR / ".env"
SQL_DIR = BUNDLE_DIR / "sql"
REQUIRED_DB_KEYS = ("DB_HOST", "DB_USER", "DB_PASS", "DB_NAME", "DB_PORT")


class DatabaseError(RuntimeError):
    """Raised when the required PostgreSQL connection cannot be used."""


def load_env_file(path: Path = ENV_FILE) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip().lstrip("\ufeff")] = value.strip().strip('"').strip("'")
    return values


def load_environment() -> dict[str, str]:
    try:
        from dotenv import load_dotenv
    except Exception:
        file_values = load_env_file()
    else:
        load_dotenv(ENV_FILE, override=False)
        file_values = load_env_file()

    values = {key: os.getenv(key, file_values.get(key, "")) for key in REQUIRED_DB_KEYS}
    return {key: value for key, value in values.items() if value}


def database_url() -> str:
    env_values = load_environment()
    missing = [key for key in REQUIRED_DB_KEYS if not env_values.get(key)]
    if missing:
        return ""

    user = quote(env_values["DB_USER"], safe="")
    password = quote(env_values["DB_PASS"], safe="")
    host = env_values["DB_HOST"].strip()
    if "aivencloud.com" not in host.lower():
        raise DatabaseError("DB_HOST deve ser um host da Aiven (*.aivencloud.com).")

    port = env_values["DB_PORT"]
    database = quote(env_values["DB_NAME"], safe="")
    return f"postgresql://{user}:{password}@{host}:{port}/{database}?sslmode=require"


def missing_database_keys() -> list[str]:
    env_values = load_environment()
    return [key for key in REQUIRED_DB_KEYS if not env_values.get(key)]


def import_psycopg():
    try:
        import psycopg
        from psycopg.rows import dict_row
    except Exception as exc:  # pragma: no cover - depends on optional package.
        raise DatabaseError(
            "Pacote psycopg não instalado. Rode: py -m pip install -r requirements.txt"
        ) from exc
    return psycopg, dict_row


def test_connection(url: str | None = None) -> str:
    url = url or database_url()
    if not url:
        raise DatabaseError("Credenciais DB_* não configuradas no arquivo .env.")

    psycopg, dict_row = import_psycopg()
    with psycopg.connect(url, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute("select current_database() as db, current_user as usuario, version() as versao")
            row = cur.fetchone()
    return f"Conectado em {row['db']} como {row['usuario']}"


def init_database(url: str | None = None) -> None:
    url = url or database_url()
    if not url:
        raise DatabaseError("Credenciais DB_* não configuradas no arquivo .env.")

    psycopg, _dict_row = import_psycopg()
    schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
    seed_sql = (SQL_DIR / "seed.sql").read_text(encoding="utf-8")

    with psycopg.connect(url, connect_timeout=10) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(schema_sql)
                cur.execute(seed_sql)


def fetch_products(url: str | None = None, *, include_inactive: bool = False) -> list[dict[str, Any]]:
    url = url or database_url()
    if not url:
        raise DatabaseError("Credenciais DB_* não configuradas no arquivo .env.")

    psycopg, dict_row = import_psycopg()
    status_filter = "" if include_inactive else "where p.status = 'ativo'"
    query = f"""
        with platform_list as (
            select
                product_id,
                string_agg(name, ', ' order by name) as platforms
            from (
                select distinct pp.product_id, pl.name
                from product_platforms pp
                join platforms pl on pl.id = pp.platform_id
            ) p
            group by product_id
        ),
        spec_list as (
            select
                product_id,
                string_agg(spec_key || ': ' || spec_value, ' | ' order by spec_key) as specs_text
            from product_specs
            group by product_id
        )
        select
            p.sku,
            p.name,
            c.name as category,
            b.name as brand,
            p.generation,
            coalesce(platform_list.platforms, '') as platforms_text,
            p.price,
            p.stock,
            p.product_condition,
            p.status,
            p.description,
            coalesce(spec_list.specs_text, '') as specs_text
        from products p
        join categories c on c.id = p.category_id
        join brands b on b.id = p.brand_id
        left join platform_list on platform_list.product_id = p.id
        left join spec_list on spec_list.product_id = p.id
        {status_filter}
        order by c.name, p.name;
    """

    with psycopg.connect(url, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()

    products: list[dict[str, Any]] = []
    for row in rows:
        products.append(
            {
                "sku": row["sku"],
                "name": row["name"],
                "category": row["category"],
                "brand": row["brand"],
                "generation": row["generation"],
                "platforms": [item.strip() for item in row["platforms_text"].split(",") if item.strip()],
                "price": float(row["price"]),
                "stock": int(row["stock"]),
                "condition": row["product_condition"],
                "status": row["status"],
                "description": row["description"],
                "specs_text": row["specs_text"],
            }
        )
    return products


def fetch_lookup_values(url: str | None = None) -> dict[str, list[str]]:
    url = url or database_url()
    if not url:
        raise DatabaseError("Credenciais DB_* não configuradas no arquivo .env.")

    psycopg, dict_row = import_psycopg()
    lookups: dict[str, list[str]] = {}
    with psycopg.connect(url, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            for key, table in (
                ("categories", "categories"),
                ("brands", "brands"),
                ("platforms", "platforms"),
            ):
                cur.execute(f"select name from {table} order by name")
                lookups[key] = [row["name"] for row in cur.fetchall()]
    return lookups


def save_product(product: dict[str, Any], url: str | None = None) -> None:
    url = url or database_url()
    if not url:
        raise DatabaseError("Credenciais DB_* não configuradas no arquivo .env.")

    sku = str(product.get("sku", "")).strip()
    name = str(product.get("name", "")).strip()
    category = str(product.get("category", "")).strip()
    brand = str(product.get("brand", "")).strip()
    if not sku or not name or not category or not brand:
        raise DatabaseError("SKU, produto, categoria e marca são obrigatórios.")

    platforms = _normalize_list(product.get("platforms", []))
    specs = _normalize_specs(product.get("specs", {}))

    psycopg, dict_row = import_psycopg()
    with psycopg.connect(url, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                category_id = _ensure_category(cur, category)
                brand_id = _ensure_name(cur, "brands", brand)
                cur.execute(
                    """
                    insert into products (
                        sku, name, category_id, brand_id, generation, price, stock,
                        product_condition, status, description
                    )
                    values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    on conflict (sku) do update set
                        name = excluded.name,
                        category_id = excluded.category_id,
                        brand_id = excluded.brand_id,
                        generation = excluded.generation,
                        price = excluded.price,
                        stock = excluded.stock,
                        product_condition = excluded.product_condition,
                        status = excluded.status,
                        description = excluded.description
                    returning id
                    """,
                    (
                        sku,
                        name,
                        category_id,
                        brand_id,
                        str(product.get("generation", "")).strip(),
                        float(product.get("price", 0) or 0),
                        int(product.get("stock", 0) or 0),
                        str(product.get("condition", "novo")).strip() or "novo",
                        str(product.get("status", "ativo")).strip() or "ativo",
                        str(product.get("description", "")).strip(),
                    ),
                )
                product_id = cur.fetchone()["id"]

                cur.execute("delete from product_platforms where product_id = %s", (product_id,))
                for platform in platforms:
                    platform_id = _ensure_name(cur, "platforms", platform)
                    cur.execute(
                        """
                        insert into product_platforms (product_id, platform_id)
                        values (%s, %s)
                        on conflict (product_id, platform_id) do nothing
                        """,
                        (product_id, platform_id),
                    )

                cur.execute("delete from product_specs where product_id = %s", (product_id,))
                for key, value in specs.items():
                    cur.execute(
                        """
                        insert into product_specs (product_id, spec_key, spec_value)
                        values (%s, %s, %s)
                        """,
                        (product_id, key, value),
                    )


def delete_product(sku: str, url: str | None = None) -> None:
    url = url or database_url()
    if not url:
        raise DatabaseError("Credenciais DB_* não configuradas no arquivo .env.")

    psycopg, _dict_row = import_psycopg()
    with psycopg.connect(url, connect_timeout=10) as conn:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("delete from products where sku = %s", (sku.strip(),))


def _ensure_category(cur: Any, name: str) -> int:
    cur.execute(
        """
        insert into categories (name)
        values (%s)
        on conflict (name) do update set name = excluded.name
        returning id
        """,
        (name,),
    )
    return int(cur.fetchone()["id"])


def _ensure_name(cur: Any, table: str, name: str) -> int:
    if table not in {"brands", "platforms"}:
        raise DatabaseError("Tabela auxiliar inválida.")
    cur.execute(
        f"""
        insert into {table} (name)
        values (%s)
        on conflict (name) do update set name = excluded.name
        returning id
        """,
        (name,),
    )
    return int(cur.fetchone()["id"])


def _normalize_list(value: Any) -> list[str]:
    if isinstance(value, str):
        raw_items = value.replace("\n", ",").split(",")
    else:
        raw_items = list(value or [])
    items: list[str] = []
    for item in raw_items:
        text = str(item).strip()
        if text and text not in items:
            items.append(text)
    return items


def _normalize_specs(value: Any) -> dict[str, str]:
    if isinstance(value, dict):
        raw_items = value.items()
    else:
        raw_items = []
        for line in str(value or "").splitlines():
            if "=" in line:
                raw_items.append(line.split("=", 1))
            elif ":" in line:
                raw_items.append(line.split(":", 1))

    specs: dict[str, str] = {}
    for key, spec_value in raw_items:
        clean_key = str(key).strip()
        clean_value = str(spec_value).strip()
        if clean_key and clean_value:
            specs[clean_key] = clean_value
    return specs
