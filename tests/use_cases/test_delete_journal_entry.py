from tests.fakes import FakeJournalEntryRepository
from use_cases.delete_journal_entry import DeleteJournalEntry


def test_deletes_entry_for_user():
    repo = FakeJournalEntryRepository()
    entry = repo.add_entry("user-1", 42, "note")

    DeleteJournalEntry(journal_entry_repo=repo).execute("user-1", entry.id)

    assert repo.list_by_user("user-1") == []


def test_does_not_delete_other_users_entry():
    repo = FakeJournalEntryRepository()
    entry = repo.add_entry("user-1", 42, "note")

    DeleteJournalEntry(journal_entry_repo=repo).execute("user-2", entry.id)

    assert repo.list_by_user("user-1") == [entry]
