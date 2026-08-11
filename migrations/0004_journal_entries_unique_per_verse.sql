-- Une seule note de journal par verset et par utilisateur : "modifier une note"
-- doit mettre à jour la ligne existante (upsert), pas empiler des doublons.

ALTER TABLE public.journal_entries
    ADD CONSTRAINT journal_entries_user_id_verse_id_key UNIQUE (user_id, verse_id);
