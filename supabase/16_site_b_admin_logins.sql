-- 16 (Site B): who entered the admin, when, and from which device and address. Only the owner can read it; nobody can change it from the website.
-- Every sign-in is written by the database itself (trigger on auth.sessions), so it cannot be skipped. Opening the admin while still signed in is
-- written too, at most once every 30 minutes per sign-in.
-- Run once in Supabase > SQL Editor after 01-15. Safe to run again. Nothing is deleted.
begin;
create table if not exists admin_logins (
  id bigserial primary key, user_id uuid not null, email text not null, session_id text, kind text not null check (kind in ('login', 'open')),
  device text, user_agent text, ip text, created_at timestamptz not null default now());
create index if not exists admin_logins_session on admin_logins (session_id, id desc);
alter table admin_logins enable row level security;
revoke all on admin_logins from public, anon, authenticated;
grant select on admin_logins to authenticated;
drop policy if exists owner_logins on admin_logins;
create policy owner_logins on admin_logins for select using (is_owner());

-- A problem here must never stop anyone from signing in.
create or replace function log_admin_session() returns trigger language plpgsql security definer set search_path = public as $$
begin
  begin
    insert into admin_logins (user_id, email, session_id, kind, user_agent, ip)
      select u.id, u.email, new.id::text, 'login', left(new.user_agent, 400), host(new.ip) from auth.users u join staff s on s.user_id = u.id where u.id = new.user_id;
  exception when others then raise warning 'admin login log: %', sqlerrm; end;
  return new;
end $$;
revoke all on function log_admin_session() from public, anon, authenticated;
drop trigger if exists log_admin_session on auth.sessions;
create trigger log_admin_session after insert on auth.sessions for each row execute function log_admin_session();

-- Called by the admin page when it opens. The address and browser come from the request itself; the page only adds the device model.
create or replace function record_admin_visit(p_device text default null) returns void language plpgsql security definer set search_path = public as $$
declare hd jsonb := coalesce(nullif(current_setting('request.headers', true), ''), '{}')::jsonb; last_row admin_logins%rowtype;
  sid text := coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb->>'session_id'; dev text := nullif(left(btrim(p_device), 120), '');
begin
  if not is_staff() then return; end if;
  perform pg_advisory_xact_lock(hashtext('visit:' || coalesce(sid, auth.uid()::text)));
  select * into last_row from admin_logins where user_id = auth.uid() and session_id is not distinct from sid order by id desc limit 1;
  if last_row.id is not null and last_row.created_at > now() - interval '30 minutes' then
    if last_row.device is null and dev is not null then update admin_logins set device = dev where id = last_row.id; end if;
    return;
  end if;
  insert into admin_logins (user_id, email, session_id, kind, device, user_agent, ip)
    values (auth.uid(), coalesce((select email from auth.users where id = auth.uid()), ''), sid, case when last_row.id is null then 'login' else 'open' end, dev,
      left(hd->>'user-agent', 400), left(coalesce(hd->>'cf-connecting-ip', btrim(split_part(hd->>'x-forwarded-for', ',', 1))), 60));
end $$;
revoke all on function record_admin_visit(text) from public, anon;
grant execute on function record_admin_visit(text) to authenticated;

-- Devices that are signed in right now, from before this file.
insert into admin_logins (user_id, email, session_id, kind, user_agent, ip, created_at)
  select u.id, u.email, x.id::text, 'login', left(x.user_agent, 400), host(x.ip), x.created_at from auth.sessions x join auth.users u on u.id = x.user_id join staff s on s.user_id = u.id
  where not exists (select 1 from admin_logins l where l.session_id = x.id::text) order by x.created_at;
commit;
notify pgrst, 'reload schema';
