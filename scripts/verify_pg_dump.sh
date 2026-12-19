#!/usr/bin/env bash
# Offline restore rehearsal on a dedicated Linux Docker host. Custom PG16 dumps only.
set -euo pipefail
umask 077
if [[ $# != 5 || ! -f "$1" || -L "$1" || ! "$2" =~ ^sha256:[0-9a-f]{64}$ ||
      ! "$3" =~ ^(assonam|evolution)$ || ! "$4" =~ ^[0-9a-f]{64}$ || ! "$5" =~ ^[1-9][0-9]*$ ]]; then
  echo "Usage: bash verify_pg_dump.sh FILE.dump LOCAL_PG16_IMAGE_ID DATABASE EXPECTED_SHA256 PUBLIC_TABLE_COUNT" >&2
  exit 2
fi
# The checksum and table count must come from the trusted backup manifest.
[[ "$(sha256sum < "$1" | cut -d' ' -f1)" == "$4" ]] || {
  echo "Dump checksum mismatch." >&2
  exit 1
}
[[ -z "${DOCKER_HOST:-}" || "$DOCKER_HOST" == unix://* ]]
[[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix://* ]]
[[ "$(docker info --format '{{.OSType}}')" == linux ]]
[[ "$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)" -ge 6291456 ]]
[[ "$(awk 'END {print NR}' /proc/swaps)" == 1 ]]
[[ "$(docker image inspect -f '{{json .Config.Volumes}}' "$2")" == '{"/var/lib/postgresql/data":{}}' ]]
before="$(docker volume ls -q | sort)"
lab="$(docker run --rm --detach --pull=never --network=none --log-driver=none \
  --memory=4g --memory-swap=4g --cpus=1 --pids-limit=128 \
  --tmpfs /var/lib/postgresql/data:rw,nosuid,nodev,noexec,size=3g \
  --label purpose=assonam-restore-check -e POSTGRES_USER=assonam \
  -e POSTGRES_DB=restore_check -e POSTGRES_HOST_AUTH_METHOD=trust \
  "$2" postgres -c listen_addresses= -c log_statement=none)"
[[ "$lab" =~ ^[0-9a-f]{64}$ ]]
cleanup() {
  docker stop --time 60 "$lab" >/dev/null
  # --rm is asynchronous. Do not report success while removal is still pending.
  for _ in {1..30}; do
    remaining="$(docker ps -aq --no-trunc --filter "id=$lab")"
    [[ -z "$remaining" ]] && break
    sleep 1
  done
  [[ -z "$remaining" ]] || {
    echo "Restore container still present. Inspect the dedicated lab." >&2
    return 1
  }
  [[ "$(docker volume ls -q | sort)" == "$before" ]] || {
    echo "Volume inventory changed. Investigate without automatic cleanup." >&2
    return 1
  }
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
[[ "$(docker inspect -f '{{.HostConfig.NetworkMode}}' "$lab")" == none ]]
[[ "$(docker exec "$lab" stat -f -c %T /var/lib/postgresql/data)" == tmpfs ]]
# Wait for the final postmaster, not the temporary initdb server.
for _ in {1..90}; do
  if docker exec "$lab" sh -ec 'test "$(cat /proc/1/comm)" = postgres &&
    pg_isready -q -U assonam -d restore_check'; then
    break
  fi
  sleep 1
done
docker exec "$lab" sh -ec 'test "$(cat /proc/1/comm)" = postgres &&
  pg_isready -q -U assonam -d restore_check'
# Never echo dump content or error text containing values from failed rows.
if ! docker exec -i "$lab" pg_restore --exit-on-error --no-owner --no-privileges \
  -U assonam -d restore_check < "$1" 2>/dev/null; then
  echo "Restore failed. Inspect in a protected laboratory." >&2
  exit 1
fi
docker exec -i "$lab" psql -XAt -U assonam -d restore_check -v ON_ERROR_STOP=1 \
  -v source="$3" -v expected="$5" <<'SQL'
BEGIN READ ONLY;
SELECT current_setting('server_version_num')::integer / 10000 = 16
   AND (SELECT count(*) FROM pg_tables WHERE schemaname = 'public') = :expected
   AND CASE :'source'
         WHEN 'assonam' THEN to_regclass('public.members') IS NOT NULL
                          AND to_regclass('public.alembic_version') IS NOT NULL
         WHEN 'evolution' THEN to_regclass('public."Instance"') IS NOT NULL
                            AND to_regclass('public._prisma_migrations') IS NOT NULL
         ELSE false
       END AS correct_dump \gset
\if :correct_dump
\else
  DO $$ BEGIN RAISE EXCEPTION 'Unexpected PostgreSQL major, database or table count'; END $$;
\endif
SELECT count(*) AS tables FROM pg_tables WHERE schemaname = 'public' \gset
SELECT count(*) AS invalid FROM pg_index WHERE NOT indisvalid OR NOT indisready \gset
SELECT count(*) AS unvalidated FROM pg_constraint WHERE NOT convalidated \gset
\echo tables=:tables invalid=:invalid unvalidated=:unvalidated
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public')
     OR EXISTS (SELECT 1 FROM pg_index WHERE NOT indisvalid OR NOT indisready)
     OR EXISTS (SELECT 1 FROM pg_constraint WHERE NOT convalidated) THEN
    RAISE EXCEPTION 'Restored schema failed structural checks';
  END IF;
END $$;
ROLLBACK;
SQL
