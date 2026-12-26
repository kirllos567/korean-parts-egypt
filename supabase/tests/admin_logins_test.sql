-- 16: every admin sign-in and visit is recorded; only the owner reads it
reset role;
select assert_true((select count(*) = 1 and bool_and(ip = '10.0.0.1' and kind = 'login') from admin_logins));                   -- the session from before
insert into auth.sessions (id, user_id, user_agent, ip) values ('aaaaaaaa-0000-0000-0000-000000000002', '11111111-1111-1111-1111-111111111111', 'UA2', '10.0.0.2');
insert into auth.sessions (id, user_id, user_agent, ip) values ('aaaaaaaa-0000-0000-0000-000000000003', '44444444-4444-4444-4444-444444444444', 'NOTSTAFF', '10.0.0.3');
insert into auth.sessions (id, user_id, user_agent, ip) values ('aaaaaaaa-0000-0000-0000-000000000004', '11111111-1111-1111-1111-111111111111', null, null);
select assert_true((select count(*) from admin_logins) = 3 and not exists (select 1 from admin_logins where user_agent = 'NOTSTAFF'));
set role authenticated; set request.jwt.claim.sub = '11111111-1111-1111-1111-111111111111';
set request.jwt.claims = '{"session_id":"aaaaaaaa-0000-0000-0000-000000000002"}'; set request.headers = '{"user-agent":"UA2","x-forwarded-for":"10.0.0.2, 1.1.1.1"}';
select record_admin_visit('Galaxy S24'); select record_admin_visit('x');
select assert_true((select count(*) from admin_logins) = 3 and (select device from admin_logins where user_agent = 'UA2') = 'Galaxy S24');        -- just signed in: same row, gets the model
reset role; update admin_logins set created_at = now() - interval '31 minutes' where user_agent = 'UA2'; set role authenticated;
set request.headers = '{"user-agent":"UA2","x-forwarded-for":"9.9.9.9, 1.1.1.1","cf-connecting-ip":"10.0.0.22"}';
select record_admin_visit('Galaxy S24'); select record_admin_visit('Galaxy S24');
select assert_true((select count(*) from admin_logins) = 4 and (select kind || ip from admin_logins order by id desc limit 1) = 'open10.0.0.22');
do $$ begin delete from admin_logins; raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
do $$ begin insert into admin_logins (user_id, email, kind) values (gen_random_uuid(), 'x', 'login'); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
do $$ begin update admin_logins set ip = 'x'; raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
set request.jwt.claim.sub = '44444444-4444-4444-4444-444444444444'; select record_admin_visit('z'); select assert_true((select count(*) from admin_logins) = 0);
set role anon; set request.jwt.claim.sub = '';
do $$ begin perform 1 from admin_logins; raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
do $$ begin perform record_admin_visit('z'); raise exception 'SHOULD_FAIL'; exception when insufficient_privilege then null; end $$;
reset role; select assert_true((select count(*) from admin_logins) = 4); set request.jwt.claims = ''; set request.headers = '';
\echo ADMIN LOGIN TESTS PASSED
