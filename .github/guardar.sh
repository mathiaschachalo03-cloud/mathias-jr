#!/usr/bin/env bash
# Guarda la memoria del bot en el repositorio. Solo lo usan trabajos con codigo propio.
set -euo pipefail
git config user.name "Mathias Jr"
git config user.email "actions@users.noreply.github.com"
git add -A estado ./*.md
git diff --cached --quiet && exit 0
git commit -qm "Turno"
git pull -q --rebase
git push -q
