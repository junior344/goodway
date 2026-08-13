-- Rappels de série (streak) par notification push — un token Expo Push par utilisateur.

ALTER TABLE users ADD COLUMN push_token TEXT;
