-- ============================================================================
-- MPU schema migration 001 (from design draft v0.1; slug uniqueness relaxed, see note on records.slug)
-- STATUS: NOT applied to any Supabase project yet (none exists; G0 pending owner action).
-- Validated only against a throw-away local PostgreSQL 16 with stubbed
-- auth/storage objects (see plan5/tests). Supabase-specific behaviour
-- (auth.uid(), auth.jwt(), storage.objects policies) must be re-verified on a
-- staging project after owner approval.
-- ============================================================================

-- ---------- 0. Schemas and roles -------------------------------------------
create schema if not exists private;            -- helper functions, never exposed to the API
revoke all on schema private from public, anon, authenticated;
grant usage on schema private to authenticated;   -- needed so RLS can call private.is_admin()

-- Lock the default: nothing in public is reachable unless granted below.
revoke all on all tables in schema public from anon, authenticated;
revoke all on all functions in schema public from public, anon, authenticated;
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke execute on functions from public, anon, authenticated;

-- ---------- 1. Types --------------------------------------------------------
create type record_kind as enum
  ('project','solution','challenge','game','course','book','series','career','education','profile');
create type record_status as enum ('draft','pending','published','unpublished','archived');
create type doc_class as enum ('public','private','confidential');

-- ---------- 2. Admin identity ------------------------------------------------
-- Sign-ups are disabled in Auth settings; the owner user is created by hand.
create table public.admin_users (
  user_id    uuid primary key references auth.users(id) on delete cascade,
  role       text not null default 'owner' check (role in ('owner','editor')),
  created_at timestamptz not null default now()
);

-- True only for a listed admin whose session has completed MFA (aal2).
create function private.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select auth.jwt() ->> 'aal'), '') = 'aal2'
     and exists (select 1 from public.admin_users a where a.user_id = (select auth.uid()));
$$;
revoke all on function private.is_admin() from public;
grant execute on function private.is_admin() to authenticated;

-- ---------- 3. Master lists (industries, project types, ...) ----------------
create table public.master_lists (
  list_name text not null,
  value     text not null,
  label     text not null,
  sort      int  not null default 0,
  active    boolean not null default true,
  primary key (list_name, value)
);

-- ---------- 4. Working records (ADMIN ONLY) ---------------------------------
create table public.records (
  id            text primary key check (id ~ '^[A-Z]{1,3}[0-9]{2,3}$' or id = 'PROFILE'),   -- e.g. P01, K01; the single profile record is PROFILE
  kind          record_kind not null,
  slug          text not null check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),   -- NOT unique: approved data has two career rows sharing a slug (R02, R03); routes use id
  status        record_status not null default 'draft',
  current_version int not null default 1,
  published_version int,                       -- version currently live, if any
  data          jsonb not null,                -- working copy; may contain internal fields
  image_slot    text,                          -- artwork file name (artwork stays in the static site)
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  updated_by    uuid references auth.users(id)
);
create index records_slug_idx on public.records(kind, slug);
create index records_kind_status_idx on public.records(kind, status);

create table public.record_versions (
  record_id  text not null references public.records(id) on delete cascade,
  version    int  not null,
  data       jsonb not null,
  state      record_status not null,
  note       text,
  created_at timestamptz not null default now(),
  created_by uuid references auth.users(id),
  primary key (record_id, version)
);

-- ---------- 5. Public snapshot (the ONLY thing anon can read) ---------------
-- Contains only whitelisted public fields. Written exclusively by publish_record().
create table public.published_records (
  record_id    text primary key,
  kind         record_kind not null,
  slug         text not null,
  version      int  not null,
  data         jsonb not null,
  image_slot   text,
  published_at timestamptz not null default now()
);

-- Which JSON keys are public, per kind. Anything not listed (note, source, verified,
-- internal fields) can never reach published_records. Owner decision O-25 controls
-- whether 'source' is ever added to this list.
create table public.public_field_whitelist (
  kind  record_kind not null,
  field text not null,
  primary key (kind, field)
);

-- ---------- 6. Documents ----------------------------------------------------
create table public.documents (
  id              uuid primary key default gen_random_uuid(),
  title           text not null,
  classification  doc_class not null default 'private',
  rights_note     text,                         -- O-08: rights / sanitized-sample status
  rights_cleared  boolean not null default false,
  mime            text not null,
  size_bytes      bigint not null check (size_bytes > 0),
  sha256          text,
  storage_bucket  text not null generated always as
                    (case when classification = 'public' then 'docs-public' else 'docs-private' end) stored,
  storage_path    text not null,
  current_version int not null default 1,
  published       boolean not null default false,
  created_at      timestamptz not null default now(),
  created_by      uuid references auth.users(id),
  -- Confidential documents can never be flagged published.
  constraint doc_publish_rules check
    (not published or (classification = 'public' and rights_cleared))
);

create table public.record_documents (
  record_id   text not null references public.records(id) on delete cascade,
  document_id uuid not null references public.documents(id) on delete restrict,
  primary key (record_id, document_id)
);

-- Public view: published, public, rights-cleared documents only.
create view public.published_documents with (security_invoker = false) as
  select id, title, mime, size_bytes, storage_path
    from public.documents
   where published and classification = 'public' and rights_cleared;

-- ---------- 7. Settings ------------------------------------------------------
create table public.site_settings (
  key      text primary key,
  value    jsonb not null,
  is_public boolean not null default false,
  updated_at timestamptz not null default now()
);

-- ---------- 8. Audit log (append-only) --------------------------------------
create table public.audit_log (
  id         bigint generated always as identity primary key,
  at         timestamptz not null default now(),
  actor      uuid,
  action     text not null,
  entity     text not null,
  entity_id  text,
  detail     jsonb
);

