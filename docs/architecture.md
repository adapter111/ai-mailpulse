# Architecture

How the app is built, and why. For setup, see the [README](../README.md).

## Overview

```mermaid
flowchart TD
    CSV["CSV file"] --> Check["Check file, map columns, find duplicates"]
    Check --> Requests[("requests")]
    Mail["Inbox, over IMAP"] --> Prefix["Keep emails whose subject starts with the prefix"]
    Prefix --> Requests
    Requests --> Classify["Gemini: classify 10 messages per call"]
    Classify --> Validate["Validate each result"]
    Validate -->|valid| Analyses[("ai_analyses")]
    Validate -->|invalid| Retry["Ask once more on its own, then mark as failed"]
    Analyses --> Review["Person corrects or resolves"]
    Analyses --> Stats["Python: totals, shares and trends"]
    Stats --> Dashboard
    Stats --> Report["Gemini: write the report text"]
    Report --> Actions["Person approves or rejects actions"]
    Review --> Audit[("audit_logs")]
    Review -->|corrections as examples| Classify
    Actions --> Audit
```

The browser only talks to the Next.js server, which passes `/api` on to FastAPI. Only the backend
knows the database password and the Gemini key.

## Backend

| Folder | Responsibility |
| --- | --- |
| `app/api/` | HTTP endpoints. They check input and turn errors into status codes |
| `app/services/` | All business logic |
| `app/models/` | Database tables |
| `app/schemas/` | Shapes of API input and output, and of the AI's answers |
| `app/core/` | Settings and database connection |

Only `app/services/gemini.py` calls Gemini, so changing the AI provider means changing that file.
The prompts are in `app/services/prompts.py`.

## Frontend

Pages load their data on the server and show a placeholder until it arrives. Parts that people click
run in the browser, save through `/api`, then ask the server for fresh data. Nothing is calculated
in the frontend.

## Database

```mermaid
erDiagram
    users ||--o{ imports : owns
    imports ||--o{ requests : contains
    requests ||--o{ ai_analyses : "has results"
    requests ||--o{ request_notes : has
    imports ||--o{ business_reports : "is described by"
    business_reports ||--o{ action_items : suggests
    users ||--o{ audit_logs : causes
    users ||--o| mailboxes : checks
```

- **`requests` holds the current category and priority. `ai_analyses` holds what the AI said.**
  Correcting a value never hides the AI's original answer.
- **Analyzing again adds a row** to `ai_analyses`, so earlier results stay available.
- **All emails go into one import** with `source` set to `email`. If it is deleted, the next
  email starts a new one. `mailboxes` remembers the last email looked at (its IMAP UID), so each
  email is read once, and the Message-ID tells duplicates apart.
- **`audit_logs` points to records by type and ID** instead of a foreign key, so one table covers
  requests, reports and actions.

### Deleting and the bin

Deleting sets `deleted_at` on the record, and every query leaves such records out. The backend
deletes them for good after one day, or sooner if someone does it on the Bin page, along with
everything that belongs to them.

- **Deleting an import** hides its requests and reports without marking them. Restoring it brings
  back exactly what it held before.
- **A deleted file can be imported again.** Restoring the old import afterwards gives you both
  copies.
- **Log entries can be deleted too**, and that isn't logged. The audit log is therefore a record for
  the team, not proof against tampering.
- **Several records can be changed in one call.** The browser sends the exact IDs, so only what was
  selected is deleted, even if new records arrive in the meantime.
- **Notes don't go to the bin.** They are deleted for good after confirming.

## Working with the AI

**Classification.** Messages go in batches of 10 to save calls. Each result is validated separately,
so one bad answer doesn't spoil the other nine. Identical messages are sent only once.

**Languages.** The AI also returns each message's language and an English translation. Summaries and
reports are always in English, so the rest of the app doesn't depend on the customer's language. An
unusable language code becomes "unknown" instead of failing the whole result.

**Learning from corrections.** When a person changes the AI's category or priority, the app keeps both
answers. The 10 newest corrections go along with every classification call.

- They are sent as data next to the messages, never as part of the instructions, because they contain
  text written by customers.
- A request that is analyzed again doesn't get its own correction, which would give the answer away.
- The prompt doesn't let a correction lower the priority of a message about health or safety.
- A result that a person corrected or rejected isn't reused for identical messages.
- Each result stores how many examples it got. The Learning page uses this to compare results with and
  without examples. This isn't a controlled test: the two groups contain different messages, and only
  reviewed results count.
- Resolving or closing a request without changing its category or priority counts as agreeing with
  the AI. Reopening it takes that back.

**Long runs.** An analysis runs in the background and saves after every batch. Stopping it, or
reaching the API limit, loses nothing that was finished.

**Reports.** Python calculates the figures first. Gemini receives those figures and up to 25 short
summaries, most urgent first. Numbers in the text are then compared with the figures, and any that
don't match are shown as a warning.

**Trends.** The last four weeks are compared with the four before. A change counts only if it is too
large to be ordinary variation: the difference must be at least twice the square root of the two
counts added together. Going from 1 to 3 requests isn't a trend; going from 19 to 61 is.

**Review.** The backend flags every critical or low-confidence result for a person, even if the AI
says that isn't needed. The flag shows while the request is still new.

## When something goes wrong

| Problem | What happens |
| --- | --- |
| Unreadable CSV, missing column or wrong encoding | The file is refused with an explanation |
| Empty message or duplicate row | The row is skipped and counted |
| Missing API key | The app works, but AI features say what to set |
| Gemini limit or outage | Up to 3 retries with growing waits, then the run stops and can be continued |
| Invalid AI answer | One retry, then the request is marked as failed and can be tried again |
| Two people change the same request | The changes are handled one after the other, each logged with the right old value |
| Reviewing an outdated AI result | The review is refused, with a request to reload |
| Wrong mailbox password or server | The check stops, and the Email page says what to fix |
| Many new emails at once | 50 per check; the rest wait for the next one |
| Backend or database not running | Pages load and say that data is unavailable |

## Deliberately left out

Login, several users and deployment aren't part of this version. Every record already belongs to a
user, so login can be added without redesigning the tables.
