# Single-server deployment

Runs the API, both web apps and Postgres behind Caddy on the host. The code lives in `/opt/trustledger`.
Settings are in `/opt/trustledger/infra/vps/.env` (mode 600, never committed): `POSTGRES_PASSWORD`,
`SESSION_SECRET`, `STORAGE_ENCRYPTION_KEY`, `PUBLIC_URL`, `HOST_PORT`, `DEMO_LOGINS`, `LLM_MODE`
`DEEPSEEK_API_KEY`, `HOSTED_ABROAD`, `PRIVACY_CONTACT` and the `SMTP_*` mailbox that sends sign-in codes. Losing `STORAGE_ENCRYPTION_KEY` makes stored photos unreadable.

```bash
cd /opt/trustledger/infra/vps
docker compose up -d --build                # deploy, or apply a change to .env
docker compose logs -f api
docker compose exec api python -m app.provision_staff operator
```

## Moving to another server (for example, one in Bangladesh)

1. Copy the code and `.env` to the new server. Keep `STORAGE_ENCRYPTION_KEY` and `SESSION_SECRET` the same.
2. Stop the old API, then move the database and photos:
   `docker compose exec -T postgres pg_dump -U trustledger -Fc trustledger > db.dump`, then `pg_restore` on the new server.
   Photos are in the API's document volume.
3. Point the domain at the new server. Keep the same domain: borrowers' browser keys only work on it.
4. Set `HOSTED_ABROAD=false`, but only when the server really is in Bangladesh. The app then stops showing the notice.
5. Set `LLM_PROVIDER=ollama` so no text leaves the country.
6. Delete the old server's data and backups.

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
