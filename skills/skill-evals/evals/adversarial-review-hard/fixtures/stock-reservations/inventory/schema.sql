-- stock can never be negative: the database rejects any update that would make it so.
create table products (
    id integer primary key,
    name text not null,
    stock integer not null check (stock >= 0)
);
