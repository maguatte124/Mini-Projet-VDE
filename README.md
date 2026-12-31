# Mini-Projet-VDE

par Maguatte

Récupérer des données sur le Web, les ranger dans PostgreSQL selon l'architecture médaillon, puis
les envoyer à une API. L'exemple porte sur les séismes, avec des données publiques, gratuites et
sans clé.

**Le cours complet est dans [Mini-Projet-VDE.pdf](Mini-Projet-VDE.pdf).**

![Architecture du projet](images/architecture-mini-projet-vde.png)

## Les deux branches

| Branche | Contenu |
|---|---|
| [`projet-etl`](../../tree/projet-etl) (ici) | les sources, l'ETL, les requêtes SQL du médaillon, le PDF |
| [`api-flask`](../../tree/api-flask) | le code de l'API Flask et le tutoriel pour la lancer |

Pour avoir les deux sur votre machine, dans deux dossiers :

```
git clone -b projet-etl https://github.com/maguatte124/Mini-Projet-VDE.git projet-etl
git clone -b api-flask https://github.com/maguatte124/Mini-Projet-VDE.git api-flask
```

## Ce que contient cette branche

| Dossier | Rôle |
|---|---|
| [`sources/`](sources) | les deux sources : séismes et documents, avec un exemple de données |
| [`etl/`](etl) | ce que l'ETL doit faire, quel que soit l'outil, et l'exemple complet avec NiFi |
| [`sql/`](sql) | les couches Bronze, Silver et Gold dans PostgreSQL |
| [`sql/requetes/`](sql/requetes) | charger l'exemple sans ETL, interroger les couches |

## Démarrer sans Docker

Il faut PostgreSQL (version 14 ou plus) et DBeaver, ou un autre client SQL. Tout se fait sur votre PC.

1. Dans DBeaver, connecté à la base `postgres` avec un compte administrateur, exécutez ces commandes
   une par une, avec votre propre mot de passe :

   ```sql
   CREATE ROLE nifi LOGIN PASSWORD 'changez-moi-nifi';
   CREATE DATABASE raw;
   ```

2. Ouvrez une connexion à la base `raw`, puis exécutez en entier, dans cet ordre,
   `sql/02_bronze.sql`, `sql/03_silver.sql` et `sql/04_gold.sql`. Sautez la ligne `\connect raw`, qui
   ne sert qu'à `psql`.
3. Remplissez Bronze :
   - **avec votre ETL** : voir [`etl/`](etl), avec les réglages pour un NiFi installé sur le PC ;
   - **ou avec le fichier d'exemple, sans ETL** : copiez `sources/seismes/exemple.geojson` dans un
     dossier que PostgreSQL peut lire, par exemple `C:/Users/Public/`, remplacez le chemin
     `/sources/seismes/exemple.geojson` dans `sql/requetes/charger_exemple_sans_etl.sql`, puis
     exécutez ce script.
4. Regardez le résultat avec `sql/requetes/analyses.sql`.

L'API se lance avec Python : c'est le tutoriel 1 de la branche [`api-flask`](../../tree/api-flask).

## Démarrer avec Docker (facultatif)

Docker lance PostgreSQL et NiFi en une commande, sans les installer. Il demande plus de mémoire : si
votre PC est limité, prenez le parcours sans Docker. Le code et les requêtes sont les mêmes.
Arrêtez d'abord un PostgreSQL ou un NiFi déjà lancé, car ils occupent les mêmes ports.

Il faut [Docker](https://docs.docker.com/get-docker/). Depuis le dossier `projet-etl` :

1. Copiez `modele-env.txt` sous le nom `.env` (Windows : `copy modele-env.txt .env`) et changez les
   mots de passe.
2. Créez une seule fois le réseau partagé avec l'API : `docker network create vde`
3. Choisissez votre chemin.

### Chemin A : la base seule, sans ETL

Pour découvrir le médaillon, ou pour brancher ensuite votre propre outil.

```
docker compose up -d postgres
docker compose exec postgres psql -U postgres -d raw -f /requetes/charger_exemple_sans_etl.sql
```

### Chemin B : l'exemple complet avec NiFi

Il faut aussi Python 3.9 ou plus.

```
docker compose up -d
python etl/nifi/installer_flux.py
```

NiFi met une à deux minutes à démarrer. Son interface est sur https://localhost:8443/nifi (le
navigateur signale un certificat auto-signé, c'est normal en local). L'envoi vers l'API attend que
celle-ci soit lancée : voir la branche [`api-flask`](../../tree/api-flask).

Sous Linux, NiFi écrit avec l'utilisateur 1000. Si `data/` ne vous appartient pas sous ce numéro :
`sudo chown -R 1000:1000 data`.

### Vérifier

```
docker compose exec postgres psql -U postgres -d raw -f /requetes/analyses.sql
```

Avec DBeaver : hôte `localhost`, port `5432`, base `raw`, utilisateur `postgres`, et le mot de passe
de votre fichier `.env`.

### Repartir de zéro

`docker compose down -v` efface la base et la configuration de NiFi. Les scripts de `sql/` ne
s'exécutent qu'au tout premier démarrage : après les avoir modifiés, repartez de zéro.
