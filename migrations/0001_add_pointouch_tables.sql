-- Pointouch : versets épinglés + journal spirituel personnel de l'utilisateur

CREATE TABLE pinned_verses (
    id          SERIAL PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    verse_id    INT NOT NULL REFERENCES public.verses(id) ON DELETE CASCADE,
    pinned_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, verse_id)
);

CREATE TABLE journal_entries (
    id          SERIAL PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    verse_id    INT NOT NULL REFERENCES public.verses(id) ON DELETE CASCADE,
    content     TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_pinned_verses_user ON pinned_verses(user_id);
CREATE INDEX idx_journal_entries_user ON journal_entries(user_id);

ALTER TABLE pinned_verses ENABLE ROW LEVEL SECURITY;
CREATE POLICY "user sees own pins" ON pinned_verses
    FOR ALL
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

ALTER TABLE journal_entries ENABLE ROW LEVEL SECURITY;
CREATE POLICY "user sees own journal" ON journal_entries
    FOR ALL
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);
