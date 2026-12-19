create table orders (
    id integer primary key,
    total_cents integer not null check (total_cents >= 0)
);

-- codes are stored upper-case; kind is one of two values; a percentage is at most 100.
create table coupons (
    code text primary key check (code = upper(code) and length(code) between 4 and 20),
    kind text not null check (kind in ('percent', 'fixed')),
    value integer not null check (value > 0 and (kind <> 'percent' or value <= 100)),
    label text not null default ''
);
