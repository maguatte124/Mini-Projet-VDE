-- Couche BRONZE, dans la base « raw » : un schéma par source.
-- \connect est une commande de psql. Dans DBeaver, ouvrez la base raw et sautez cette ligne.
\connect raw

------------------------------------------------------------------
-- Flux 1 : séismes en temps réel (écrit), flux 2 vers l'API (lit)
------------------------------------------------------------------
CREATE SCHEMA seismes;

CREATE SEQUENCE seismes.numero_chargement_seq;

CREATE TABLE seismes.evenement (
    identifiant       text PRIMARY KEY,          -- identifiant USGS, ex. us7000abcd
    magnitude         numeric(4,2) NOT NULL,
    type_magnitude    text,
    categorie         text NOT NULL,             -- calculée par le flux 1
    lieu              text,
    longitude         double precision NOT NULL,
    latitude          double precision NOT NULL,
    profondeur_km     double precision,
    survenu_le        timestamptz NOT NULL,
    mis_a_jour_le     timestamptz NOT NULL,      -- dernière révision par l'USGS
    statut            text,                      -- automatic ou reviewed
    niveau_alerte     text,                      -- green, yellow, orange, red ou vide
    alerte_tsunami    boolean NOT NULL,
    importance        integer,
    url               text,
    -- Avance à chaque ligne nouvelle ou modifiée : le flux 2 s'en sert de repère.
    numero_chargement bigint NOT NULL DEFAULT nextval('seismes.numero_chargement_seq'),
    charge_le         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON seismes.evenement (numero_chargement);

-- Le flux relit la même journée toutes les minutes. On ignore une ligne déjà
-- à jour, sinon le flux 2 renverrait tout à l'API à chaque minute.
CREATE FUNCTION seismes.ignorer_si_inchange() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.mis_a_jour_le <= OLD.mis_a_jour_le THEN
        RETURN NULL;
    END IF;
    NEW.numero_chargement := nextval('seismes.numero_chargement_seq');
    NEW.charge_le := now();
    RETURN NEW;
END $$;

CREATE TRIGGER evenement_avant_maj BEFORE UPDATE ON seismes.evenement
FOR EACH ROW EXECUTE FUNCTION seismes.ignorer_si_inchange();

------------------------------------------------------------------
-- Flux 3 : métadonnées des documents téléchargés
------------------------------------------------------------------
CREATE SCHEMA documents;

CREATE TABLE documents.document (
    code            text PRIMARY KEY,
    titre           text NOT NULL,
    annee           integer,
    url_source      text NOT NULL,
    nom_fichier     text NOT NULL,
    chemin          text NOT NULL,
    type_mime       text NOT NULL,
    taille_octets   bigint NOT NULL,
    sha256          char(64) NOT NULL,
    modifie_le      timestamptz,                 -- en-tête Last-Modified du serveur
    telecharge_le   timestamptz NOT NULL
);

------------------------------------------------------------------
-- Droits du compte de l'ETL : lire et écrire, rien d'autre
------------------------------------------------------------------
GRANT USAGE ON SCHEMA seismes, documents TO nifi;
GRANT SELECT, INSERT, UPDATE ON seismes.evenement, documents.document TO nifi;
GRANT USAGE ON SEQUENCE seismes.numero_chargement_seq TO nifi;
