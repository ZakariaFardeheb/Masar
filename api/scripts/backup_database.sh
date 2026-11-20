#!/usr/bin/env bash
set -euo pipefail
umask 077

: "${DATABASE_URL:?DATABASE_URL must be set}"
: "${BACKUP_ENCRYPTION_KEY_FILE:?Set this to a protected file containing the GPG passphrase}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"

timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
destination="$BACKUP_DIR/masar-barra-$timestamp.dump.gpg"
temporary="$destination.tmp"
trap 'rm -f "$temporary"' EXIT

pg_dump --format=custom "$DATABASE_URL" | \
  gpg --batch --yes --pinentry-mode loopback --passphrase-file "$BACKUP_ENCRYPTION_KEY_FILE" \
      --symmetric --cipher-algo AES256 --output "$temporary"
chmod 600 "$temporary"
mv "$temporary" "$destination"
trap - EXIT
printf 'Encrypted database backup created: %s\n' "$destination"
