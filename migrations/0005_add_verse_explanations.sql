-- Approfondir ce verset (IA) : cache des explications générées, par verset et par
-- langue — un verset donné n'est jamais expliqué deux fois par l'IA.

CREATE TABLE verse_explanations (
    id              SERIAL PRIMARY KEY,
    verse_id        INT NOT NULL REFERENCES public.verses(id) ON DELETE CASCADE,
    language        TEXT NOT NULL CHECK (language IN ('fr', 'en')),
    content         TEXT NOT NULL,
    generated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (verse_id, language)
);

-- Contenu global partagé entre utilisateurs, pas de propriétaire — accès
-- uniquement via le backend (clé service role, qui contourne RLS).
ALTER TABLE verse_explanations ENABLE ROW LEVEL SECURITY;
