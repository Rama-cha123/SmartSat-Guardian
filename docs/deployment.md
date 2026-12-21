# Deployment and operations

## Local Docker Compose

From the root run `docker compose up --build`. The default Compose mapping listens on loopback port 8000, uses the named mission volume and enables local demo mode. Use `docker compose down` to stop it. Do not remove the volume unless you intend to erase persistent data. Docker builds from source. The standalone Dockerfile defaults to protected mode and needs a session secret. The images and hosted workflow are provided for verification in your own infrastructure.

## Protected mode

Supply environment variables to the server process. Compose reads a local .env. Direct Python launches inherit shell variables. Keep credentials out of Git. Set DEMO=0 and SESSION_SECRET to a private random string of at least 32 characters. Generate it with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Configure CORS as an exact comma-separated origin list. Set RAW_DIR to a private persistent directory. Apply migrations first, then create accounts interactively on the backend host.

```sh
python -m alembic upgrade head
python -m backend.app.create_user operator Administrator
python -m backend.app.create_user analyst Engineer
python -m backend.app.create_user reviewer Observer
```

For Compose use `docker compose exec aurora python -m backend.app.create_user operator Administrator` after the service has started. The CLI prompts for passwords. Passwords use Argon2. Signed bearer tokens expire after eight hours. Browser tokens are held in session storage. An observer may read data, export reports and change personal preferences. An engineer may also run simulations, import files and manage incidents. Administrators manage policy and inspect audit records. Account provisioning and training are command-line only. New users can access the full fleet. There is no tenant isolation, password recovery service or immediate individual token revocation. Secret rotation ends active sessions.

## Hosting

Use one persistent Python 3.12 container or VM with one Uvicorn worker. Set the internal port to 8000, or override the startup command to match the host. Run the migration once during release. For PostgreSQL use a managed persistent database with a connection string of the form `postgresql+psycopg://USER:PASSWORD@HOST:5432/DB?sslmode=require` in DATABASE_URL. Escape credentials correctly and configure certificate verification according to the host. Back up both the database and uploaded files. Existing local SQLite data is not migrated automatically.

The same-origin deployment serves the built dashboard from the API process. For Vercel or another static host, use frontend as root, npm ci, npm run build and dist as output. Set VITE_API to the public HTTPS backend origin without a trailing slash before building. Include the exact frontend origin in backend CORS. Never put secrets in VITE variables. Keep the simulator and inference on a persistent backend. Disable proxy buffering for the stream endpoint and allow long-running responses.

Before public exposure, disable demo access, terminate TLS, restrict network access and apply request limits upstream. Add rate limiting for login and uploads. The file handler reads up to 5 MB after multipart parsing. Limit total request size at the edge as well. Treat files as untrusted and isolate parsing before accepting public uploads. Use trusted model files, restrict filesystem writes and review logging and dependency updates. This build has no external security audit. Verify role restrictions, backups, database migrations and performance on your target host before release.

## Troubleshooting

- A missing table error usually means migrations ran against a different DATABASE_URL or working directory. Run commands from the extracted Aurora folder.
- A blank frontend or 404 at the root means the build directory was unavailable at service startup. Rebuild and restart. If the static host cannot reach the API, check VITE_API, CORS and the service health endpoint.
- For a CPU-only installation, install the CPU wheel first as in the README. Avoid running training while the dashboard is active on a small laptop. Lower --batch to 16 if necessary. Keep the model width divisible by four.
- Limits mode appears with fewer than 12 readings, under 75% window coverage or incomplete artifacts. Check imports and the model version. Forecasts then repeat the latest value.
- A stale browser credential can require clearing the site's session storage and signing in again. If charts appear stale check whether the simulator is paused, stopped or showing an uploaded dataset.
- Large imports may hold the writer lock for a while. Wait for the completion message. Preview alone does not change the active dataset.
- Vite reports a chart chunk above 500 kB before compression. ECharts is loaded separately. In local verification this chunk was about 189 kB gzip. Test load time and SSE reconnect behavior on the intended network.

## Verification boundary

The supplied build was exercised with local SQLite, Linux CPU inference and Chromium. Docker, hosted CI, Vercel, PostgreSQL, native Windows installation and the 8 GB memory target were not independently exercised. All telemetry and performance claims are synthetic. No real spacecraft command path, real-time mission guarantee, causal validation or validated failure probability is provided.
