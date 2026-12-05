# Light dev setup: no Docker while we build, one Docker image at the end

Every agent (Claude Code, Codex or any other) follows this file; `CLAUDE.md` and `AGENTS.md` point here. It replaces any
older instruction that says to run the app, the tests or the database through Docker. The tech lead's call: from
now on, develop without Docker. Docker comes back only for the final image and the checks on it.

---

## What changed and why

- Docker Desktop is too heavy for our laptops. It slows everything and fills the disk with images and volumes.
- The app doesn't need Docker to run. It is a Python API (FastAPI), a Next.js web app and one Postgres database with
  the pgvector extension. All three run directly on a laptop.
- The API builds its own database on start. On an empty database it runs the migrations and loads the seed data
  (`db.ensure_ready()` in `prototype/api/main.py`). There is no separate seeding step.
- The submission still has to be `docker compose up` (PS section 6), so the Dockerfiles and compose files stay. We
  build and check the image on a schedule (see "The image"), not on every change.

## Rules for every agent

1. **Never run** `docker`, `docker compose`, `make up` or any image build during normal work. Run the app and the
   tests with the light setup below. Build an image only when the task says "image check" or "release".
2. **Keep the Docker files true.** When a change adds a new top-level folder, a data file the API reads at run time,
   a Python package or a system library, update the matching line in `prototype/api/Dockerfile` (it copies named
   folders only, so a new folder is missing from the image unless it is added there), the lock file
   (`prototype/api/requirements.lock`, hashes included) or `prototype/compose.yaml`. Say so in the commit message.
   If you can't build to check, write "image not built" in the commit message.
3. **Same settings as the image.** Everything is configured through environment variables (PS section 5):
   `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `EMBEDDING_MODEL`, `DATABASE_URL`. No model names, keys, endpoints
   or paths in the code. Locally, read them from `prototype/.env` (never committed) and the shell.
4. **Use the fake model unless the task needs the real one:** `LLM_FAKE=1`. It costs nothing and the tests expect it.
5. **Tests stay light:** only the 1 or 2 test files that cover your change, against your own test database, never
   the shared `funda` database. No full-suite runs on a laptop.
6. **Ports:** API on 8000, web on 3000, Postgres on your local port (5432 by default). Bind to `127.0.0.1` only.
7. **No new outbound calls** except the model provider through LiteLLM. No hosted or online database, not even for
   development: the seed data includes exam papers and question banks, which must not go to an outside service.
8. **Python 3.12**, the same as the image (`FROM python:3.12-slim`). Code must also run on Linux: use `pathlib`, no
   Windows-only paths, mind upper/lower case in file names, and keep LF line endings in scripts.

## One-time setup (about 20 minutes)

### 1. Postgres 16 with pgvector

The image pins pgvector 0.8.x on Postgres 16, so use the same versions.

- **macOS:** `brew install postgresql@16 pgvector`, then `brew services start postgresql@16`.
- **Linux (Ubuntu/Debian):** `sudo apt install postgresql-16 postgresql-16-pgvector` (from the PostgreSQL apt
  repository).
- **Windows, the easiest way:** install Ubuntu in WSL (`wsl --install -d Ubuntu`, without Docker Desktop), then use
  the Linux line inside it. WSL forwards `localhost`, so the app on Windows reaches it at `127.0.0.1:5432`. WSL alone
  uses far less memory than Docker Desktop.
- **Windows without WSL:** the PostgreSQL 16 installer from postgresql.org, then pgvector built from source with
  the Visual Studio C++ build tools (see pgvector's README, "Windows"). It works but takes longer to set up.

Then create the user and the databases (on Linux or WSL, run `psql` as `sudo -u postgres psql`):

```sql
CREATE USER funda WITH PASSWORD 'funda' SUPERUSER;  -- local only; SUPERUSER lets the migrations create the extension
CREATE DATABASE funda OWNER funda;
CREATE DATABASE funda_t_<yourhandle> OWNER funda;   -- your own test database
```

### 2. The API

From the repo root:

```sh
python3.12 -m venv .venv
.venv/bin/pip install --require-hashes -r prototype/api/requirements.lock      # Windows: .venv\Scripts\pip
cp prototype/.env.example prototype/.env        # then fill in LLM_API_KEY yourself; never commit it
```

Start it (the first start loads the seed and takes a few minutes; later starts take seconds):

```sh
set -a; . prototype/.env; set +a                 # Windows PowerShell: load the file into $env: first
export DATABASE_URL=postgresql://funda:funda@127.0.0.1:5432/funda
export P1_DATA_DIR=./.p1data PYTHONPATH=.:kb/src
.venv/bin/uvicorn prototype.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Check it at `http://127.0.0.1:8000/api/health`. Turn on the optional parts only when you work on them:
`FUNDA_BOARD_RUNTIME=1` for the Board, and `FUNDA_DEMO_BOARD=1` for the demo pages.

### 3. The web app

```sh
cd prototype/web
npm ci
API_URL=http://127.0.0.1:8000 npm run dev        # http://127.0.0.1:3000
```

### 4. Voice (only if you work on voice)

The default voice runs in the browser, so you don't need anything for it. For the server voice models, run the
voice service from its folder with its own virtual environment, and point `TTS_URL` / `VOICE_URL` at it.

### 5. Looking at the database

Use any desktop client (DBeaver, TablePlus, pgAdmin) or `psql`. Adminer is still in the compose file because the PS
asks for a bundled database viewer; it isn't needed during development.

## Running tests

```sh
DATABASE_URL=postgresql://funda:funda@127.0.0.1:5432/funda P1_TEST_DB=funda_t_<yourhandle> P1_EVAL_DB=funda_t_<yourhandle> \
LLM_FAKE=1 LLM_API_KEY= EMBEDDING_MODEL= PYTHONPATH=.:kb/src P1_DATA_DIR=./.p1data \
.venv/bin/python -m pytest prototype/api/tests/<the_file>.py -q
```

At most 2 test files per run. The agent picks the ones that cover the change.

## Resetting your data

With the API running, `POST http://127.0.0.1:8000/api/admin/reset` puts everything back to the initial seed (the same
reset the judges use, T153). To start completely fresh, drop and recreate your `funda` database; the next API start
loads everything again.

## The image: how we keep it working without building it every day

Building only on the last day is risky: whatever went into the code but not into the Dockerfile shows up all at
once. So:

- **Rule 2 above** catches most of it as we go.
- **An image check every 1-2 days**, done by one person (or a GitHub Actions job, which runs on GitHub's machines,
  not our laptops): `docker compose build`, then `docker compose up`, open the app, run one student flow, run
  `reset`, and check the image is under 5 GB, CPU-only and linux/amd64.
- **Submission day:** the same check, plus the egress test (no outbound call except the model provider) and the
  anonymity check (`scripts/anonymity-check.sh`).

## If you are in an old conversation

Your session started before this change. Read this file again, follow it from your next step, and stop any
Docker command you were about to run.
