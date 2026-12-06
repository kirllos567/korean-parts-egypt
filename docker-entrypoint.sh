#!/bin/sh
# The persistent disk is mounted at run time and owned by root: hand the upload folder
# to the unprivileged user, then drop root before starting anything.
set -e
if [ "$(id -u)" = "0" ]; then
  mkdir -p "$UPLOAD_DIR"
  chown -R app:app "$UPLOAD_DIR"
  export HOME=/home/app
  exec setpriv --reuid=app --regid=app --init-groups "$@"
fi
exec "$@"
