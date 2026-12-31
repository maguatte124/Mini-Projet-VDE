-- Charge le fichier d'exemple dans Bronze SANS outil ETL, pour essayer Silver et Gold tout de suite.
-- C'est aussi un exemple d'ELT : on garde la réponse brute, puis on transforme en SQL.
-- À lancer avec un compte administrateur de la base raw.

-- 1. Bronze « strict » : la réponse de l'USGS, gardée telle que reçue.
CREATE TABLE IF NOT EXISTS seismes.reponse_brute (
    id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    recue_le timestamptz NOT NULL DEFAULT now(),
    contenu  jsonb NOT NULL
);

INSERT INTO seismes.reponse_brute (contenu)
VALUES (pg_read_file('/sources/seismes/exemple.geojson')::jsonb);

-- 2. Mise à plat, avec les mêmes règles que le flux NiFi.
INSERT INTO seismes.evenement
    (identifiant, magnitude, type_magnitude, categorie, lieu, longitude, latitude, profondeur_km,
     survenu_le, mis_a_jour_le, statut, niveau_alerte, alerte_tsunami, importance, url)
SELECT identifiant, magnitude, p->>'magType',
       CASE WHEN magnitude < 2 THEN 'micro'
            WHEN magnitude < 4 THEN 'mineur'
            WHEN magnitude < 5 THEN 'léger'
            WHEN magnitude < 6 THEN 'modéré'
            WHEN magnitude < 7 THEN 'fort'
            ELSE 'majeur' END,
       p->>'place',
       (coordonnees->>0)::float8, (coordonnees->>1)::float8, (coordonnees->>2)::float8,
       to_timestamp((p->>'time')::bigint / 1000.0), to_timestamp((p->>'updated')::bigint / 1000.0),
       p->>'status', p->>'alert', (p->>'tsunami')::int = 1, (p->>'sig')::int, p->>'url'
FROM (SELECT f->>'id' AS identifiant,
             f->'properties' AS p,
             f->'geometry'->'coordinates' AS coordonnees,
             (f->'properties'->>'mag')::numeric AS magnitude
      FROM (SELECT contenu FROM seismes.reponse_brute ORDER BY id DESC LIMIT 1) r,
           jsonb_array_elements(r.contenu->'features') f) s
WHERE p->>'type' = 'earthquake' AND magnitude IS NOT NULL
ON CONFLICT (identifiant) DO UPDATE SET
    magnitude = EXCLUDED.magnitude, type_magnitude = EXCLUDED.type_magnitude,
    categorie = EXCLUDED.categorie, lieu = EXCLUDED.lieu,
    longitude = EXCLUDED.longitude, latitude = EXCLUDED.latitude,
    profondeur_km = EXCLUDED.profondeur_km, survenu_le = EXCLUDED.survenu_le,
    mis_a_jour_le = EXCLUDED.mis_a_jour_le, statut = EXCLUDED.statut,
    niveau_alerte = EXCLUDED.niveau_alerte, alerte_tsunami = EXCLUDED.alerte_tsunami,
    importance = EXCLUDED.importance, url = EXCLUDED.url;

-- 3. Bronze vers Silver vers Gold.
CALL gold.rafraichir();
