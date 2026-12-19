create table users (
    id integer primary key,
    email text not null unique,
    created_at text not null
);

create table wallets (
    user_id integer primary key references users (id),
    balance_cents integer not null check (balance_cents >= 0)
);
