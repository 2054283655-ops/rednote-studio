-- Run this in Supabase Dashboard > SQL Editor.
-- The bucket is private. The public anon key can only insert image/metadata
-- objects under wechat-inbox/. Reading and signed URLs use the service role
-- key, which belongs only in Streamlit Secrets.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'studio-assets',
  'studio-assets',
  false,
  10485760,
  array['image/jpeg', 'image/png', 'image/webp', 'application/json']
)
on conflict (id) do update set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Wechat image sync can add inbox objects" on storage.objects;
create policy "Wechat image sync can add inbox objects"
on storage.objects
for insert
to anon
with check (
  bucket_id = 'studio-assets'
  and (storage.foldername(name))[1] = 'wechat-inbox'
  and lower(storage.extension(name)) in ('jpg', 'jpeg', 'png', 'webp', 'json')
);
