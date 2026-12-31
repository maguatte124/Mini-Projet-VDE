-- Couche GOLD : indicateurs prêts pour un tableau de bord. On ne lit que Silver.
-- Dans DBeaver, ouvrez la base raw et sautez la ligne \connect.
\connect raw

CREATE SCHEMA gold;

CREATE MATERIALIZED VIEW gold.seismes_par_jour AS
SELECT jour,
       count(*)                            AS nombre,
       max(magnitude)                      AS magnitude_max,
       round(avg(magnitude), 2)            AS magnitude_moyenne,
       count(*) FILTER (WHERE est_verifie) AS verifies
FROM silver.seisme
GROUP BY jour;

CREATE MATERIALIZED VIEW gold.seismes_par_region AS
SELECT region,
       count(*)                                              AS nombre,
       max(magnitude)                                        AS magnitude_max,
       count(*) FILTER (WHERE classe_profondeur = 'superficiel') AS superficiels,
       max(survenu_le)                                       AS dernier_seisme
FROM silver.seisme
GROUP BY region;

-- Une seule ligne, qui réunit les deux sources.
CREATE MATERIALIZED VIEW gold.tableau_de_bord AS
SELECT (SELECT count(*)        FROM silver.seisme)                        AS seismes,
       (SELECT max(magnitude)  FROM silver.seisme)                        AS magnitude_max,
       (SELECT max(survenu_le) FROM silver.seisme)                        AS dernier_seisme,
       (SELECT count(*)        FROM silver.seisme WHERE alerte_tsunami)   AS alertes_tsunami,
       (SELECT count(*)        FROM silver.seisme_rejete)                 AS lignes_rejetees,
       (SELECT count(*)        FROM silver.document)                      AS documents;

-- Une seule commande met tout à jour : CALL gold.rafraichir();
-- SECURITY DEFINER : l'ETL peut lancer la mise à jour sans avoir de droits sur les tables.
CREATE PROCEDURE gold.rafraichir() LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    CALL silver.charger();
    REFRESH MATERIALIZED VIEW gold.seismes_par_jour;
    REFRESH MATERIALIZED VIEW gold.seismes_par_region;
    REFRESH MATERIALIZED VIEW gold.tableau_de_bord;
END $$;

REVOKE EXECUTE ON PROCEDURE gold.rafraichir() FROM PUBLIC;
GRANT USAGE ON SCHEMA gold TO nifi;
GRANT EXECUTE ON PROCEDURE gold.rafraichir() TO nifi;
