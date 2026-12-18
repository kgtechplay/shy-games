-- Fun@School learning content.
-- When Generate Learning Content is enabled, the pack stores a topic write-up
-- and any images the admin attached. Players open this from the Learn button.

alter table school_packs
  add column if not exists learning_content jsonb not null default '{}'::jsonb;

alter table school_packs
  add column if not exists learning_images jsonb not null default '[]'::jsonb;
