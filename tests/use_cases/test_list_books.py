from tests.fakes import FakeBookRepository
from use_cases.list_books import ListBooks


def test_returns_books_ordered_by_index(book_factory):
    genesis = book_factory(id=1, order_index=1)
    matthew = book_factory(id=40, name_fr="Matthieu", testament="new", order_index=40)

    book_repo = FakeBookRepository([matthew, genesis])

    result = ListBooks(book_repo=book_repo).execute()

    assert [b.id for b in result] == [1, 40]
