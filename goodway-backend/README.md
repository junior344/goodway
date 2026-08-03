# GoodWay — Backend

> API REST du projet GoodWay, une application mobile de lecture biblique chronologique.  
> Un verset par jour, dans l'ordre, avec suivi de progression et système de streak.

---

## Stack technique

| Couche | Technologie |
|---|---|
| API | FastAPI (Python 3.12) |
| Base de données | Supabase (PostgreSQL + Auth + RLS) |
| Architecture | Clean Architecture |
| Données bibliques | Midvash bible-data (domaine public) — LSG (FR) + KJV (EN) |

---

## Architecture

Ce projet suit les principes de la **Clean Architecture** : les couches internes ne dépendent jamais des couches externes. Le domaine métier est complètement isolé de Supabase, FastAPI, ou tout autre outil externe.

```
domain/          ← entités et interfaces abstraites (ne dépend de rien)
use_cases/       ← règles métier (dépend uniquement de domain/)
adapters/        ← implémentations concrètes (Supabase, routers FastAPI)
infrastructure/  ← configuration, connexions externes
scripts/         ← scripts one-shot (population DB)
```

### Flux d'une requête

```
Client mobile
    ↓
Router FastAPI (adapters/routers/)
    ↓
Use case (use_cases/)
    ↓
Interface repository (domain/repositories/)
    ↓
Implémentation Supabase (adapters/repositories/)
    ↓
Supabase (PostgreSQL)
```

---

## Structure du projet

```
goodway-backend/
│
├── domain/
│   ├── entities/
│   │   ├── verse.py               # Entité Verse
│   │   ├── user.py                # Entité User
│   │   └── streak.py              # Entité Streak
│   └── repositories/
│       ├── verse_repository.py    # Interface IVerseRepository (ABC)
│       └── user_repository.py     # Interface IUserRepository (ABC)
│
├── use_cases/
│   ├── get_daily_verse.py         # Récupérer le verset du jour
│   ├── update_streak.py           # Mettre à jour le streak
│   ├── check_plan.py              # Vérifier le statut d'abonnement
│   └── advance_progress.py       # Passer au verset suivant
│
├── adapters/
│   ├── repositories/
│   │   ├── supabase_verse_repo.py # IVerseRepository → Supabase
│   │   └── supabase_user_repo.py  # IUserRepository → Supabase
│   └── routers/
│       ├── verse_router.py        # GET /verse/today, GET /verse/chapter
│       └── auth_router.py         # POST /auth/verify
│
├── infrastructure/
│   ├── supabase_client.py         # Initialisation client Supabase
│   └── settings.py                # Variables d'environnement (Pydantic Settings)
│
├── scripts/
│   └── populate_db.py             # Script one-shot : peuple books/chapters/verses
│
├── main.py                        # Point d'entrée FastAPI
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Schéma de la base de données

```sql
-- Livres de la Bible (66 livres)
books (
  id SERIAL PRIMARY KEY,
  osis_code TEXT UNIQUE,      -- ex: "Gen", "John", "Rev"
  name_fr TEXT,
  name_en TEXT,
  testament TEXT,             -- 'old' | 'new'
  order_index INT UNIQUE      -- 1 à 66, ordre canonique
)

-- Chapitres (1189 chapitres)
chapters (
  id SERIAL PRIMARY KEY,
  book_id INT → books(id),
  number INT,
  UNIQUE(book_id, number)
)

-- Versets (31 102 × 2 langues = ~62 204 lignes)
verses (
  id SERIAL PRIMARY KEY,
  chapter_id INT → chapters(id),
  number INT,
  text TEXT,
  language TEXT,              -- 'fr' | 'en'
  global_order INT,           -- 1 à 31102, position absolue dans la Bible
  UNIQUE(chapter_id, number, language)
)

-- Utilisateurs (lié à auth.users via trigger Supabase)
public.users (
  id UUID PRIMARY KEY,        -- même ID que auth.users
  email TEXT,
  name TEXT,
  avatar_url TEXT,
  language TEXT,              -- 'fr' | 'en', détecté depuis le système
  plan TEXT,                  -- 'trial' | 'premium' | 'free'
  trial_started_at TIMESTAMP,
  plan_expires_at TIMESTAMP,
  current_streak INT DEFAULT 0,
  longest_streak INT DEFAULT 0,
  last_read_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW(),
  deleted_at TIMESTAMP        -- soft delete RGPD
)

