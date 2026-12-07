-- Shy Games initial schema.
-- Apply with the Supabase session connection (pooler port 5432) or the direct
-- database host. The transaction pooler on port 6543 is for app queries, not
-- for creating tables.
--
-- The API connects as the database owner, which bypasses row level security.
-- RLS is enabled so the public Supabase key cannot read these tables.

create extension if not exists pgcrypto;

create or replace function shy_set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  login_id text not null unique,
  password_hash text not null,
  display_name text not null,
  age_band text not null default '12-16',
  role text not null default 'player' check (role in ('player', 'admin')),
  active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists auth_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  access_token text not null unique,
  expires_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists auth_sessions_user_id_idx on auth_sessions (user_id);

create table if not exists app_settings (
  key text primary key,
  value text,
  updated_at timestamptz not null default now()
);

create table if not exists games (
  id text primary key,
  name text not null,
  path text not null,
  tag text not null,
  accent text not null,
  description text not null,
  modes text[] not null default '{}',
  status text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists school_packs (
  pack_id text primary key,
  topic text not null,
  subject text not null,
  difficulty text not null,
  admin_prompt text not null default '',
  created_by text not null,
  published boolean not null default true,
  prompt_source text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists school_pack_questions (
  id text primary key,
  pack_id text not null references school_packs (pack_id) on delete cascade,
  position integer not null,
  subject text not null,
  question_type text not null check (question_type in ('multiple_choice', 'text')),
  prompt text not null,
  options jsonb not null default '[]'::jsonb,
  correct_option_id text,
  correct_answer_text text not null,
  accepted_answers jsonb not null default '[]'::jsonb,
  explanation text not null default '',
  unique (pack_id, position)
);

create table if not exists game_sessions (
  session_id text primary key,
  game_id text not null references games (id),
  user_login_id text,
  pack_id text references school_packs (pack_id) on delete set null,
  state jsonb not null default '{}'::jsonb,
  score integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists game_sessions_user_idx on game_sessions (user_login_id);
create index if not exists game_sessions_game_idx on game_sessions (game_id);

create table if not exists game_scores (
  id uuid primary key default gen_random_uuid(),
  game_id text not null references games (id),
  user_login_id text,
  session_id text,
  score integer not null,
  max_score integer,
  created_at timestamptz not null default now()
);

create index if not exists game_scores_user_idx on game_scores (user_login_id, created_at desc);

drop trigger if exists users_set_updated_at on users;
create trigger users_set_updated_at
before update on users
for each row execute function shy_set_updated_at();

drop trigger if exists games_set_updated_at on games;
create trigger games_set_updated_at
before update on games
for each row execute function shy_set_updated_at();

drop trigger if exists school_packs_set_updated_at on school_packs;
create trigger school_packs_set_updated_at
before update on school_packs
for each row execute function shy_set_updated_at();

drop trigger if exists game_sessions_set_updated_at on game_sessions;
create trigger game_sessions_set_updated_at
before update on game_sessions
for each row execute function shy_set_updated_at();

insert into games (id, name, path, tag, accent, description, modes, status)
values
  ('fun-at-school', 'Fun@School', '/games/fun-at-school', 'School Quiz', 'tide', 'Admin-built subject rounds with multiple choice and typed answers, plus end-of-round review.', array['Text'], 'Ready to try'),
  ('quizzo', 'Quizzo', '/games/quizzo', 'LLM Quiz', 'sunrise', 'Topic-based quiz adventures with text and voice-friendly gameplay.', array['Text', 'Audio', 'Mixed'], 'Ready to try'),
  ('puzzles', 'Puzzles', '/games/puzzles', 'Logic', 'meadow', 'A flexible home for visual puzzles, patterns, and challenge boards.', array['Text', 'Visual'], 'Ready to try'),
  ('places', 'Places', '/games/places', 'Geography', 'tide', 'Capitals, flags, and famous landmarks with one question at a time.', array['Text', 'Visual'], 'Ready to try'),
  ('riddles', 'Riddles', '/games/riddles', 'Word Play', 'berry', 'Short brain teasers, clever clues, and explain-the-answer moments.', array['Text', 'Audio'], 'Ready to try'),
  ('maths', 'Maths', '/games/maths', 'Numbers', 'tide', 'Quick-fire arithmetic, patterns, and level-based number challenges.', array['Text', 'Audio', 'Mixed'], 'Coming Soon'),
  ('read-a-story', 'Read a Story', '/games/read-a-story', 'Reading', 'gold', 'Story moments, guided reading, and audio narration with follow-up play.', array['Text', 'Audio', 'Mixed'], 'Ready to try')
on conflict (id) do update set
  name = excluded.name,
  path = excluded.path,
  tag = excluded.tag,
  accent = excluded.accent,
  description = excluded.description,
  modes = excluded.modes,
  status = excluded.status,
  updated_at = now();

insert into app_settings (key, value)
values ('admin_response_email', null)
on conflict (key) do nothing;

alter table users enable row level security;
alter table auth_sessions enable row level security;
alter table app_settings enable row level security;
alter table games enable row level security;
alter table school_packs enable row level security;
alter table school_pack_questions enable row level security;
alter table game_sessions enable row level security;
alter table game_scores enable row level security;
