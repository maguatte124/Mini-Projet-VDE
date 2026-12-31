# Mini-Projet-VDE : l'API Flask

par Maguatte

Cette API reçoit les séismes envoyés par l'ETL, les contrôle, les enregistre et les publie en JSON.
Les sources, l'ETL et le cours en PDF sont dans la branche
[`projet-etl`](../../tree/projet-etl).

![Architecture du projet](images/architecture-mini-projet-vde.png)

## Récupérer le code

```
git clone -b api-flask https://github.com/maguatte124/Mini-Projet-VDE.git api-flask
cd api-flask
```

## Tutoriel 1 : lancer l'API avec Python, sans Docker

Le plus simple pour découvrir. Il faut Python 3.10 ou plus. Les données vont dans un petit fichier
SQLite : aucune base à installer.

**1. Créer un environnement et installer les bibliothèques**

Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Linux ou macOS :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

**2. Donner les deux réglages et lancer**

Windows (PowerShell) :

```powershell
$env:DATABASE_URL = "sqlite:///vde.db"
$env:API_CLE = "ma-cle"
.venv\Scripts\python -m flask --app app run
```

Linux ou macOS :

```bash
export DATABASE_URL="sqlite:///vde.db" API_CLE="ma-cle"
.venv/bin/python -m flask --app app run
```

L'API répond sur http://localhost:5000/sante avec `{"statut":"ok"}`. Laissez ce terminal ouvert.

**3. Envoyer deux séismes d'exemple**

Dans un second terminal, depuis le même dossier (sous Linux ou macOS, écrivez `curl` au lieu de `curl.exe`) :

```
curl.exe -X POST http://localhost:5000/api/seismes -H "X-API-Key: ma-cle" -H "Content-Type: application/json" --data-binary "@exemples/seismes.json"
```

Réponse attendue :

```json
{"crees":2,"mis_a_jour":0,"reception_id":1,"recus":2}
```

Relancez la même commande : `crees` passe à 0 et `mis_a_jour` à 2. Aucun doublon n'est créé.

**4. Lire les données dans le navigateur**

- http://localhost:5000/api/seismes
- http://localhost:5000/api/seismes?magnitude_min=5
- http://localhost:5000/api/statistiques

`Ctrl + C` arrête l'API.

**5. Pour aller plus loin : PostgreSQL et l'ETL, toujours sans Docker**

Créez une base `api` dans votre PostgreSQL (`CREATE DATABASE api;`), puis relancez l'étape 2 en
changeant seulement les réglages. L'API crée ses tables toute seule.

```powershell
$env:DATABASE_URL = "postgresql+psycopg://postgres@localhost:5432/api"
$env:PGPASSWORD = "votre-mot-de-passe-postgres"
```

Dans votre ETL, l'adresse d'envoi est `http://localhost:5000/api/seismes`, avec la même clé que
`API_CLE`. Les séismes arrivent alors directement de Bronze.

## Tutoriel 2 (facultatif) : tout lancer avec Docker

Docker évite d'installer PostgreSQL et Python, mais demande plus de mémoire.

L'API utilise cette fois PostgreSQL, et l'ETL de la branche `projet-etl` lui envoie de vrais séismes.
Arrêtez d'abord l'API du tutoriel 1, qui occupe le même port.

1. Copiez `modele-env.txt` sous le nom `.env` (Windows : `copy modele-env.txt .env`) et changez les
   valeurs. `API_CLE` doit être la même que dans le `.env` de la branche `projet-etl`.
2. Créez le réseau partagé, si ce n'est pas déjà fait : `docker network create vde`
3. Lancez : `docker compose up -d --build`
4. Vérifiez : http://localhost:5000/sante

Lancez ensuite l'ETL de la branche `projet-etl`. Les séismes arrivent dans les deux minutes sur
http://localhost:5000/api/statistiques.

`docker compose logs api` affiche les messages de l'API. `docker compose down` l'arrête, et
`docker compose down -v` efface aussi ses données.

**Votre ETL tourne hors de Docker ?** Son adresse d'envoi est `http://localhost:5000/api/seismes`.
Depuis un conteneur du réseau `vde`, c'est `http://api:5000/api/seismes`.

## Les routes

| Route | Rôle |
|---|---|
| `POST /api/seismes` | reçoit une liste, en-tête `X-API-Key` obligatoire |
| `GET /api/seismes` | liste paginée, filtres `magnitude_min` et `categorie` |
| `GET /api/seismes/<identifiant>` | un séisme |
| `GET /api/statistiques` | nombre et magnitude maximale par catégorie |
| `GET /sante` | état du service |

| Code | Sens |
|---|---|
| 201 | lot enregistré |
| 400 | le corps n'est pas une liste JSON |
| 401 | clé absente ou fausse |
| 422 | au moins un séisme invalide : tout le lot est refusé, avec le détail |

## Comprendre le code

| Fichier | Rôle |
|---|---|
| `app/__init__.py` | crée l'application, la relie à la base, crée les tables |
| `app/models/seisme.py` | classe `Seisme` : contrôle des données reçues et sortie JSON |
| `app/models/reception.py` | classe `Reception` : un lot envoyé, qui contient plusieurs séismes |
| `app/routes/seismes.py` | les routes |
| `tests/test_api.py` | les tests |

## Lancer les tests

```
.venv\Scripts\python -m pip install pytest
.venv\Scripts\python -m pytest
```

Sous Linux ou macOS, remplacez `.venv\Scripts\python` par `.venv/bin/python`.

## En cas de problème

| Message | Solution |
|---|---|
| `KeyError: 'DATABASE_URL'` | les réglages de l'étape 2 manquent dans ce terminal |
| `401` | la clé envoyée n'est pas celle de `API_CLE` |
| `network vde declared as external, but could not be found` | `docker network create vde` |
| port 5000 déjà utilisé | arrêtez l'autre programme, ou en Python ajoutez `-p 5001`. Sur macOS, c'est souvent AirPlay |
