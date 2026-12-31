-- Couche SILVER : données nettoyées, contrôlées, dédoublonnées.
-- Dans DBeaver, ouvrez la base raw et sautez la ligne \connect.
\connect raw

CREATE SCHEMA silver;

CREATE TABLE silver.seisme (
    identifiant       text PRIMARY KEY,
    magnitude         numeric(4,2) NOT NULL CHECK (magnitude BETWEEN -2 AND 10),
    categorie         text NOT NULL,
    region            text NOT NULL,             -- extraite de « lieu »
    lieu              text,
    longitude         double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    latitude          double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    profondeur_km     numeric(6,1),
    classe_profondeur text NOT NULL,             -- superficiel, intermédiaire, profond
    survenu_le        timestamptz NOT NULL,
    jour              date NOT NULL,             -- jour en UTC
    est_verifie       boolean NOT NULL,          -- relu par un sismologue
    alerte_tsunami    boolean NOT NULL,
    charge_le         timestamptz NOT NULL DEFAULT now()
);

-- Les lignes refusées ne disparaissent pas : on garde leur identifiant et le motif.
CREATE TABLE silver.seisme_rejete (
    identifiant text PRIMARY KEY,
    motif       text NOT NULL,
    rejete_le   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE silver.document (
    code          text PRIMARY KEY,
    titre         text NOT NULL,
    annee         integer,
    taille_mo     numeric(8,2) NOT NULL,
    chemin        text NOT NULL,
    sha256        char(64) NOT NULL UNIQUE,      -- un même fichier n'entre qu'une fois
    telecharge_le timestamptz NOT NULL
);

-- Contrôle qualité : « motif » vaut NULL quand la ligne est bonne.
CREATE VIEW silver.controle_seisme AS
SELECT e.*,
       CASE
           WHEN magnitude NOT BETWEEN -2 AND 10       THEN 'magnitude impossible'
           WHEN longitude NOT BETWEEN -180 AND 180
             OR latitude  NOT BETWEEN -90 AND 90      THEN 'coordonnées impossibles'
           WHEN profondeur_km NOT BETWEEN -10 AND 800 THEN 'profondeur impossible'
           WHEN survenu_le > now() + interval '1 hour' THEN 'date dans le futur'
       END AS motif
FROM seismes.evenement e;

-- Bronze vers Silver. Rejouable : relancer la procédure ne crée aucun doublon.
CREATE PROCEDURE silver.charger() LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM silver.seisme_rejete;
    INSERT INTO silver.seisme_rejete (identifiant, motif)
    SELECT identifiant, motif FROM silver.controle_seisme WHERE motif IS NOT NULL;

    DELETE FROM silver.seisme s USING silver.seisme_rejete r
    WHERE s.identifiant = r.identifiant;

    INSERT INTO silver.seisme AS s
        (identifiant, magnitude, categorie, region, lieu, longitude, latitude,
         profondeur_km, classe_profondeur, survenu_le, jour, est_verifie, alerte_tsunami)
    SELECT identifiant,
           magnitude,
           categorie,
           -- « 7 km SSE of Redlands, CA » donne « California »
           CASE region WHEN '' THEN 'Inconnue' WHEN 'CA' THEN 'California' ELSE region END,
           lieu, longitude, latitude,
           round(profondeur_km::numeric, 1),
           CASE WHEN profondeur_km IS NULL THEN 'inconnue'
                WHEN profondeur_km < 70    THEN 'superficiel'
                WHEN profondeur_km < 300   THEN 'intermédiaire'
                ELSE 'profond' END,
           survenu_le,
           (survenu_le AT TIME ZONE 'UTC')::date,
           coalesce(statut = 'reviewed', false),
           alerte_tsunami
    FROM (SELECT *, trim(regexp_replace(coalesce(lieu, ''), '^.*,', '')) AS region
          FROM silver.controle_seisme
          WHERE motif IS NULL) bronze
    ON CONFLICT (identifiant) DO UPDATE SET
        magnitude = EXCLUDED.magnitude,           categorie = EXCLUDED.categorie,
        region = EXCLUDED.region,                 lieu = EXCLUDED.lieu,
        longitude = EXCLUDED.longitude,           latitude = EXCLUDED.latitude,
        profondeur_km = EXCLUDED.profondeur_km,   classe_profondeur = EXCLUDED.classe_profondeur,
        survenu_le = EXCLUDED.survenu_le,         jour = EXCLUDED.jour,
        est_verifie = EXCLUDED.est_verifie,       alerte_tsunami = EXCLUDED.alerte_tsunami,
        charge_le = now();

    -- Documents : reconstruits à chaque fois, un seul par empreinte.
    DELETE FROM silver.document;
    INSERT INTO silver.document (code, titre, annee, taille_mo, chemin, sha256, telecharge_le)
    SELECT DISTINCT ON (sha256)
           code, trim(titre), annee, round(taille_octets / 1000000.0, 2), chemin, sha256, telecharge_le
    FROM documents.document
    WHERE type_mime = 'application/pdf' AND taille_octets > 0
    ORDER BY sha256, code;
END $$;
