-- Fun@School source material.
-- Admins can paste text and/or attach a file; the text that was sent to the LLM
-- is stored with the pack so you can see what a pack was based on.
--
-- Active / Archived reuses the existing school_packs.published column:
--   published = true  -> Active   (visible to players, the default)
--   published = false -> Archived (hidden from players, still visible to admins)

alter table school_packs
  add column if not exists source_text text not null default '';

alter table school_packs
  add column if not exists source_label text not null default '';
