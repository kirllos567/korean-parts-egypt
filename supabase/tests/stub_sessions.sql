create table if not exists auth.sessions (id uuid primary key default gen_random_uuid(), user_id uuid, user_agent text, ip inet, created_at timestamptz default now());
insert into auth.sessions (id, user_id, user_agent, ip, created_at) values ('aaaaaaaa-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', 'OLD', '10.0.0.1', now() - interval '2 days');
