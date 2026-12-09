-- Minimal stand-ins for what Supabase provides, so the schema can be tested on plain Postgres.
do $$ begin
  if not exists (select 1 from pg_roles where rolname='anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname='authenticated') then create role authenticated nologin; end if;
end $$;
create schema if not exists auth;
create table auth.users (id uuid primary key default gen_random_uuid(), email text);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
grant usage on schema auth to anon, authenticated; grant usage on schema public to anon, authenticated;
create function update_count(t text) returns int language plpgsql as $$ declare n int; begin execute format('with u as (update %I set %s returning 1) select count(*) from u', t, case when t='settings' then 'value = value' else 'price = price' end) into n; return n; end $$;
grant execute on function update_count(text) to anon, authenticated;
create function assert_true(ok boolean) returns void language plpgsql as $$ begin if ok is not true then raise exception 'ASSERTION FAILED'; end if; end $$;
grant execute on function assert_true(boolean) to anon, authenticated;
