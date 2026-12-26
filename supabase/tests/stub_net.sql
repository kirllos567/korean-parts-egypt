-- Stands in for Supabase's pg_net: records the calls instead of sending them.
create schema if not exists net;
create table if not exists net.calls (id bigserial primary key, url text, body jsonb);
create or replace function net.http_post(url text, body jsonb, params jsonb default '{}', headers jsonb default '{}', timeout_milliseconds int default 5000) returns bigint language plpgsql security definer as $$ begin insert into net.calls (url, body) values (url, body); return 1; end $$;
