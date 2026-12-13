# AI Business Operations Assistant

A full-stack app that turns a CSV of customer messages into classified requests, a dashboard and
a business report, with a person approving what the AI suggests.

**Status:** in development. You can import customer messages from CSV files, classify them with
Gemini, see charts and trends, manage requests, create business reports (PDF or Markdown) and
approve suggested actions. You can also accept or correct the AI's results, add notes, and see who
changed what in the audit log. Final documentation and a demo come next.

**Stack:** Next.js, TypeScript, Tailwind CSS and shadcn/ui, Recharts · FastAPI, SQLAlchemy and Alembic ·
PostgreSQL · Google Gemini

## Set up on a Mac

On Windows, follow [Windows](#windows) instead.

You need:

- [Python 3.14](https://www.python.org/downloads/)
- [Node.js 26](https://nodejs.org/en/download)
- PostgreSQL 18. On a Mac, [Postgres.app](https://postgresapp.com/) is the simplest: install it,
  open it and click **Initialize**. If you don't want PostgreSQL to start by itself, check the app's
  startup settings. You can also run the server without opening the app, using `pg_ctl`.
- A [Gemini API key](https://aistudio.google.com/apikey)

**1. Create the database.** Run this once. If `psql` isn't found and you use Postgres.app, replace
`psql` with `/Applications/Postgres.app/Contents/Versions/latest/bin/psql`.

```bash
psql -d postgres -c "CREATE ROLE assistant LOGIN CREATEDB PASSWORD 'assistant'" -c "CREATE DATABASE business_assistant OWNER assistant"
```

**2. Add your key.** Skip the copy if you already have a `.env` file. Then open `.env` and put your
key after `GEMINI_API_KEY=`.

```bash
cp -n .env.example .env
```

**3. Install the backend and create the tables.**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed
```

**4. Install the frontend.**

```bash
cd frontend
npm install
```

## Run it

Start the backend and the frontend in two separate terminals:

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

```bash
cd frontend
npm run dev
```

| What | Where |
| --- | --- |
| Dashboard | http://localhost:3000 |
| API documentation | http://localhost:8000/docs |

To try it, open **Imports** and choose one of these files of made-up e-commerce messages:

- `data/sample_small.csv`: 10 messages. Analyzing them takes one Gemini call.
- `data/sample_requests.csv`: 259 rows over 8 weeks, including a few duplicates and errors so you can
  see how they are handled. Analyzing them takes about 26 calls. Use this one to see trends.

Then go to the dashboard and click **Analyze** to classify some of them. Start with 10.

> **Privacy:** messages are sent to Google Gemini. On the free tier, Google may use that content to
> improve its products, so don't analyze real customer data with a free key. See the
> [Gemini API terms](https://ai.google.dev/gemini-api/terms).

Restart the backend after changing `.env`. The key is only used by the backend, and `.env` is
ignored by Git, so never put a real key in `.env.example`.

## Windows

Install [Git](https://git-scm.com/download/win), [Python 3.14](https://www.python.org/downloads/),
[Node.js 26](https://nodejs.org/en/download) and
[PostgreSQL 18](https://www.postgresql.org/download/windows/). Remember the password you choose for
PostgreSQL.

Use **Command Prompt** for these steps, not PowerShell, which may block some of the commands. In
VS Code, choose it from the arrow beside the **+** in the terminal panel. Start each step in the
project folder.

**1. Create the database.** Run this once and enter your PostgreSQL password.

```bat
"C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -d postgres -c "CREATE ROLE assistant LOGIN CREATEDB PASSWORD 'assistant'" -c "CREATE DATABASE business_assistant OWNER assistant"
```

**2. Add your key.** Skip the copy if you already have a `.env` file. Then open `.env` and put your
key after `GEMINI_API_KEY=`.

```bat
copy .env.example .env
```

**3. Install the backend and create the tables.**

```bat
cd backend
py -3.14 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed
```

**4. Install the frontend.**

```bat
cd frontend
npm install
```

**5. Run it**, using two terminals. Then open http://localhost:3000.

```bat
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload
```

```bat
cd frontend
npm run dev
```

## Run the tests

```bash
cd backend
source .venv/bin/activate
pytest
```

On Windows, use `.venv\Scripts\activate` instead of the `source` line.

Tests need PostgreSQL running. They use a separate database, `business_assistant_test`, and don't
touch application data.

## Structure

```text
backend/
  app/api/        HTTP endpoints
  app/core/       settings and database connection
  app/models/     database tables
  app/schemas/    API response shapes
  app/services/   business logic
  migrations/     database migrations
  tests/
data/             sample CSV files
frontend/
  src/app/        pages
  src/components/
  src/lib/        API client
```