create function private.audit_row() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), tg_op, tg_table_name,
          coalesce(new.id::text, old.id::text),
          jsonb_build_object('status', coalesce(to_jsonb(new)->>'status', to_jsonb(old)->>'status')));
  return coalesce(new, old);
end $$;
revoke all on function private.audit_row() from public;

create trigger records_audit after insert or update or delete on public.records
  for each row execute function private.audit_row();
create trigger documents_audit after insert or update or delete on public.documents
  for each row execute function private.audit_row();

create function private.audit_immutable() returns trigger
language plpgsql as $$
begin raise exception 'audit_log is append-only'; end $$;
create trigger audit_no_update before update or delete on public.audit_log
  for each row execute function private.audit_immutable();
create trigger audit_no_truncate before truncate on public.audit_log
  for each statement execute function private.audit_immutable();

-- ---------- 9. Publish / unpublish / rollback (server-side, atomic) ---------
create function public.publish_record(p_id text) returns void
language plpgsql security definer set search_path = '' as $$
declare r public.records%rowtype; clean jsonb;
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  select * into r from public.records where id = p_id for update;
  if not found then raise exception 'unknown record %', p_id; end if;
  if r.kind in ('course','book') then
    raise exception 'Course and Book stay Draft until owner decision O-23' using errcode = 'P0001';
  end if;
  select coalesce(jsonb_object_agg(k, v), '{}'::jsonb) into clean
    from jsonb_each(r.data) as e(k, v)
   where exists (select 1 from public.public_field_whitelist w where w.kind = r.kind and w.field = e.k);
  insert into public.published_records(record_id, kind, slug, version, data, image_slot)
  values (r.id, r.kind, r.slug, r.current_version, clean, r.image_slot)
  on conflict (record_id) do update
    set slug = excluded.slug, version = excluded.version, data = excluded.data,
        image_slot = excluded.image_slot, published_at = now();
  update public.records set status = 'published', published_version = current_version where id = p_id;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), 'PUBLISH', 'records', p_id, jsonb_build_object('version', r.current_version));
end $$;

create function public.unpublish_record(p_id text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not private.is_admin() then raise exception 'not authorised' using errcode = '42501'; end if;
  delete from public.published_records where record_id = p_id;
  update public.records set status = 'unpublished', published_version = null where id = p_id;
  insert into public.audit_log(actor, action, entity, entity_id)
  values ((select auth.uid()), 'UNPUBLISH', 'records', p_id);
end $$;

revoke all on function public.publish_record(text), public.unpublish_record(text) from public;
grant execute on function public.publish_record(text), public.unpublish_record(text) to authenticated;

-- ---------- 10. Row Level Security -------------------------------------------
alter table public.admin_users           enable row level security;
alter table public.master_lists          enable row level security;
alter table public.records               enable row level security;
alter table public.record_versions       enable row level security;
alter table public.published_records     enable row level security;
alter table public.public_field_whitelist enable row level security;
alter table public.documents             enable row level security;
alter table public.record_documents      enable row level security;
alter table public.site_settings         enable row level security;
alter table public.audit_log             enable row level security;

-- Grants (RLS is the second lock; grants are the first).
grant select on public.published_records, public.published_documents, public.master_lists to anon, authenticated;
grant select on public.site_settings to anon, authenticated;
grant select, insert, update, delete on public.records, public.record_versions, public.documents,
      public.record_documents, public.master_lists, public.site_settings, public.public_field_whitelist to authenticated;
grant select on public.audit_log, public.admin_users to authenticated;

-- Public reads: snapshot, active master lists, public settings only.
create policy pub_read_snapshot on public.published_records for select to anon, authenticated using (true);
create policy pub_read_lists    on public.master_lists       for select to anon, authenticated using (active);
create policy pub_read_settings on public.site_settings      for select to anon, authenticated using (is_public);

-- Admin: full access to working data, only with aal2.
create policy adm_records   on public.records            for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_versions  on public.record_versions    for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_docs      on public.documents          for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_recdocs   on public.record_documents   for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_lists     on public.master_lists       for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_settings  on public.site_settings      for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_whitelist on public.public_field_whitelist for all to authenticated using (private.is_admin()) with check (private.is_admin());
create policy adm_audit_read on public.audit_log         for select to authenticated using (private.is_admin());
create policy adm_admins_read on public.admin_users      for select to authenticated using (private.is_admin());
-- No INSERT/UPDATE/DELETE policy exists for published_records or audit_log:
-- only the SECURITY DEFINER functions above and triggers can write them.

-- Defence in depth: every authenticated request to working data must be aal2.
create policy mfa_records on public.records as restrictive to authenticated
  using ((select auth.jwt() ->> 'aal') = 'aal2');
create policy mfa_docs on public.documents as restrictive to authenticated
  using ((select auth.jwt() ->> 'aal') = 'aal2');

-- ---------- 11. Storage (Supabase Storage objects) ---------------------------
-- Buckets are created at provisioning time (not here):
--   docs-private : public = false, file_size_limit and allowed_mime_types set
--   docs-public  : public = true  (reads need no policy), same limits
-- Policies below are applied to storage.objects.
-- create policy st_priv_admin on storage.objects for all to authenticated
--   using (bucket_id = 'docs-private' and private.is_admin())
--   with check (bucket_id = 'docs-private' and private.is_admin());
-- create policy st_pub_admin_write on storage.objects for insert to authenticated
--   with check (bucket_id = 'docs-public' and private.is_admin());
-- create policy st_pub_admin_delete on storage.objects for delete to authenticated
--   using (bucket_id = 'docs-public' and private.is_admin());
-- (anon gets NO policy on docs-private; listing of docs-public is not granted to anon.)
