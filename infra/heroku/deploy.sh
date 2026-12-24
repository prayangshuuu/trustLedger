#!/usr/bin/env bash
# Create (first run) and deploy TrustLedger on Heroku, then smoke-test it.
#   heroku login && bash infra/heroku/deploy.sh <app-name> [demo|real]
# demo: sample borrowers and canned AI, for the stage. real (default): real accounts; generative AI
# needs DEEPSEEK_API_KEY in your environment, because Heroku cannot run the local model.
# Creates paid add-ons (Postgres essential-0, Redis mini) and a basic dyno. Deploys the current commit.
set -euo pipefail
APP="${1:?usage: deploy.sh <app-name> [demo|real]}"; MODE="${2:-real}"
case "$MODE" in demo|real) ;; *) echo "mode must be demo or real"; exit 1 ;; esac
cd "$(dirname "$0")/../.."
heroku auth:whoami >/dev/null || { echo "Run: heroku login"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "Commit your changes first; Heroku deploys commits."; exit 1; }

if ! heroku apps:info -a "$APP" >/dev/null 2>&1; then
  read -r -p "Create $APP with paid Postgres, Redis and a basic dyno? [y/N] " yes
  [ "$yes" = y ] || exit 1
  heroku create "$APP" --stack heroku-24 --no-remote
  heroku buildpacks:add -a "$APP" heroku/nodejs
  heroku buildpacks:add -a "$APP" heroku/python
  heroku addons:create heroku-postgresql:essential-0 -a "$APP" --wait
  heroku addons:create heroku-redis:mini -a "$APP" --wait
  heroku config:set -a "$APP" TL_ROLE=api API_KEYS="$(openssl rand -hex 24)" \
    SESSION_SECRET="$(openssl rand -hex 32)" \
    STORAGE_ENCRYPTION_KEY="$(openssl rand -base64 32 | tr '+/' '-_')" >/dev/null
fi
if [ "$MODE" = demo ]; then
  heroku config:set -a "$APP" DEMO_MODE=true LLM_MODE=mock SEED_POPULATION=4000 >/dev/null
elif [ -n "${DEEPSEEK_API_KEY:-}" ]; then
  heroku config:set -a "$APP" DEMO_MODE=false LLM_MODE=live LLM_PROVIDER=deepseek \
    DEEPSEEK_API_KEY="$DEEPSEEK_API_KEY" >/dev/null
else
  echo "No DEEPSEEK_API_KEY: scoring will work, the interview and assistant will say AI is unavailable."
  heroku config:set -a "$APP" DEMO_MODE=false LLM_MODE=local >/dev/null
fi
git push "https://git.heroku.com/$APP.git" HEAD:main
heroku ps:type -a "$APP" web=basic >/dev/null
URL="$(heroku apps:info -a "$APP" --json | python3 -c 'import json,sys;print(json.load(sys.stdin)["app"]["web_url"].rstrip("/"))')"
if [ "$MODE" = demo ]; then
  bash infra/smoke.sh "$URL" "$(heroku config:get API_KEYS -a "$APP" | cut -d, -f1)"
else
  curl -fsS --retry 12 --retry-delay 5 --retry-all-errors "$URL/health"; echo
  curl -fsS "$URL/health/ai"; echo
  echo "Create the first staff account: heroku run -a $APP python -m app.provision_staff <name>"
fi
echo "Live: $URL/app/ (borrowers)  $URL/admin (staff)  $URL/docs (public docs)"
