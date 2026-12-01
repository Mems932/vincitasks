#!/usr/bin/env bash
set -euo pipefail
EXPECTED="$1"
URL="http://localhost:8000/health"
for i in $(seq 1 20); do
  # -s sans -S : pas de message d'erreur tant que l'application démarre encore
  if BODY=$(curl -fs "$URL"); then
    if echo "$BODY" | grep -q "\"version\":\"${EXPECTED}\""; then
      echo "Test de fumée réussi : $BODY"
      exit 0
    fi
    echo "Version inattendue : $BODY (attendu : ${EXPECTED})"; exit 1
  fi
  echo "Application en cours de démarrage, nouvel essai dans 2 s (${i}/20)"
  sleep 2
done
echo "L'application ne répond pas après 40 s"; exit 1
