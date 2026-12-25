# Single-server deployment

Runs the API, both web apps and Postgres behind Caddy on the host. The code lives in `/opt/trustledger`.
Settings are in `/opt/trustledger/infra/vps/.env` (mode 600, never committed): `POSTGRES_PASSWORD`,
`SESSION_SECRET`, `STORAGE_ENCRYPTION_KEY`, `PUBLIC_URL`, `HOST_PORT`, `DEMO_LOGINS`, `LLM_MODE`
`DEEPSEEK_API_KEY` and `HOSTED_ABROAD`. Losing `STORAGE_ENCRYPTION_KEY` makes stored photos unreadable.

```bash
cd /opt/trustledger/infra/vps
docker compose up -d --build                # deploy, or apply a change to .env
docker compose logs -f api
docker compose exec api python -m app.provision_staff operator
```

## Android app

Put the signed APK at `/opt/trustledger/infra/vps/downloads/trustledger.apk`. The home page then shows a download
button (`/download/trustledger.apk`); no restart is needed.

```bash
cd apps/mobile && flutter build apk --release     # talks to the live site; signing: android/key.properties
```

Caddy site block (with the hostname used in `PUBLIC_URL`):

```
trustledger.example.com {
	encode zstd gzip
	respond /metrics* 404
	reverse_proxy 127.0.0.1:8098
}
```