-- Progression de lecture
user_progress (
  id SERIAL PRIMARY KEY,
  user_id UUID → users(id),
  current_verse_id INT → verses(id),
  start_verse_id INT → verses(id),
  started_at TIMESTAMP DEFAULT NOW()
)
```

---

## Logique d'abonnement

```
trial actif   → plan = 'trial' ET NOW() < trial_started_at + 30 jours
premium actif → plan = 'premium' ET NOW() < plan_expires_at
bloqué        → tout autre cas → paywall dans l'app
```

---

## Endpoints principaux

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/verse/today` | Verset du jour selon la progression + langue |
| `GET` | `/verse/chapter/{chapter_id}` | Tous les versets d'un chapitre |
| `POST` | `/verse/read` | Marquer le verset comme lu (avance la progression) |
| `GET` | `/user/me` | Profil et statut d'abonnement |
| `POST` | `/auth/verify` | Vérifie le JWT Supabase |

---

## Installation

### Prérequis

- Python 3.12+
- Un projet Supabase créé sur [supabase.com](https://supabase.com)

### 1. Cloner le repo

```bash
git clone https://github.com/ton-username/goodway-backend.git
cd goodway-backend
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configurer les variables d'environnement

```bash
cp .env.example .env
```

Remplir `.env` :

```env
SUPABASE_URL=https://ton-projet.supabase.co
SUPABASE_SERVICE_KEY=ta-service-role-key
SUPABASE_JWT_SECRET=ton-jwt-secret
```

> ⚠️ Utiliser la **service role key** (pas la clé `anon`) pour le script de population.  
> Pour l'API en production, utiliser la clé `anon` + RLS.

### 4. Créer les tables Supabase

Exécuter ce SQL dans l'éditeur SQL de Supabase :

```sql
CREATE TABLE books (
  id SERIAL PRIMARY KEY,
  osis_code TEXT UNIQUE NOT NULL,
  name_fr TEXT,
  name_en TEXT,
  testament TEXT CHECK (testament IN ('old', 'new')),
  order_index INT UNIQUE NOT NULL
);

CREATE TABLE chapters (
  id SERIAL PRIMARY KEY,
  book_id INT REFERENCES books(id) ON DELETE CASCADE,
  number INT NOT NULL,
  UNIQUE(book_id, number)
);

CREATE TABLE verses (
  id SERIAL PRIMARY KEY,
  chapter_id INT REFERENCES chapters(id) ON DELETE CASCADE,
  number INT NOT NULL,
  text TEXT NOT NULL,
  language TEXT CHECK (language IN ('fr', 'en')) NOT NULL,
  global_order INT NOT NULL,
  UNIQUE(chapter_id, number, language)
);

CREATE TABLE public.users (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT,
  name TEXT,
  avatar_url TEXT,
  language TEXT CHECK (language IN ('fr', 'en')) DEFAULT 'fr',
  plan TEXT CHECK (plan IN ('trial', 'premium', 'free')) DEFAULT 'trial',
  trial_started_at TIMESTAMPTZ DEFAULT NOW(),
  plan_expires_at TIMESTAMPTZ,
  current_streak INT DEFAULT 0,
  longest_streak INT DEFAULT 0,
  last_read_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  deleted_at TIMESTAMPTZ
);

CREATE TABLE user_progress (
  id SERIAL PRIMARY KEY,
  user_id UUID REFERENCES public.users(id) ON DELETE CASCADE,
  current_verse_id INT REFERENCES verses(id),
  start_verse_id INT REFERENCES verses(id),
  started_at TIMESTAMPTZ DEFAULT NOW()
);

-- Trigger : créer automatiquement un profil public.users à l'inscription
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, email, name, avatar_url)
  VALUES (
    NEW.id,
    NEW.email,
    NEW.raw_user_meta_data->>'full_name',
    NEW.raw_user_meta_data->>'avatar_url'
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
```

### 5. Peupler la base de données

```bash
python scripts/populate_db.py
```

Ce script télécharge les 31 102 versets depuis Midvash (LSG en français + KJV en anglais) et les insère dans Supabase. **À lancer une seule fois.**

Résultat attendu :
```
✅ 66 livres
✅ 1189 chapitres
✅ ~31 102 versets FR (LSG)
✅ ~31 102 versets EN (KJV)
```

### 6. Lancer l'API

```bash
uvicorn main:app --reload
```

L'API est disponible sur `http://localhost:8000`.  
Documentation Swagger : `http://localhost:8000/docs`

---

## Roadmap V1

- [x] Script de population DB (Midvash LSG + KJV)
- [ ] Authentification JWT (Google OAuth + Email)
- [ ] Endpoint verset du jour
- [ ] Logique de progression
- [ ] Système de streak
- [ ] Vérification du plan (trial / premium / bloqué)
- [ ] Endpoint chapitre complet

---

## Projet lié

- **goodway-app** — Application mobile React Native (Expo) : [github.com/ton-username/goodway-app](https://github.com/ton-username/goodway-app)

---

## Licence

Projet personnel — non licencié pour la redistribution.  
Données bibliques : domaine public (LSG 1910, KJV 1769) via [Midvash bible-data](https://github.com/midvash/bible-data).
