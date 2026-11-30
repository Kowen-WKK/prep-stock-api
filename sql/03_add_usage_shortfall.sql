BEGIN;
ALTER TABLE usage
  ADD COLUMN shortfall INTEGER NOT NULL DEFAULT 0
  CHECK (shortfall >= 0);
\d usage                          -- 看欄位有沒有長對
SELECT id, shortfall FROM usage LIMIT 5;   -- 舊資料應該都是 0
COMMIT;                           -- 不對就改打 ROLLBACK;

-- 還原：ALTER TABLE usage DROP COLUMN shortfall;