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
| Auth | Supabase Auth — Google OAuth + Email/Password |
| Données bibliques | Midvash bible-data (domaine public) — LSG 1910 (FR) + KJV 1769 (EN) |
| Paiement (V2) | RevenueCat — Apple IAP + Google Play Billing |
| Cache (V2) | Redis — notifications push + rate limiting |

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
│   │   ├── book.py                # Entité Book
│   │   ├── user.py                # Entité User (inclut level, choisi à l'onboarding)
│   │   └── streak.py              # Entité Streak
│   └── repositories/
│       ├── verse_repository.py    # Interface IVerseRepository (ABC)
│       ├── book_repository.py     # Interface IBookRepository (ABC)
│       └── user_repository.py     # Interface IUserRepository (ABC)
│
├── use_cases/
│   ├── get_daily_verse.py         # Récupérer le verset du jour
│   ├── get_chapter.py             # Récupérer tous les versets d'un chapitre
│   ├── list_books.py              # Lister les 66 livres
│   ├── get_first_verse_preview.py # Aperçu du 1er verset d'un livre (avant confirmation onboarding)
│   ├── start_onboarding.py        # Créer la progression initiale + fixer le niveau choisi
│   ├── update_streak.py           # Mettre à jour le streak
│   ├── check_plan.py              # Vérifier le statut d'abonnement
│   └── advance_progress.py        # Passer au verset suivant (verset par verset, livre par livre)
│
├── adapters/
│   ├── repositories/
│   │   ├── supabase_verse_repo.py # IVerseRepository → Supabase
│   │   ├── supabase_book_repo.py  # IBookRepository → Supabase
│   │   └── supabase_user_repo.py  # IUserRepository → Supabase
│   └── routers/
│       ├── verse_router.py        # GET /verse/today, GET /verse/chapter, POST /verse/read, GET /verse/:id/explanation
│       ├── book_router.py         # GET /books, GET /books/:id/first-verse
│       ├── auth_router.py         # POST /auth/verify
│       ├── user_router.py         # GET /user/me, POST /user/onboarding, etc.
│       └── pointouch_router.py    # GET/POST /pointouch/pins, /pointouch/journal
│
├── infrastructure/
│   ├── supabase_client.py         # Initialisation client Supabase (service role key)
│   ├── auth.py                    # Vérification JWT Supabase (JWKS/ES256, voir section Authentification)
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

-- Versets (31 102 lignes — text_fr et text_en sur la même ligne)
verses (
  id SERIAL PRIMARY KEY,
  chapter_id INT → chapters(id),
  number INT,
  text_fr TEXT,               -- Louis Segond 1910
  text_en TEXT,               -- King James Version 1769
  global_order INT,           -- 1 à 31102, position absolue dans la Bible
  UNIQUE(chapter_id, number)
)

-- Utilisateurs (lié à auth.users via trigger Supabase)
public.users (
  id UUID PRIMARY KEY,        -- même ID que auth.users
  email TEXT,
  name TEXT,
  avatar_url TEXT,
  language TEXT,              -- 'fr' | 'en', détecté depuis le système (expo-localization)
  level TEXT,                 -- 'never' | 'some' | 'regular', choisi à l'onboarding (étape 1)
  plan TEXT,                  -- 'trial' | 'premium' | 'free'
  trial_started_at TIMESTAMP,
  plan_expires_at TIMESTAMP,
  current_streak INT DEFAULT 0,
  longest_streak INT DEFAULT 0,
  last_read_at TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW(),
  deleted_at TIMESTAMP        -- soft delete RGPD
)

