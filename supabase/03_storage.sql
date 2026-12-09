-- Product image storage. Run after 01_schema.sql. Public can read images; only staff can upload or delete.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('product-images', 'product-images', true, 5242880, array['image/webp','image/jpeg','image/png'])
on conflict (id) do update set public = true, file_size_limit = 5242880, allowed_mime_types = array['image/webp','image/jpeg','image/png'];

create policy "staff upload product images" on storage.objects for insert to authenticated with check (bucket_id = 'product-images' and public.is_staff());
create policy "staff update product images" on storage.objects for update to authenticated using (bucket_id = 'product-images' and public.is_staff());
create policy "staff delete product images" on storage.objects for delete to authenticated using (bucket_id = 'product-images' and public.is_staff());
