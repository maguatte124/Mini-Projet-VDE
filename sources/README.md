# Les deux sources

Les deux viennent de l'USGS, le service géologique des États-Unis. Elles sont publiques, gratuites et
sans inscription.

## 1. Séismes (données en temps réel)

- Adresse : https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson
- Contenu : les séismes des dernières 24 heures, actualisés chaque minute
- Format : GeoJSON, un objet par séisme dans la liste `features`
- Exemple : [`seismes/exemple.geojson`](seismes/exemple.geojson), téléchargé le 31 décembre 2026
- Description des champs : https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php

Pièges à traiter :

- les dates sont en millisecondes depuis 1970 ;
- certains événements ne sont pas des séismes (`type` vaut par exemple `ice quake`) ;
- la magnitude peut être vide ;
- un séisme déjà publié peut être corrigé plus tard : `updated` change, `id` reste le même ;
- la région est écrite dans `place`, parfois abrégée (`CA` pour la Californie).

## 2. Documents (fichiers)

- Liste : [`documents/liste.json`](documents/liste.json), quatre publications sur les séismes
- Format : PDF
- À récupérer : le fichier lui-même, et ses métadonnées (titre, année, taille, type, empreinte SHA-256)

Pour ajouter un document, ajoutez une ligne à la liste. Avec l'exemple NiFi, la liste utilisée est
celle du processeur « 1. Lister les documents » : modifiez-la là-bas.