-- Progression de lecture — une seule ligne par utilisateur (UNIQUE sur user_id,
-- upsert dans StartOnboarding pour permettre de relancer l'onboarding sans erreur)
user_progress (
  id SERIAL PRIMARY KEY,
  user_id UUID → users(id) UNIQUE,
  current_verse_id INT → verses(id),
  start_verse_id INT → verses(id),
  started_at TIMESTAMP DEFAULT NOW()
)

-- Versets épinglés par l'utilisateur (section Pointouch)
pinned_verses (
  id SERIAL PRIMARY KEY,
  user_id UUID → users(id),
  verse_id INT → verses(id),
  pinned_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(user_id, verse_id)   -- un verset épinglé une seule fois par user
)

-- Notes personnelles par verset (section Pointouch)
journal_entries (
  id SERIAL PRIMARY KEY,
  user_id UUID → users(id),
  verse_id INT → verses(id),
  content TEXT,
  created_at TIMESTAMP DEFAULT NOW()
)
```

### Relations

```
books → chapters → verses
                      ↓
users → user_progress    (où j'en suis)
users → pinned_verses    (mes versets épinglés)
users → journal_entries  (mes notes personnelles)
```

---

## Logique d'abonnement

```
trial actif   → plan = 'trial' ET NOW() < trial_started_at + 30 jours
premium actif → plan = 'premium' ET NOW() < plan_expires_at
bloqué        → tout autre cas → paywall dans l'app
```

> "Bloqué" ne coupe pas tout côté app : lecture du verset du jour, chapitre complet et suivi de progression restent disponibles sans condition. Seuls "Approfondir ce verset" et le journal Pointouch sont réservés au plan actif (`GET /user/me` → `plan_status`, voir `use_cases/check_plan.py`).

---

## Logique de streak

```
last_read_at est NULL               → new_streak = 1 (premier jour)
diff(aujourd'hui, last_read_at) = 0 → déjà lu aujourd'hui, rien ne change
diff(aujourd'hui, last_read_at) = 1 → new_streak = current_streak + 1
diff(aujourd'hui, last_read_at) > 1 → new_streak = 1 (série cassée)
```

---

## Logique de langue

La langue est détectée automatiquement depuis le système au premier lancement via `expo-localization` :

```javascript
const lang = Localization.locale.startsWith('fr') ? 'fr' : 'en';
```

- Si la langue système commence par `fr` → `language = 'fr'` → `text_fr` affiché
- Sinon → `language = 'en'` → `text_en` affiché
- L'utilisateur peut changer manuellement depuis son profil

---

## Endpoints

| Méthode | Route | Description |
|---|---|---|
| `POST` | `/auth/verify` | Vérifie le JWT Supabase |
| `GET` | `/books` | Liste des 66 livres (id, noms FR/EN, testament, ordre canonique) |
| `GET` | `/books/{book_id}/first-verse` | Aperçu du 1er verset d'un livre (référence + texte, lecture seule — utilisé par l'écran de confirmation de l'onboarding) |
| `POST` | `/user/onboarding` | Termine l'onboarding : crée la progression de lecture (1er verset du livre choisi) et fixe `users.level` — body `{level, book_id}` |
| `GET` | `/verse/today` | Verset du jour selon la progression + langue (réponse enrichie avec `book_name_fr`/`book_name_en`/`chapter_number`) |
| `GET` | `/verse/chapter/{chapter_id}` | Tous les versets d'un chapitre, avec la référence livre/chapitre |
| `POST` | `/verse/read` | Marquer le verset comme lu (avance la progression verset par verset — passe au livre suivant automatiquement via `global_order` — + met à jour le streak) |
| `GET` | `/verse/{id}/explanation?language=fr` | "Approfondir ce verset" (IA) — contexte historique, sens théologique, application pratique. Réservé au plan actif (`403` sinon). Généré une seule fois par verset/langue puis mis en cache dans `verse_explanations` — les appels suivants ne retouchent jamais l'API Claude |
| `GET` | `/user/me` | Profil et statut d'abonnement |
| `PATCH` | `/user/language` | Changer la langue de l'utilisateur |
| `PATCH` | `/user/push-token` | Enregistre le token Expo Push de l'appareil — body `{push_token}` |
| `GET` | `/user/streak` | Données de streak actuelles |
| `DELETE` | `/user/me` | Soft delete du compte (RGPD) |
| `POST` | `/notifications/streak-reminders?variant=morning\|evening\|last_call` | Déclenché par cron sur le VPS (3x/jour), pas par l'app — envoie un rappel de série aux utilisateurs n'ayant pas encore lu aujourd'hui. Protégé par `INTERNAL_NOTIFICATIONS_SECRET` |
| `POST` | `/pointouch/pins` | Épingler un verset |
| `DELETE` | `/pointouch/pins/{verse_id}` | Désépingler un verset |
| `GET` | `/pointouch/pins` | Liste des versets épinglés |
| `POST` | `/pointouch/journal` | Créer une note de journal |
| `GET` | `/pointouch/journal` | Liste des entrées de journal |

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
```

> ⚠️ Utiliser la **service role key** (pas la clé `anon`) — le backend s'en sert pour toutes les requêtes DB (bypass RLS) et pour vérifier les JWT via le JWKS du projet (voir section Authentification). Aucun secret JWT à configurer : les tokens Supabase sont signés en ES256 (clé asymétrique), vérifiés via `/auth/v1/.well-known/jwks.json`, pas un secret partagé.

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
  text_fr TEXT NOT NULL,
  text_en TEXT NOT NULL,
  global_order INT NOT NULL,
  UNIQUE(chapter_id, number)
);

CREATE TABLE public.users (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT,
  name TEXT,
  avatar_url TEXT,
  language TEXT CHECK (language IN ('fr', 'en')) DEFAULT 'fr',
  level TEXT CHECK (level IN ('never', 'some', 'regular')),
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
  user_id UUID UNIQUE REFERENCES public.users(id) ON DELETE CASCADE,
  current_verse_id INT REFERENCES verses(id),
  start_verse_id INT REFERENCES verses(id),
  started_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE pinned_verses (
  id SERIAL PRIMARY KEY,
  user_id UUID REFERENCES public.users(id) ON DELETE CASCADE,
  verse_id INT REFERENCES verses(id) ON DELETE CASCADE,
  pinned_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(user_id, verse_id)
);

CREATE TABLE journal_entries (
  id SERIAL PRIMARY KEY,
  user_id UUID REFERENCES public.users(id) ON DELETE CASCADE,
  verse_id INT REFERENCES verses(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW()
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

-- RLS : chaque utilisateur ne voit que ses propres données
ALTER TABLE pinned_verses ENABLE ROW LEVEL SECURITY;
CREATE POLICY "user sees own pins" ON pinned_verses
  USING (auth.uid() = user_id);

ALTER TABLE journal_entries ENABLE ROW LEVEL SECURITY;
CREATE POLICY "user sees own journal" ON journal_entries
  USING (auth.uid() = user_id);
```

### 5. Peupler la base de données

```bash
python scripts/populate_db.py
```

Ce script télécharge les 31 102 versets depuis Midvash (LSG 1910 en français + KJV 1769 en anglais) et insère `text_fr` et `text_en` sur chaque ligne. **À lancer une seule fois.**

Résultat attendu :
```
✅ 66 livres
✅ 1189 chapitres
✅ 31 102 versets (text_fr + text_en par ligne)
```

### 6. Lancer l'API

```bash
uvicorn main:app --reload --host 0.0.0.0
```

`--host 0.0.0.0` est nécessaire pour que l'app mobile (Expo Go / dev client) sur un téléphone physique puisse joindre l'API via l'IP locale de la machine (ex: `http://192.168.x.x:8000`) — sans ça, uvicorn n'écoute que sur `127.0.0.1` et seul le simulateur/l'émulateur sur la même machine peut s'y connecter.

L'API est disponible sur `http://localhost:8000` (et `http://<ton-ip-locale>:8000` depuis un autre appareil du même réseau).  
Documentation Swagger : `http://localhost:8000/docs`

> Dans `goodway-app/.env`, `EXPO_PUBLIC_API_URL` doit pointer vers cette même IP locale (ex: `http://192.168.x.x:8000`), pas `localhost` — depuis le téléphone, `localhost` désignerait le téléphone lui-même, pas ta machine.

---

## Authentification

**Google OAuth (natif) + Email/Password.**

Le flow est entièrement géré par Supabase Auth, `POST /auth/verify` est agnostique du provider (`use_cases/verify_auth.py` ne lit que `sub`/`email`/`user_metadata` du JWT) :
1. L'app mobile obtient une session Supabase — soit via `signInWithIdToken({ provider: 'google', token })` (idToken natif Google), soit via `signInWithPassword` / `signUp` (email/password)
2. FastAPI vérifie le JWT de cette session sur chaque requête protégée via `POST /auth/verify`
3. Le trigger `handle_new_user` (et, en filet de sécurité, `VerifyAuth.execute`) crée automatiquement la ligne dans `public.users`

> La configuration Google Cloud (Client ID + SHA-1 Android) est à faire lors du développement du frontend React Native.
> Le provider Email doit être activé dans Supabase Dashboard → Authentication → Providers → Email (actif par défaut sur un nouveau projet). Le mot de passe n'est jamais stocké ni vu par `goodway-backend` : Supabase le gère entièrement dans son schéma interne `auth.users`.

**Vérification du JWT** (`infrastructure/auth.py`) : les projets Supabase récents signent les tokens de session en **ES256** (clé asymétrique), pas avec un secret HS256 partagé. `decode_supabase_jwt` récupère la clé publique via `PyJWKClient` pointé sur `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` (mise en cache automatique, 5 min par défaut) plutôt que de vérifier avec un secret statique — d'où l'absence de `SUPABASE_JWT_SECRET` dans `.env`. Si Supabase Dashboard → Project Settings → API affiche encore un ancien projet en HS256 legacy, adapter `algorithms=["ES256"]` en conséquence.

Récupération de mot de passe (côté frontend, `goodway-app`) : `resetPasswordForEmail` + deep link `goodway://reset-password` (PKCE) — aucune route backend dédiée, tout est géré par Supabase Auth directement.

---

## Configuration RevenueCat

Les achats eux-mêmes sont gérés côté app (SDK `react-native-purchases`, voir README `goodway-app`). Le backend n'a qu'un rôle : recevoir les événements RevenueCat (achat, renouvellement, expiration) et mettre à jour `users.plan` / `users.plan_expires_at` en conséquence — c'est la seule source de vérité fiable pour `CheckPlan` (le statut d'entitlement côté client ne doit jamais être utilisé seul pour débloquer une fonctionnalité).

**Étapes manuelles** (comptes externes que je ne peux pas créer à ta place) :

1. **App Store Connect** (compte Apple Developer, 99$/an) → créer l'app → In-App Purchases → un abonnement auto-renouvelable (ex: `goodway_premium_monthly`)
2. **Google Play Console** (25$ one-time) → créer l'app → Monetization → Subscriptions → un abonnement équivalent
3. **RevenueCat Dashboard** ([app.revenuecat.com](https://app.revenuecat.com)) → créer un projet → connecter les deux stores (clés API App Store Connect / Google Play) → créer un **Entitlement** (ex: `premium`) → créer une **Offering** avec les produits ci-dessus
4. **RevenueCat Dashboard → Project Settings → Webhooks** :
   - URL : `https://api.godofway.com/webhooks/revenuecat` (backend déployé, voir section "Déploiement" ci-dessous)
   - Authorization header value : génère une valeur secrète (ex: `openssl rand -hex 32`) → colle-la ici ET dans `REVENUECAT_WEBHOOK_SECRET`
5. Remplir `.env` : `REVENUECAT_WEBHOOK_SECRET` (voir `.env.example`)

**Endpoint** : `POST /webhooks/revenuecat` (`adapters/routers/webhook_router.py`) — vérifie le header `Authorization: Bearer <REVENUECAT_WEBHOOK_SECRET>`, puis `use_cases/handle_revenuecat_webhook.py` met à jour l'abonnement pour les événements `INITIAL_PURCHASE`/`RENEWAL`/`PRODUCT_CHANGE`/`UNCANCELLATION`/`NON_RENEWING_PURCHASE`. Les événements `EXPIRATION`/`CANCELLATION` ne font rien : `CheckPlan` compare déjà `plan_expires_at` à la date du jour, l'accès se coupe tout seul sans avoir à repasser `plan` à `"free"`.

> Tant que `REVENUECAT_WEBHOOK_SECRET` n'est pas configuré, le endpoint refuse toute requête (401) — sûr par défaut, pas de risque qu'un appel non authentifié modifie un abonnement.

---

## Déploiement

**Prod** : `https://api.godofway.com` — VPS Hostinger KVM2 (`72.60.88.201`), Ubuntu 24.04.

**Pipeline** (`.github/workflows/ci.yml`) à chaque push/PR :
1. `test` — `ruff check .` puis `pytest -q`
2. `docker-build` — vérifie que l'image se build (`docker build .`)

Puis, uniquement sur un push sur `main` (jamais sur une PR) :

3. `push-image` — build l'image et la pousse sur `ghcr.io/junior344/goodway-backend:latest` (+ tag `:<sha>`). Package public (aucun secret dans l'image, les credentials viennent de `.env` sur le VPS à l'exécution).
4. `deploy` — se connecte en SSH au VPS (utilisateur dédié `deploy`, pas `root`) et lance `docker compose pull && docker compose up -d` dans `/opt/goodway-backend`.

**Sur le VPS** :
- `/opt/goodway-backend/docker-compose.yml` + `/opt/goodway-backend/.env` (real `SUPABASE_URL`/`SUPABASE_SERVICE_KEY`/`REVENUECAT_WEBHOOK_SECRET`, jamais commité)
- nginx fait le reverse proxy `api.godofway.com` → `localhost:8000`, HTTPS via Let's Encrypt (renouvellement auto par certbot)
- Le VPS héberge aussi un autre projet (`pockit-api`, arrêté/mort mais pas supprimé) et un bot Discord (`discord-bot.service`, actif, indépendant) — sans lien avec goodway-backend

**Secrets GitHub Actions** (Settings → Secrets and variables → Actions) : `VPS_HOST`, `VPS_USER` (`deploy`), `VPS_SSH_KEY` (clé privée dédiée, différente de l'accès admin `root`).

**Pour redéployer manuellement** (sans passer par un push) :
```bash
ssh deploy@72.60.88.201
cd /opt/goodway-backend && docker compose pull && docker compose up -d
```

---

## Rappels de série (notifications push)

Pas de file de tâches (Redis, Celery...) — volontairement simple : un **cron système sur le VPS** appelle un endpoint protégé 3 fois par jour, qui interroge Supabase pour la liste des utilisateurs à notifier et envoie via l'API Expo Push.

```
cron (VPS, 3x/jour) → POST /notifications/streak-reminders?variant=... (secret) → SendStreakReminders
    → user_repo.list_for_streak_reminder()  # push_token non-null, pas lu aujourd'hui (UTC), pas supprimé
    → pour chacun : ExpoPushNotifier.send(...)  → https://exp.host/--/api/v2/push/send
    → si "DeviceNotRegistered" → push_token effacé (jamais retenté)
```

- Le ton du message dépend du créneau (`morning` doux → `evening` direct → `last_call` factuel, "minuit approche") **et** de si l'utilisateur a déjà une série en cours (`current_streak > 0`) ou repart de zéro. Voir `use_cases/send_streak_reminders.py`.
- Comparaison "déjà lu aujourd'hui" en UTC (comme le reste de la logique de streak, voir `update_streak.py`) — pas de fuseau horaire par utilisateur.
- L'app enregistre le token via `PATCH /user/push-token` dès la connexion (voir `goodway-app/lib/pushNotifications.ts`) — pas de token tant que l'utilisateur n'a pas accepté les notifications ou tourne dans Expo Go.

**Crontab sur le VPS** (`crontab -e`, utilisateur `deploy`) :

```cron
0 10 * * * curl -s -X POST "https://api.godofway.com/notifications/streak-reminders?variant=morning"   -H "Authorization: Bearer $INTERNAL_NOTIFICATIONS_SECRET"
0 18 * * * curl -s -X POST "https://api.godofway.com/notifications/streak-reminders?variant=evening"   -H "Authorization: Bearer $INTERNAL_NOTIFICATIONS_SECRET"
30 21 * * * curl -s -X POST "https://api.godofway.com/notifications/streak-reminders?variant=last_call" -H "Authorization: Bearer $INTERNAL_NOTIFICATIONS_SECRET"
```

(Heures UTC — le VPS tourne en UTC ; à ajuster si l'heure système change.)

---

## Roadmap

### V1 — Les fondations (3 mois)

Objectif : une app qui tourne de bout en bout. Un utilisateur peut s'inscrire, configurer son parcours, lire son verset du jour et suivre sa progression.

**Backend**

- [x] Structure Clean Architecture
- [x] Tables Supabase créées (books, chapters, verses, users, user_progress, pinned_verses, journal_entries)
- [x] Trigger handle_new_user
- [x] RLS sur pinned_verses et journal_entries
- [x] Script de population DB (Midvash LSG + KJV — text_fr + text_en)
- [x] Vérification JWT Supabase (`POST /auth/verify`, ES256/JWKS)
- [x] Endpoint verset du jour (`GET /verse/today`, enrichi avec la référence livre/chapitre)
- [x] Logique de progression (`POST /verse/read`) — verset par verset, passage au livre suivant automatique
- [x] Logique de streak (calcul + mise à jour)
- [x] Vérification du plan (trial / premium / bloqué)
- [x] Endpoint chapitre complet (`GET /verse/chapter/{id}`)
- [x] Endpoints Pointouch (épinglés + journal)
- [x] Endpoints profil (`GET /user/me`, `PATCH /user/language`, `DELETE /user/me`)
- [x] Endpoints onboarding (`GET /books`, `GET /books/{id}/first-verse`, `POST /user/onboarding`) — création de la progression initiale, jusque-là seul point manquant pour que le suivi de lecture fonctionne de bout en bout

**Frontend — Auth + Onboarding**

- [x] Écran de connexion Google OAuth
- [x] Écran email/password (connexion + création de compte, avec nom requis à l'inscription)
- [x] Récupération de compte (mot de passe oublié, deep link + PKCE)
- [x] Détection automatique de la langue système (expo-localization) — appliquée jusqu'à la fin de l'onboarding, remplacée ensuite par le choix manuel (Tab Profil)
- [x] Onboarding 4 étapes (niveau → testament → livre → confirmation), branché sur les vraies données — recommande toujours Ancien Testament + Genèse (popup si l'utilisateur choisit autre chose)
- [x] Saisie de carte bancaire simulée (sans vrai paiement)
- [x] Attribution automatique du plan `trial` à l'inscription

**Frontend — App + Finitions**

- [x] Tab Aujourd'hui — verset du jour, bottom sheet chapitre, bouton "Marquer comme lu", icônes épingle/stylo (Pointouch), animation d'intro streak (7 flammes) — tous branchés
- [x] Tab Parcours (livre en cours, chapitre:verset, barre de progression globale, streak actuel/record, date de début — toutes réelles)
- [x] Tab Pointouch (versets épinglés + journal spirituel — contexte partagé avec Aujourd'hui, filtres, verrou Premium si le plan est bloqué)
- [x] Tab Profil (dark mode, langue, suppression de compte — tous branchés)
- [x] Paywall si plan bloqué — pas un gate global : "Approfondir ce verset" et le journal Pointouch redirigent vers `/paywall` si `plan_status` est bloqué, la lecture reste toujours accessible
- [x] Micro-interactions (bottom sheet ✓, flamme streak ✓, barre de progression animée ✓, épinglage ✓)
- [x] États vides pour tous les écrans (composant `EmptyState` sur Aujourd'hui, Parcours, Pointouch)
- [x] Soft delete RGPD (`DELETE /user/me`, confirmation avant l'appel côté app)
- [ ] Tests Expo Go iOS + Android
- [ ] Screenshots portfolio

---

### V2 — Monétisation réelle + IA + Langues

Objectif : transformer l'app en produit viable avec de vrais revenus et des fonctionnalités qui fidélisent.

**Paiement réel**

- [x] Webhook `POST /webhooks/revenuecat` → mise à jour automatique du `plan`/`plan_expires_at` dans Supabase (code prêt, teste par événements simulés — nécessite un backend déployé publiquement + les comptes App Store Connect/Google Play/RevenueCat pour fonctionner réellement, voir section Configuration RevenueCat)
- [x] Intégration RevenueCat côté app — `card.tsx` branché sur `usePurchases` (offres, achat, restauration réels via `react-native-purchases`), testable dès maintenant avec la clé Test Store (`EXPO_PUBLIC_REVENUECAT_TEST_STORE_KEY`, pas de comptes stores requis) ; reste : créer l'Offering/produits dans le Dashboard RevenueCat, et un dev client (Expo Go ne supporte pas le module natif)
- [ ] Écran d'abonnement natif (Apple Pay / Google Pay)
- [ ] Gestion des renouvellements, échecs de paiement et résiliations

**IA — "Approfondir ce verset"**

- [x] Bouton "Approfondir ce verset" sur l'écran Aujourd'hui — branché
- [x] Appel Claude API (`claude-opus-5`) avec prompt spécialisé (contexte historique, sens théologique, application pratique), voir `adapters/services/anthropic_verse_explainer.py`
- [x] Mise en cache des explications dans Supabase — un verset/langue n'est jamais expliqué deux fois par l'IA, `use_cases/get_verse_explanation.py`
- [x] Table `verse_explanations` (`verse_id`, `language`, `content`, `generated_at`, unique par `verse_id`+`language`) — `migrations/0005_add_verse_explanations.sql`
- [ ] Nécessite `ANTHROPIC_API_KEY` dans `.env` (console.anthropic.com) — sans ça l'endpoint échoue en 500

**Notifications push**

- [x] Rappel de série 3x/jour si le verset du jour n'a pas été lu — pas de file Redis, juste un cron VPS + `POST /notifications/streak-reminders` (voir section "Rappels de série" ci-dessous). Ton de plus en plus direct sur la journée, jamais culpabilisant (texte factuel : temps restant)
- [ ] Rappels calés sur l'horloge locale de l'utilisateur — pas de réglage manuel, l'app ne doit rien demander à l'utilisateur. Actuellement les 3 créneaux sont en UTC fixe, donc décalés pour tout utilisateur hors Europe : il faut stocker le fuseau horaire (offset) à l'inscription/connexion et adapter l'heure d'envoi par utilisateur
- [ ] Notification de félicitations aux milestones de streak (7, 30, 100 jours)

**Langues supplémentaires**

- [ ] Néerlandais (NBG51 — domaine public)
- [ ] Ajout des colonnes `text_es` et `text_nl` dans la table `verses`
- [ ] Mise à jour du script populate_db.py pour les nouvelles langues
- [ ] Mise à jour du CHECK constraint dans `users.language`

**Auth Email/Password**

- [x] Activation de l'auth Email/Password dans Supabase (à vérifier côté Dashboard si désactivée manuellement — actif par défaut)
- [x] Écran "mot de passe oublié" (`forgot-password.tsx` + `reset-password.tsx`)
- [x] Écran de création de compte par email (frontend, `app/(auth)/email.tsx`)

**Améliorations Pointouch**

- [ ] Export PDF du journal spirituel
- [ ] Recherche dans les notes et versets épinglés
- [ ] Statistiques de lecture détaillées (livres lus, jours actifs par mois)

---

### V3 — Pointouch avancé + Publication stores

Objectif : ouvrir l'app à une dimension sociale sobre, publier sur les stores officiels et stabiliser pour une base d'utilisateurs réelle.

**Publication App Store + Google Play**

- [ ] Build de production via EAS Build (Expo Application Services)
- [ ] Génération du certificat de signature Android (keystore)
- [ ] Génération du certificat iOS (Apple Developer Program — 99$/an)
- [ ] Soumission App Store Connect + révision Apple
- [ ] Soumission Google Play Console + révision Google
- [ ] Page store : screenshots, description FR/EN, icône finale

**Améliorations Pointouch (V3)**

- [ ] Partage de série en story (Instagram) : carte générée à la milestone atteinte ("2 semaines sans coupure 🔥") — priorité, plus intéressant que les stats
- [ ] Partage d'un verset en story/à des amis (image générée, sans exposer le journal)
- [ ] Export PDF du journal spirituel complet (résumé illustré du parcours)
- [ ] Recherche full-text dans les notes et versets épinglés
- [ ] Rappels personnalisés liés aux versets épinglés ("Relis ce verset dans 7 jours")

**Plans de lecture thématiques**

- [ ] Plans alternatifs au parcours chronologique (ex: "La vie de Jésus", "Les Psaumes en 30 jours")
- [ ] Nouvelle table `reading_plans` avec les versets dans l'ordre du plan
- [ ] L'utilisateur peut switcher entre son parcours principal et un plan thématique

**Langues supplémentaires (V3)**

- [ ] Espagnol (RVR1960 — domaine public) — repoussé de V2 à V3, marché potentiellement plus gros que l'anglais, coût technique faible (même mécanique que fr/en)
- [ ] Ajout de la colonne `text_es` dans la table `verses`
- [ ] Mise à jour du script `populate_db.py` et du CHECK constraint sur `users.language`

**Améliorations techniques**

- [ ] Cache Redis pour les versets populaires
- [ ] Rate limiting sur les endpoints publics
- [ ] Monitoring avec Sentry (erreurs frontend + backend)
- [ ] Tests automatisés (pytest pour FastAPI, Jest pour React Native)
- [x] CI/CD avec GitHub Actions — lint (ruff) + tests à chaque push/PR, build+push de l'image sur ghcr.io et déploiement automatique sur le VPS Hostinger (`api.godofway.com`, HTTPS via Let's Encrypt) à chaque merge sur `main`

---

## Projet lié

- **goodway-app** — Application mobile React Native (Expo) : [github.com/ton-username/goodway-app](https://github.com/ton-username/goodway-app)

---

## Licence

Projet personnel — non licencié pour la redistribution.  
Données bibliques : domaine public (LSG 1910, KJV 1769) via [Midvash bible-data](https://github.com/midvash/bible-data).