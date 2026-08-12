"""
GoodWay — Script de population de la base de données
Peuple les tables: books, chapters, verses
Sources: Midvash bible-data (domaine public)
  - LSG (Louis Segond 1910) — français
  - KJV (King James Version 1769) — anglais

À lancer UNE SEULE FOIS après avoir créé les tables Supabase.
"""

import json
import os
import time
import urllib.request
from typing import Any, Iterator, cast

from dotenv import load_dotenv  # type: ignore[import-untyped]
from postgrest.types import CountMethod
from supabase import create_client, Client

# ─── Configuration ────────────────────────────────────────────────────────────

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]  # service role / secret, pas anon/publishable

VERSIONS = [
    {
        "language": "fr",
        "slug": "lsg",
        "url": "https://raw.githubusercontent.com/midvash/bible-data/main/versions/fr/lsg/lsg.json",
    },
    {
        "language": "en",
        "slug": "kjv",
        "url": "https://raw.githubusercontent.com/midvash/bible-data/main/versions/en/kjv/kjv.json",
    },
]

# ─── Ordre canonique des 66 livres (OSIS codes) ───────────────────────────────
# Utilisé pour calculer le global_order de chaque verset (1 → 31102)

CANONICAL_ORDER = [
    "Gen", "Exod", "Lev", "Num", "Deut", "Josh", "Judg", "Ruth",
    "1Sam", "2Sam", "1Kgs", "2Kgs", "1Chr", "2Chr", "Ezra", "Neh",
    "Esth", "Job", "Ps", "Prov", "Eccl", "Song", "Isa", "Jer",
    "Lam", "Ezek", "Dan", "Hos", "Joel", "Amos", "Obad", "Jonah",
    "Mic", "Nah", "Hab", "Zeph", "Hag", "Zech", "Mal",
    "Matt", "Mark", "Luke", "John", "Acts", "Rom", "1Cor", "2Cor",
    "Gal", "Eph", "Phil", "Col", "1Thess", "2Thess", "1Tim", "2Tim",
    "Titus", "Phlm", "Heb", "Jas", "1Pet", "2Pet", "1John", "2John",
    "3John", "Jude", "Rev",
]

TESTAMENT = {
    book: ("old" if i < 39 else "new")
    for i, book in enumerate(CANONICAL_ORDER)
}

# Le JSON Midvash ne fournit pas de nom français ("name"/"englishName" seulement) → mapping manuel
FRENCH_NAMES = dict(zip(CANONICAL_ORDER, [
    "Genèse", "Exode", "Lévitique", "Nombres", "Deutéronome", "Josué", "Juges", "Ruth",
    "1 Samuel", "2 Samuel", "1 Rois", "2 Rois", "1 Chroniques", "2 Chroniques", "Esdras", "Néhémie",
    "Esther", "Job", "Psaumes", "Proverbes", "Ecclésiaste", "Cantique des Cantiques", "Ésaïe", "Jérémie",
    "Lamentations", "Ézéchiel", "Daniel", "Osée", "Joël", "Amos", "Abdias", "Jonas",
    "Michée", "Nahum", "Habacuc", "Sophonie", "Aggée", "Zacharie", "Malachie",
    "Matthieu", "Marc", "Luc", "Jean", "Actes", "Romains", "1 Corinthiens", "2 Corinthiens",
    "Galates", "Éphésiens", "Philippiens", "Colossiens", "1 Thessaloniciens", "2 Thessaloniciens",
    "1 Timothée", "2 Timothée", "Tite", "Philémon", "Hébreux", "Jacques", "1 Pierre", "2 Pierre",
    "1 Jean", "2 Jean", "3 Jean", "Jude", "Apocalypse",
], strict=True))

# ─── Helpers ──────────────────────────────────────────────────────────────────

def fetch_json(url: str) -> dict[str, Any]:
    print(f"  Téléchargement: {url}")
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read())

def chunks(lst: list[Any], n: int) -> Iterator[list[Any]]:
    """Découpe une liste en sous-listes de taille n."""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

def fetch_all(supabase: Client, table: str, select: str, page_size: int = 1000) -> list:
    """Récupère toutes les lignes d'une table en paginant (Supabase limite à 1000 lignes/requête)."""
    rows = []
    offset = 0
    while True:
        batch = (
            supabase.table(table)
            .select(select)
            .range(offset, offset + page_size - 1)
            .execute()
            .data
        )
        rows.extend(batch)
        if len(batch) < page_size:
            break
        offset += page_size
    return rows

# ─── Étape 1 : books & chapters (une seule fois, indépendant de la langue) ───

def populate_books_and_chapters(supabase: Client, bible_data: dict[str, Any]):
    print("\n[1/3] Population des livres et chapitres...")

    books_to_insert: list[dict[str, Any]] = []
    chapters_to_insert: list[dict[str, Any]] = []

    for book in bible_data["books"]:
        osis = book["book"]
        if osis not in CANONICAL_ORDER:
            print(f"  ⚠️  Livre inconnu ignoré: {osis}")
            continue

        order_index = CANONICAL_ORDER.index(osis) + 1  # 1-based

        books_to_insert.append({
            "osis_code": osis,
            "name_fr": FRENCH_NAMES.get(osis, osis),
            "name_en": book.get("englishName", osis),
            "testament": TESTAMENT[osis],
            "order_index": order_index,
        })

    # Insertion des livres (upsert pour éviter les doublons si relancé)
    print(f"  Insertion de {len(books_to_insert)} livres...")
    supabase.table("books").upsert(books_to_insert, on_conflict="osis_code").execute()

    # Récupération des IDs insérés
    books_in_db = fetch_all(supabase, "books", "id, osis_code")
    book_id_map = {b["osis_code"]: b["id"] for b in books_in_db}

    # Chapitres
    for book in bible_data["books"]:
        osis = book["book"]
        if osis not in book_id_map:
            continue
        book_id = cast(int, book_id_map[osis])

        for chapter in book["chapters"]:
            chapters_to_insert.append({
                "book_id": book_id,
                "number": chapter["chapter"],
            })

    print(f"  Insertion de {len(chapters_to_insert)} chapitres...")
    for batch in chunks(chapters_to_insert, 500):
        supabase.table("chapters").upsert(
            batch, on_conflict="book_id,number"
        ).execute()

    print("  ✅ Livres et chapitres insérés.")
    return book_id_map

