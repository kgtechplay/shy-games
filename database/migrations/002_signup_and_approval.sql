-- Shy Games sign-up + admin approval.
-- Apply with the Supabase SQL editor (or the session connection on port 5432)
-- BEFORE running the API with STORAGE_BACKEND=supabase on a build that includes
-- the sign-up flow.
--
-- email  : optional for admin-created users, required for self sign-up.
--          Unique (case-insensitive) when present.
-- status : 'draft'  = signed up, waiting for admin approval (cannot log in)
--          'active' = approved / admin-created (can log in)
-- Existing users keep working because status defaults to 'active'.

alter table users
  add column if not exists email text;

alter table users
  add column if not exists status text not null default 'active'
  check (status in ('draft', 'active'));

create unique index if not exists users_email_unique_idx
  on users (lower(email))
  where email is not null;

create index if not exists users_status_idx on users (status);
