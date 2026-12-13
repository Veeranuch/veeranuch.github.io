-- 016 (V4.9.9). Concurrency fix for private.docs_refresh() (V496-02).
-- Defect: two or more sessions changing documents at the same time each recomputed public snapshots from a statement snapshot that
-- could not see the other session's uncommitted change; the last writer then persisted a stale snapshot that still listed a restricted document.
-- Fix: every refresh (and publish_record) first takes row locks on the affected records, in id order, in a separate statement; the
-- snapshot is computed in the next statement, i.e. after earlier committers are visible. Lost updates and deadlocks cannot occur between
-- refreshes because the lock order is fixed. Also refreshes on DELETE of a document and on INSERT of a published one, and reconciles all
-- existing snapshots. Owner references in records / record_versions are untouched.
-- Prerequisites: 001-015 applied. Not applied to mpu-staging by the builder.
begin;
create or replace function private.refresh_public_snapshots(p_doc uuid default null) returns void
language plpgsql security definer set search_path = '' as $$
begin
  -- statement 1: serialise, fixed order
  perform 1 from public.records r join public.published_records pr on pr.record_id = r.id
   where r.status = 'published'
     and (p_doc is null or exists (select 1 from public.record_versions v where v.record_id = r.id and v.version = r.published_version and v.state = 'published' and v.data::text like '%' || p_doc::text || '%'))
   order by r.id for update of r;
  -- statement 2 (new snapshot, sees every earlier committer)
  update public.published_records pr set data = private.public_data(pr.kind, v.data)
    from public.records r
    join public.record_versions v on v.record_id = r.id and v.version = r.published_version and v.state = 'published'
   where pr.record_id = r.id and r.status = 'published'
     and (p_doc is null or v.data::text like '%' || p_doc::text || '%')
     and pr.data is distinct from private.public_data(pr.kind, v.data);
end $$;
revoke all on function private.refresh_public_snapshots(uuid) from public;

create or replace function private.docs_refresh() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform private.refresh_public_snapshots(case when tg_op = 'DELETE' then old.id else new.id end);
  return null;
end $$;
revoke all on function private.docs_refresh() from public;
drop trigger if exists documents_refresh on public.documents;
create trigger documents_refresh after update on public.documents for each row
  when (old.published is distinct from new.published or old.classification is distinct from new.classification or old.rights_cleared is distinct from new.rights_cleared)
  execute function private.docs_refresh();
drop trigger if exists documents_refresh_del on public.documents;
create trigger documents_refresh_del after delete on public.documents for each row execute function private.docs_refresh();
drop trigger if exists documents_refresh_ins on public.documents;
create trigger documents_refresh_ins after insert on public.documents for each row when (new.published) execute function private.docs_refresh();

-- publish_record: lock the record (already `for update`), then compute the snapshot in a separate statement after the lock
-- (the 015 body already did this order; re-created unchanged in behaviour so the dependency is explicit).
select private.refresh_public_snapshots(null);
commit;
