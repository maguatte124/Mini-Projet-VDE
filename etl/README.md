# L'ETL : l'outil est libre, le résultat est fixé

NiFi est notre exemple. Vous pouvez prendre Talend, Databricks, Python ou un autre outil : le projet
est réussi si les tables Bronze sont bien remplies et si l'API reçoit les séismes.

## Ce que votre ETL doit faire

| Flux | Extraire | Transformer | Charger | Fréquence conseillée |
|---|---|---|---|---|
| 1. Séismes | le GeoJSON de l'USGS | mettre à plat, convertir les dates, garder les séismes avec une magnitude, ajouter la catégorie | `seismes.evenement` | 1 minute |
| 2. Envoi à l'API | les lignes nouvelles de `seismes.evenement` | garder 6 colonnes et les magnitudes de 2,5 et plus | `POST /api/seismes` | 1 minute |
| 3. Documents | les PDF de la liste | vérifier le type, calculer l'empreinte SHA-256 | un dossier et `documents.document` | 1 jour |

Les colonnes attendues sont dans [`../sql/02_bronze.sql`](../sql/02_bronze.sql).

Catégories : moins de 2 `micro`, moins de 4 `mineur`, moins de 5 `léger`, moins de 6 `modéré`, moins
de 7 `fort`, sinon `majeur`.

Trois règles, quel que soit l'outil :

1. **Rejouable.** Relancer un flux ne crée pas de doublon : insertion ou mise à jour selon la clé
   (`identifiant` ou `code`).
2. **Incrémental.** Le flux 2 n'envoie que les nouveautés. La colonne `numero_chargement` augmente à
   chaque ligne nouvelle ou corrigée : retenez la dernière valeur envoyée.
3. **Rien ne se perd en silence.** Une erreur est visible, et un lot refusé est mis de côté.

## La même étape dans plusieurs outils

| Étape | NiFi | Talend | Databricks (PySpark) |
|---|---|---|---|
| Télécharger | `InvokeHTTP` | `tRESTClient`, `tFileFetch` | `requests` |
| Mettre à plat | `JoltTransformJSON` | `tExtractJSONFields` | `explode`, `select` |
| Filtrer, classer | `QueryRecord` | `tFilterRow`, `tMap` | `filter`, `withColumn` |
| Écrire dans PostgreSQL | `PutDatabaseRecord` | `tDBOutput` | écriture JDBC, puis `INSERT ... ON CONFLICT` |
| Envoyer à l'API | `InvokeHTTP` | `tRESTClient` | `requests` |
| Planifier | intégré au processeur | planificateur | Jobs |

À savoir avant de choisir :

- **Talend** : la version gratuite, Talend Open Studio, n'est plus proposée par l'éditeur. Il faut une
  licence, ou une version déjà installée.
- **Databricks** tourne dans le cloud : il ne voit pas un PostgreSQL installé sur votre PC. Il faut une
  base accessible depuis Internet. La version gratuite
  [limite aussi les sites accessibles](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).
  On peut alors déposer le fichier d'exemple à la main et créer les trois couches dans Databricks.

Écrivez dans la base avec le compte `nifi` (ou un compte équivalent) : il n'a que les droits utiles. À
la fin de chaque chargement, votre ETL peut mettre Silver et Gold à jour avec
`CALL gold.rafraichir();`.

## L'exemple NiFi

![Les trois flux NiFi](../images/exemple-avec-nifi.png)

- [`nifi/tous_les_flux.json`](nifi/tous_les_flux.json) : les trois flux réunis
- [`nifi/flux/`](nifi/flux) : les trois flux séparés
- [`nifi/installer_flux.py`](nifi/installer_flux.py) : importe, règle et démarre les flux
- [`nifi/pilotes/`](nifi/pilotes) : le pilote JDBC de PostgreSQL

L'image date d'avant la création de Silver et Gold : ces couches sont maintenant dans
[`../sql/`](../sql).

### Avec un NiFi installé sur votre PC, sans Docker

Les flux sont faits pour NiFi 2.13.

1. Déposez un *Process Group* sur le canevas et importez `tous_les_flux.json`.
2. Dans *Parameter Contexts* > `projet-seismes`, adaptez les valeurs. Si tout tourne sur votre PC,
   sans Docker :

   | Paramètre | Valeur |
   |---|---|
   | `base_url` | `jdbc:postgresql://localhost:5432/raw` |
   | `base_utilisateur`, `base_mot_de_passe` | `nifi` et le mot de passe choisi à la création du compte |
   | `base_pilote` | le chemin complet de `postgresql-42.7.15.jar` |
   | `api_url` | `http://localhost:5000/api/seismes` |
   | `api_cle` | la même clé que `API_CLE` dans l'API |
   | `documents_dossier`, `rejets_dossier` | deux dossiers de votre PC |

3. Activez les services de chaque groupe, puis démarrez les groupes.