# ─── Étape 2 : versets (une ligne par verset, text_fr + text_en) ────────────

def populate_verses(supabase: Client, fr_data: dict, en_data: dict, book_id_map: dict[str, int]):
    print("\n[2/3] Population des versets (FR + EN)...")

    # Récupération du mapping chapter_id
    chapters_in_db = cast(list[dict[str, Any]], fetch_all(supabase, "chapters", "id, book_id, number"))
    chapter_id_map: dict[tuple[int, int], int] = {
        (int(c["book_id"]), int(c["number"])): int(c["id"])
        for c in chapters_in_db
    }

    verses_to_insert: list[dict[str, Any]] = []
    global_order = 0

    # On parcourt dans l'ordre canonique pour garantir le global_order
    fr_books = cast(list[dict[str, Any]], fr_data["books"])
    en_books = cast(list[dict[str, Any]], en_data["books"])
    fr_book_map: dict[str, dict[str, Any]] = {b["book"]: b for b in fr_books}
    en_book_map: dict[str, dict[str, Any]] = {b["book"]: b for b in en_books}

    for osis in CANONICAL_ORDER:
        if osis not in fr_book_map or osis not in book_id_map:
            continue

        fr_book = fr_book_map[osis]
        en_book = en_book_map.get(osis)
        book_id = cast(int, book_id_map[osis])

        en_chapters_by_num: dict[int, dict[str, Any]] = {
            int(c["chapter"]): c for c in (en_book["chapters"] if en_book else [])
        }

        for fr_chapter in fr_book["chapters"]:
            chapter_num = fr_chapter["chapter"]
            chapter_id = chapter_id_map.get((book_id, chapter_num))

            if not chapter_id:
                print(f"  ⚠️  Chapitre introuvable: {osis} {chapter_num}")
                continue

            en_chapter = en_chapters_by_num.get(chapter_num)
            en_verses_by_num = {
                v["number"]: v["text"] for v in (en_chapter["verses"] if en_chapter else [])
            }

            for verse in fr_chapter["verses"]:
                en_text = en_verses_by_num.get(verse["number"])
                if en_text is None:
                    print(f"  ⚠️  Verset EN introuvable: {osis} {chapter_num}:{verse['number']}")
                    continue

                global_order += 1
                verses_to_insert.append({
                    "chapter_id": chapter_id,
                    "number": verse["number"],
                    "text_fr": verse["text"].strip(),
                    "text_en": en_text.strip(),
                    "global_order": global_order,
                })

    print(f"  {len(verses_to_insert)} versets à insérer (global_order max: {global_order})...")

    # Insertion par batch de 500
    for i, batch in enumerate(chunks(verses_to_insert, 500)):
        supabase.table("verses").upsert(
            batch, on_conflict="chapter_id,number"
        ).execute()
        print(f"  Batch {i+1}/{(len(verses_to_insert)//500)+1} inséré...")
        time.sleep(0.1)  # Évite le rate limiting Supabase

    print("  ✅ Versets insérés.")

# ─── Étape 3 : vérification ───────────────────────────────────────────────────

def verify(supabase: Client):
    print("\n[3/3] Vérification...")

    books_count = supabase.table("books").select("id", count=CountMethod.exact).execute().count
    chapters_count = supabase.table("chapters").select("id", count=CountMethod.exact).execute().count
    verses_count = supabase.table("verses").select("id", count=CountMethod.exact).execute().count

    print(f"  Livres    : {books_count} (attendu: 66)")
    print(f"  Chapitres : {chapters_count} (attendu: 1189)")
    print(f"  Versets   : {verses_count} (attendu: ~31102)")

    # Vérification spot: Jean 3:16
    jean316 = (
        supabase.table("verses")
        .select("text_fr, text_en, global_order")
        .eq("global_order", 26136)  # position canonique de Jean 3:16
        .execute()
        .data
    )
    verse_row = jean316[0] if jean316 else None
    if isinstance(verse_row, dict):
        print("\n  Spot check Jean 3:16:")
        print(f"  FR → {verse_row['text_fr']}")
        print(f"  EN → {verse_row['text_en']}")
    else:
        print("  ⚠️  Spot check échoué — vérifie le global_order de Jean 3:16")

    print("\n✅ Population terminée.")

# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("=== GoodWay — Population de la base de données ===\n")

    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

    # On utilise la version FR comme référence pour books et chapters
    print("Téléchargement de la version FR (LSG)...")
    lsg_data = fetch_json(VERSIONS[0]["url"])

    print("Téléchargement de la version EN (KJV)...")
    kjv_data = fetch_json(VERSIONS[1]["url"])

    # Étape 1 : livres et chapitres (structure, indépendante de la langue)
    book_id_map = populate_books_and_chapters(supabase, lsg_data)

    # Étape 2 : versets (une ligne par verset, text_fr + text_en)
    populate_verses(supabase, lsg_data, kjv_data, book_id_map)

    # Étape 3 : vérification
    verify(supabase)


if __name__ == "__main__":
    main()
