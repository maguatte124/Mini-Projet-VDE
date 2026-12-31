#!/bin/bash
# Crée la base « raw » et un compte limité pour l'ETL (ici, NiFi).
set -e
psql -v ON_ERROR_STOP=1 -U postgres -v mdp_nifi="$NIFI_DB_PASSWORD" <<'SQL'
CREATE ROLE nifi LOGIN PASSWORD :'mdp_nifi';
CREATE DATABASE raw;
REVOKE CONNECT ON DATABASE raw FROM PUBLIC;
GRANT CONNECT ON DATABASE raw TO nifi;
SQL
