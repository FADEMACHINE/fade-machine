-- Re-grade every finished MACHINE pick from ESPN final scores.
--
-- Picks graded before the Nov 30, 2026 fix were matched by home/away label.
-- ESPN sometimes swaps home and away at neutral sites after a pick is saved,
-- so a few picks were graded on the other team's score. This puts every
-- graded pick back to pending; the next check (the app or the daily job)
-- grades them again, now matched by team name. Postponed/void picks are left
-- alone. Safe to re-run.
--
-- Run by hand in the Supabase SQL editor.

update public.machine_top3
   set status = 'pending', home_score = null, away_score = null, graded_at = null
 where status in ('won', 'lost', 'push');

update public.model_plays
   set status = 'pending', home_score = null, away_score = null, graded_at = null
 where status in ('won', 'lost', 'push');
