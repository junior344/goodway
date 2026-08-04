from tests.fakes import FakeJournalEntryRepository
from use_cases.add_journal_entry import AddJournalEntry


def test_add_entry_stores_content():
    repo = FakeJournalEntryRepository()

    entry = AddJournalEntry(repo).execute("user-1", 42, "Ce verset m'a touché.")

    assert entry.user_id == "user-1"
    assert entry.verse_id == 42
    assert entry.content == "Ce verset m'a touché."
