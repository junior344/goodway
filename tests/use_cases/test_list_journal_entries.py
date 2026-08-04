from tests.fakes import FakeJournalEntryRepository
from use_cases.add_journal_entry import AddJournalEntry
from use_cases.list_journal_entries import ListJournalEntries


def test_lists_only_current_user_entries():
    repo = FakeJournalEntryRepository()
    AddJournalEntry(repo).execute("user-1", 1, "note 1")
    AddJournalEntry(repo).execute("user-2", 2, "note 2")

    result = ListJournalEntries(repo).execute("user-1")

    assert len(result) == 1
    assert result[0].content == "note 1"
