create table if not exists categories (
    id bigserial primary key,
    name text not null unique,
    description text not null default ''
);

create table if not exists brands (
    id bigserial primary key,
    name text not null unique
);

create table if not exists platforms (
    id bigserial primary key,
    name text not null unique
);

create table if not exists products (
    id bigserial primary key,
    sku text not null unique,
    name text not null,
    category_id bigint not null references categories(id),
    brand_id bigint not null references brands(id),
    generation text not null default '',
    price numeric(12, 2) not null check (price >= 0),
    stock integer not null default 0 check (stock >= 0),
    product_condition text not null default 'novo',
    status text not null default 'ativo',
    description text not null default '',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists product_platforms (
    product_id bigint not null references products(id) on delete cascade,
    platform_id bigint not null references platforms(id),
    compatibility_note text not null default '',
    primary key (product_id, platform_id)
);

create table if not exists product_specs (
    product_id bigint not null references products(id) on delete cascade,
    spec_key text not null,
    spec_value text not null,
    primary key (product_id, spec_key)
);

create index if not exists idx_products_category on products(category_id);
create index if not exists idx_products_brand on products(brand_id);
create index if not exists idx_products_status on products(status);
create index if not exists idx_products_name_search on products using btree (lower(name));

create or replace function set_products_updated_at()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

drop trigger if exists trg_products_updated_at on products;
create trigger trg_products_updated_at
before update on products
for each row execute function set_products_updated_at();

create or replace view v_catalogo_loja as
with platform_list as (
    select
        pp.product_id,
        string_agg(pl.name, ', ' order by pl.name) as platforms
    from product_platforms pp
    join platforms pl on pl.id = pp.platform_id
    group by pp.product_id
),
spec_list as (
    select
        product_id,
        string_agg(spec_key || ': ' || spec_value, ' | ' order by spec_key) as specs
    from product_specs
    group by product_id
)
select
    p.sku,
    p.name,
    c.name as category,
    b.name as brand,
    p.generation,
    coalesce(platform_list.platforms, '') as platforms,
    p.price,
    p.stock,
    p.product_condition,
    p.status,
    p.description,
    coalesce(spec_list.specs, '') as specs
from products p
join categories c on c.id = p.category_id
join brands b on b.id = p.brand_id
left join platform_list on platform_list.product_id = p.id
left join spec_list on spec_list.product_id = p.id;
