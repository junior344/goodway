-- Niveau de lecture choisi à l'onboarding, et contrainte nécessaire pour
-- upserter user_progress (une seule ligne de progression par utilisateur)

ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS level TEXT CHECK (level IN ('never', 'some', 'regular'));

ALTER TABLE public.user_progress
    ADD CONSTRAINT user_progress_user_id_key UNIQUE (user_id);
