-- Closing lines for the Machine Model's line-movement report.
--
-- When a pick is graded, the daily job stores DraftKings' closing moneyline
-- and closing spread for the pick's team (from ESPN). Comparing them with the
-- price the pick locked at shows whether the market moved our way. Until this
-- is run, the report fetches closing lines from ESPN on every run instead,
-- which sometimes comes back empty from GitHub's servers.
--
-- Run by hand in the Supabase SQL editor. Safe to re-run. Picks graded before
-- this was run get their closing lines when db/regrade.sql re-grades them.

alter table public.model_plays  add column if not exists close_ml     integer;
alter table public.model_plays  add column if not exists close_spread numeric;

alter table public.machine_top3 add column if not exists close_ml     integer;
alter table public.machine_top3 add column if not exists close_spread numeric;
