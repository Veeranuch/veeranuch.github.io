-- 014 (owner decision 2026-12-12): P12 is classified Digital Transformation (was CRM Implementation).
-- Idempotent. Touches only the draft working copy and its draft version row of P12; nothing is published or unpublished.
-- Not applied to mpu-staging by the builder (the owner's 47 records stay as they are until the owner says so). Migration 003 carries the same value for fresh databases.
begin;
update public.records set data = jsonb_set(data, '{project_type}', '"Digital Transformation"')
 where id = 'P12' and data->>'project_type' = 'Customer Relationship Management (CRM) Implementation';
update public.record_versions set data = jsonb_set(data, '{project_type}', '"Digital Transformation"')
 where record_id = 'P12' and state = 'draft' and data->>'project_type' = 'Customer Relationship Management (CRM) Implementation';
commit;
