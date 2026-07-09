-- Growth Accounting Project
-- 01_schema.sql
--
-- Raw table holding one row per (user, month) where the user was observed
-- active. This is the grain the GH Archive export comes in: distinct
-- (user_id, activity_month) pairs, one row per contributor per month they
-- did something (push, PR, issue, comment, review) on the target repo.

DROP TABLE IF EXISTS user_activity;

CREATE TABLE user_activity (
    user_id        TEXT NOT NULL,
    activity_month DATE NOT NULL,
    PRIMARY KEY (user_id, activity_month)
);

CREATE INDEX IF NOT EXISTS idx_user_activity_month ON user_activity (activity_month);
CREATE INDEX IF NOT EXISTS idx_user_activity_user ON user_activity (user_id);
