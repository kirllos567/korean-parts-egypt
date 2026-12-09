alter table auth.users add column password text;
insert into auth.users (id, email, password) values ('11111111-1111-1111-1111-111111111111','owner@test.local','OwnerPass-123'),('22222222-2222-2222-2222-222222222222','nobody@test.local','NobodyPass-123');
insert into staff (user_id, role) values ('11111111-1111-1111-1111-111111111111','owner');
update settings set value='1' where key='prices_published';
update settings set value='كوريان بارتس إيجيبت' where key='store_name_ar';
update governorates set shipping_fee=60 where code='CAI';
insert into products (sku,category_id,manufacturer,name_ar,name_en,price,stock,is_featured,oem_number)
 select '4300402',(select id from categories where slug='filters'),'MOBIS','فلتر زيت أكسنت','Oil filter Accent',150,5,true,'26300-35505'
 union all select '4300403',(select id from categories where slug='brakes'),'MOBIS','تيل فرامل أمامي','Front brake pads',420,2,true,'58101-1RA00'
 union all select '4300404',(select id from categories where slug='engine'),'MOBIS','طلمبة زيت','Oil pump',900,null,false,null;
