# Ops Assistant

[![Tests](https://github.com/adapter111/ai-mailpulse/actions/workflows/tests.yml/badge.svg)](https://github.com/adapter111/ai-mailpulse/actions/workflows/tests.yml)

An AI business operations assistant. It turns customer messages from a CSV file or an email inbox into sorted requests, a dashboard and
a business report. The AI suggests; a person decides.

![Dashboard with the main finding as its headline, a weekly chart and a breakdown by category](screenshots/dashboard.png)

## What it does

1. **Import:** checks a CSV file, shows what will happen, and skips duplicates and empty messages.
   Emails can come in too: those whose subject starts with a prefix such as `!ops` become requests.
2. **Classify:** Google Gemini gives each message a category, priority, sentiment, summary and
   suggested next step.
   Messages can be in any language: the app shows which one, and an English translation.
3. **Explore:** the dashboard opens with the biggest change. Requests can be searched and filtered,
   with new, in progress and resolved ones in separate tabs, and open beside the list.
4. **Review:** correct the AI's category or priority, change the status and add notes.
5. **Learn:** your corrections go along as examples with new analyses. The Learning page shows how often
   people agree with the AI, and lets you choose which corrections it gets.
6. **Report:** creates a summary with problems, risks and recommendations, as PDF or Markdown,
   for a whole file or the last 10 to 100 emails.
7. **Act:** suggested tasks wait on the Actions page until someone approves or rejects them. Approved
   ones can be marked as done.

An audit log records changes and decisions. Deleted imports, requests, reports and log entries stay
in a bin for one day, where they can be restored or deleted for good. Requests, log entries and items
in the bin can be selected and deleted together. The app has a light and a dark mode.

| Reviewing a request | Business report |
| --- | --- |
| ![The list of requests, with one open beside it](screenshots/request.png) | ![A report with a summary, key problems, trends and risks](screenshots/report.png) |
| **Suggested actions** | **Dark mode** |
| ![Suggested tasks waiting for approval](screenshots/action-center.png) | ![The dashboard in dark mode](screenshots/dashboard-dark.png) |
| **Learning from corrections** (with made-up reviews) | **Email** |
| ![How often people agree with the AI, and the corrections it learns from](screenshots/learning.png) | ![The Email page, where the address and subject prefix are set](screenshots/email.png) |

## How it keeps the AI in check

- **Python does the math.** Every figure, percentage and trend is calculated in code. Gemini only
  writes the text, and the app warns if the text contains a number that isn't among the figures.
- **Every answer is validated.** A result with a missing or unknown value is rejected and asked for
  once more.
- **People have the last word.** Critical and low-confidence results are flagged for review, and the
  AI never overwrites a category or priority that a person set or accepted.
- **Corrections are reused and measured.** The newest ones are sent as examples, and the app compares
  how often results with and without examples were right.
- **Messages are treated as data.** The prompt tells the AI to ignore instructions inside them.
- **The API key stays on the backend** and is never sent to the browser.

On the 254 made-up sample requests, Gemini chose the intended category for 241 of the 246 that had
one, and marked all 8 urgent messages as critical. Real messages are messier, so expect lower
accuracy on them.

## Architecture

```mermaid
flowchart LR
    Browser --> Next["Next.js frontend"]
    Next -->|/api| API["FastAPI backend"]
    API --> DB[("PostgreSQL")]
    API -->|messages and figures| Gemini["Google Gemini"]
    Gemini -->|JSON, validated| API
```

| Part | Built with |
| --- | --- |
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui, Recharts |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic, pandas |
| Database | PostgreSQL |
| AI | Google Gemini, with structured JSON output |

[docs/architecture.md](docs/architecture.md) explains the design and the reasons behind it.
[docs/demo.md](docs/demo.md) is a five-minute walkthrough.

## Set up on a Mac

On Windows, follow [Windows](#windows) instead.

You need:

- [Python 3.14](https://www.python.org/downloads/)
- [Node.js 26](https://nodejs.org/en/download)
- PostgreSQL 18. On a Mac, [Postgres.app](https://postgresapp.com/) is the simplest: install it,
  open it and click **Initialize**. If you don't want PostgreSQL to start by itself, check the app's
  startup settings. You can also run the server without opening the app, using `pg_ctl`.
- A [Gemini API key](https://aistudio.google.com/apikey)

**Get the code:**

```bash
git clone https://github.com/adapter111/ai-mailpulse.git
cd ai-mailpulse
```

Start each step in the project folder.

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

Start the backend and the frontend in two separate terminals, both from the project folder:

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

To try it, open **More → Imports** and choose one of these files of made-up e-commerce messages:

- `data/sample_small.csv`: 10 messages. Analyzing them takes one Gemini call.
- `data/sample_multilingual.csv`: 10 messages in 7 languages. This also takes one call.
- `data/sample_requests.csv`: 259 rows over 8 weeks, including a few duplicates and errors so you can
  see how they are handled. Analyzing them takes about 26 calls. Use this one to see trends.

Then go to the dashboard and click **Analyze** to classify some of them. Start with 10.

> **Privacy:** messages are sent to Google Gemini. On the free tier, Google may use that content to
> improve its products, so don't analyze real customer data with a free key. See the
> [Gemini API terms](https://ai.google.dev/gemini-api/terms).

Restart the backend after changing `.env`. The key is only used by the backend, and `.env` is
ignored by Git, so never put a real key in `.env.example`.

## Email

The app can check an inbox and turn emails into requests, but only those whose subject starts with
a prefix, `!ops` by default. It reads the inbox over IMAP and never marks, moves or deletes an email.

1. In your mail account, turn on two-step verification and create an **app password**. Gmail,
   iCloud, Yahoo and most others need one for IMAP; your usual password won't work. Personal
   Outlook.com accounts no longer allow app passwords for IMAP.
2. Add it to `.env` and restart the backend:

   ```text
   MAILBOX_PASSWORD=yourapppassword
   ```

3. Open **Email** in the app, enter the address and save. The mail server is guessed from the
   address; type it in if the guess is wrong.
4. Click **Check now**, or turn on checking every few minutes. The first check also looks at the
   past 7 days.

All emails go into one import called "Email: your address", which you can delete like any other.
Analyzing new emails right away is off by default. When it's on, the subject and text go to Gemini,
not the sender's address. Checking the inbox itself never calls Gemini.

## Windows

Install [Git](https://git-scm.com/download/win), [Python 3.14](https://www.python.org/downloads/),
[Node.js 26](https://nodejs.org/en/download) and
[PostgreSQL 18](https://www.postgresql.org/download/windows/). Remember the password you choose for
PostgreSQL. Then get the code with
`git clone https://github.com/adapter111/ai-mailpulse.git`.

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

## Update to a newer version

After downloading new code, stop the backend and the frontend. Then run these in the project folder:

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
```

```bash
cd frontend
npm install
```

On Windows, use `.venv\Scripts\activate` instead of the `source` line.

## Run the tests

```bash
cd backend
source .venv/bin/activate
pytest
```

On Windows, use `.venv\Scripts\activate` instead of the `source` line.

The tests never call Gemini. They need PostgreSQL running and use a separate database, `business_assistant_test`, so they
don't touch application data.

GitHub Actions runs the tests, the style checks and a full build on Linux and Windows after every
upload to `main`. The steps are in `.github/workflows/tests.yml`.

## Structure

```text
.github/          automatic tests
backend/
  app/api/        HTTP endpoints
  app/core/       settings and database connection
  app/models/     database tables
  app/schemas/    API response shapes
  app/services/   business logic
  migrations/     database migrations
  tests/
data/             sample CSV files
docs/             architecture and demo walkthrough
screenshots/
frontend/
  src/app/        pages
  src/components/
  src/lib/        API client
```

## Limits

- There is no login. Everyone who can open the app shares one demo account, so run it only on your
  own computer.
- The backend must run as a single process, because the progress of an analysis is kept in memory.
- CSV files must be UTF-8, at most 5 MB and 5,000 rows.
- Dates must look like `2026-12-31` or `31.12.2026`. Others are left empty.
- One mailbox, and only its inbox. Each check takes at most 50 matching emails; the next takes the rest.
