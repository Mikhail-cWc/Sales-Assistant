DROP TABLE IF EXISTS users;

ALTER TABLE IF EXISTS dialogs
    DROP COLUMN user_id;  

DROP INDEX IF EXISTS idx_dialogs_user_id;