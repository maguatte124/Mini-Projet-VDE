-- Quelques questions à poser aux couches Silver et Gold.

-- Mettre Silver et Gold à jour
CALL gold.rafraichir();

-- Vue d'ensemble
SELECT * FROM gold.tableau_de_bord;

-- Les dix régions les plus actives
SELECT region, nombre, magnitude_max
FROM gold.seismes_par_region ORDER BY nombre DESC, region LIMIT 10;

-- L'activité jour par jour
SELECT * FROM gold.seismes_par_jour ORDER BY jour;

-- Compter les lignes à chaque étape : Bronze = Silver + rejets
SELECT (SELECT count(*) FROM seismes.evenement)    AS bronze,
       (SELECT count(*) FROM silver.seisme)        AS silver,
       (SELECT count(*) FROM silver.seisme_rejete) AS rejets;

-- Les documents, du plus ancien au plus récent
SELECT annee, titre, taille_mo FROM silver.document ORDER BY annee;
