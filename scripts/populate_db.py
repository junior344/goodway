"""
GoodWay — Script de population de la base de données
Peuple les tables: books, chapters, verses
Sources: Midvash bible-data (domaine public)
  - LSG (Louis Segond 1910) — français
  - KJV (King James Version 1769) — anglais

À lancer UNE SEULE FOIS après avoir créé les tables Supabase.
"""

import json
import time
import urllib.request
from supabase import create_client, Client

# ─── Configuration ────────────────────────────────────────────────────────────

SUPABASE_URL = "https://ton-projet.supabase.co"   # ← remplace
SUPABASE_KEY = "ta-service-role-key"               # ← remplace (service role, pas anon)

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

# ─── Helpers ──────────────────────────────────────────────────────────────────

def fetch_json(url: str) -> dict:
    print(f"  Téléchargement: {url}")
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read())

def chunks(lst: list, n: int):
    """Découpe une liste en sous-listes de taille n."""
    for i in range(0, len(lst), n):
        yield lst[i:i + n]

# ─── Étape 1 : books & chapters (une seule fois, indépendant de la langue) ───

def populate_books_and_chapters(supabase: Client, bible_data: dict):
    print("\n[1/3] Population des livres et chapitres...")

    books_to_insert = []
    chapters_to_insert = []

    for book in bible_data["books"]:
        osis = book["book"]
        if osis not in CANONICAL_ORDER:
            print(f"  ⚠️  Livre inconnu ignoré: {osis}")
            continue

        order_index = CANONICAL_ORDER.index(osis) + 1  # 1-based

        books_to_insert.append({
            "osis_code": osis,
            "name_fr": book.get("name", osis),  # sera mis à jour avec la version FR
            "name_en": book.get("name", osis),  # sera mis à jour avec la version EN
            "testament": TESTAMENT[osis],
            "order_index": order_index,
        })

    # Insertion des livres (upsert pour éviter les doublons si relancé)
    print(f"  Insertion de {len(books_to_insert)} livres...")
    supabase.table("books").upsert(books_to_insert, on_conflict="osis_code").execute()

    # Récupération des IDs insérés
    books_in_db = supabase.table("books").select("id, osis_code").execute().data
    book_id_map = {b["osis_code"]: b["id"] for b in books_in_db}

    # Chapitres
    for book in bible_data["books"]:
        osis = book["book"]
        if osis not in book_id_map:
            continue
        book_id = book_id_map[osis]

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

# ─── Étape 2 : versets (par langue) ──────────────────────────────────────────

def populate_verses(supabase: Client, bible_data: dict, language: str, book_id_map: dict):
    print(f"\n[2/3] Population des versets ({language.upper()})...")

    # Récupération du mapping chapter_id
    chapters_in_db = supabase.table("chapters").select("id, book_id, number").execute().data
    chapter_id_map = {
        (c["book_id"], c["number"]): c["id"]
        for c in chapters_in_db
    }

    verses_to_insert = []
    global_order = 0

    # On parcourt dans l'ordre canonique pour garantir le global_order
    book_data_map = {b["book"]: b for b in bible_data["books"]}

    for osis in CANONICAL_ORDER:
        if osis not in book_data_map or osis not in book_id_map:
            continue

        book = book_data_map[osis]
        book_id = book_id_map[osis]

        for chapter in book["chapters"]:
            chapter_num = chapter["chapter"]
            chapter_id = chapter_id_map.get((book_id, chapter_num))

            if not chapter_id:
                print(f"  ⚠️  Chapitre introuvable: {osis} {chapter_num}")
                continue

            for verse in chapter["verses"]:
                global_order += 1
                verses_to_insert.append({
                    "chapter_id": chapter_id,
                    "number": verse["verse"],
                    "text": verse["text"].strip(),
                    "language": language,
                    "global_order": global_order,
                })

    print(f"  {len(verses_to_insert)} versets à insérer (global_order max: {global_order})...")

    # Insertion par batch de 500
    for i, batch in enumerate(chunks(verses_to_insert, 500)):
        supabase.table("verses").upsert(
            batch, on_conflict="chapter_id,number,language"
        ).execute()
        print(f"  Batch {i+1}/{(len(verses_to_insert)//500)+1} inséré...")
        time.sleep(0.1)  # Évite le rate limiting Supabase

    print(f"  ✅ Versets {language.upper()} insérés.")

# ─── Étape 3 : vérification ───────────────────────────────────────────────────

def verify(supabase: Client):
    print("\n[3/3] Vérification...")

    books_count = supabase.table("books").select("id", count="exact").execute().count
    chapters_count = supabase.table("chapters").select("id", count="exact").execute().count
    verses_fr = supabase.table("verses").select("id", count="exact").eq("language", "fr").execute().count
    verses_en = supabase.table("verses").select("id", count="exact").eq("language", "en").execute().count

    print(f"  Livres    : {books_count} (attendu: 66)")
    print(f"  Chapitres : {chapters_count} (attendu: 1189)")
    print(f"  Versets FR: {verses_fr} (attendu: ~31102)")
    print(f"  Versets EN: {verses_en} (attendu: ~31102)")

    # Vérification spot: Jean 3:16
    jean316 = (
        supabase.table("verses")
        .select("text, global_order")
        .eq("language", "fr")
        .eq("global_order", 26136)  # position canonique de Jean 3:16
        .execute()
        .data
    )
    if jean316:
        print(f"\n  Spot check Jean 3:16 (FR):")
        print(f"  → {jean316[0]['text']}")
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

    # Étape 1 : livres et chapitres (structure, indépendante de la langue)
    book_id_map = populate_books_and_chapters(supabase, lsg_data)

    # Étape 2 : versets FR
    populate_verses(supabase, lsg_data, "fr", book_id_map)

    # Étape 2 : versets EN
    print("\nTéléchargement de la version EN (KJV)...")
    kjv_data = fetch_json(VERSIONS[1]["url"])
    populate_verses(supabase, kjv_data, "en", book_id_map)

    # Étape 3 : vérification
    verify(supabase)


if __name__ == "__main__":
    main()
