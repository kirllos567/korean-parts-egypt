-- 13 (Site B): email the shop when a customer places an order.
-- The database calls the Google script in email/order-email.gs. The link is NOT in this file, because the repository is public. After this file, run:
--   select connect_order_email('https://script.google.com/macros/s/.../exec');
-- It makes a random key and gives it to the script. Nobody sees or types the key.
-- Run once in Supabase > SQL Editor after 01-12. Safe to run again. Nothing is deleted.
create extension if not exists pg_net;
begin;
create table if not exists order_email (id int primary key default 1 check (id = 1), url text not null check (url like 'https://script.google.com/%'), secret text not null check (length(secret) >= 40));
alter table order_email enable row level security;               -- no policy = nobody on the website can read it
revoke all on order_email from public, anon, authenticated;

create or replace function connect_order_email(p_url text) returns text language plpgsql security definer set search_path = public as $$
declare k text;
begin
  insert into order_email (id, url, secret) values (1, p_url, gen_random_uuid()::text || gen_random_uuid()::text)
    on conflict (id) do update set url = excluded.url returning secret into k;     -- a new link keeps the same key
  perform net.http_post(url := p_url, timeout_milliseconds := 20000, body := jsonb_build_object('secret', k, 'pair', true));
  return 'connected';
end $$;
revoke all on function connect_order_email(text) from public, anon, authenticated;

-- Sends one order. Can also be run by hand in the SQL Editor: select send_order_email(id) from orders where number = '3';
create or replace function send_order_email(p_order int) returns text language plpgsql security definer set search_path = public as $$
declare c order_email%rowtype; o orders%rowtype;
begin
  select * into c from order_email where id = 1;
  if not found then return 'email is not set up yet'; end if;
  select * into o from orders where id = p_order;
  if not found then return 'no such order'; end if;
  perform net.http_post(url := c.url, timeout_milliseconds := 20000, body := jsonb_build_object(
    'secret', c.secret, 'id', o.id, 'number', o.number, 'full_name', o.full_name, 'phone', o.phone,
    'governorate', coalesce((select name_ar from governorates where code = o.governorate_code), ''), 'city', o.city, 'address', o.address, 'notes', o.notes)
    || order_snapshot(o.id));
  return 'sent';
end $$;
revoke all on function send_order_email(int) from public, anon, authenticated;

-- place_order writes a 'placed' event last, after the items and the total are saved. A problem with email must never lose an order.
create or replace function order_placed_email() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin perform send_order_email(new.order_id); exception when others then raise warning 'order email: %', sqlerrm; end;
  return new;
end $$;
revoke all on function order_placed_email() from public, anon, authenticated;
drop trigger if exists order_placed_email on order_events;
create trigger order_placed_email after insert on order_events for each row when (new.note = 'placed') execute function order_placed_email();
commit;
