#!/bin/bash
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname support <<'SQL'
SELECT format('CREATE ROLE support_app LOGIN PASSWORD %L', trim(pg_read_file('/run/private/app'), E'\n')) \gexec
REVOKE ALL ON DATABASE support FROM PUBLIC;
GRANT CONNECT ON DATABASE support TO support_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SQL
