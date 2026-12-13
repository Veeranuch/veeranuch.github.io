-- APPLIED to mpu-staging 2026-12-12. The invoker view filters on these columns, so anon needs column SELECT on them (values are only flags/class).
grant select (published, classification, rights_cleared) on public.documents to anon;
