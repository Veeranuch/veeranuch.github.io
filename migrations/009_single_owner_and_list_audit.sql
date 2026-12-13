-- 009: (a) single-owner authorisation: only role 'owner' with an MFA-verified (aal2) session is an administrator.
--      (b) audit coverage for master list changes (WP2-03).
create or replace function private.is_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select coalesce((select auth.jwt() ->> 'aal'), '') = 'aal2'
     and exists (select 1 from public.admin_users a where a.user_id = (select auth.uid()) and a.role = 'owner');
$$;
-- keep the role list honest: the approved model has one owner and no editor role
alter table public.admin_users drop constraint admin_users_role_check;
alter table public.admin_users add constraint admin_users_role_check check (role = 'owner');

create or replace function private.audit_master() returns trigger
language plpgsql security definer set search_path = '' as $$
declare r jsonb := to_jsonb(coalesce(new, old));
begin
  if tg_op = 'UPDATE' and to_jsonb(new) = to_jsonb(old) then return new; end if;
  insert into public.audit_log(actor, action, entity, entity_id, detail)
  values ((select auth.uid()), tg_op, 'master_lists', (r->>'list_name') || ':' || (r->>'value'),
          jsonb_build_object('title', r->>'label', 'status', case when (r->>'active')::boolean then 'active' else 'inactive' end));
  return coalesce(new, old);
end $$;
revoke all on function private.audit_master() from public;
create trigger master_lists_audit after insert or update or delete on public.master_lists
  for each row execute function private.audit_master();
