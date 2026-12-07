# FounderReach

Find the right founders. Start meaningful conversations.

FounderReach is a cold-emailing tool for job seekers who want to work at Indian startups. You add your background, it ranks founders from a hand-sourced startup database, and it drafts a short personalised email that you review, edit and **test-send to yourself**. Built for the Proofr Founding Full-Stack Tech Internship assignment.

**It never emails founders.** The test-send recipient is fixed to your own account address on the server. There is no recipient field in the API.

Methodology (approach, data sourcing, email-finding method, costs, limitations): see [`METHODOLOGY.md`](METHODOLOGY.md).

## What it does

| Step | Where | Notes |
|---|---|---|
| Add your background | My Profile | Upload a PDF or type it in. You review and approve before anything is saved. |
| Find the right people | Founder Matches | Ranked by a fixed formula (35/25/20/10/10). Unknown data is shown as unknown. |
| Profile view | Founder page | Background, sources, email status, and why the match was made. |
| Review and send | Email Studio | Generate, edit, preview, copy, regenerate, test-send to yourself. |
| Track outreach | Outreach Tracker | Drafted, Test sent, Contacted, Replied, Archived. Contacted and Replied are set by you. |

Also: Discover Startups (search, filters, bookmarks), Dashboard, Settings.

## Run it (Windows, PowerShell)

Needs: Docker Desktop (running). Optional: Ollama, for local AI features.

```powershell
git clone <your-repo-url> founderreach
cd founderreach
Copy-Item .env.example .env
python -c "import secrets;print(secrets.token_urlsafe(48))"
notepad .env
```

In `.env`, set `SECRET_KEY` (paste the value printed above), `POSTGRES_PASSWORD` (any password), and `ADMIN_EMAILS` (your email, only needed if you want to edit the startup database). Then:

```powershell
docker compose up --build
```

The first build takes several minutes. Then open <http://localhost:3000>. API docs: <http://localhost:8000/docs>. Health: <http://localhost:8000/health>.

The app works with no AI model and no email credentials. Without them it uses rule-based resume parsing, template emails, and saves test emails as `.eml` files in the `outbox` folder.

### Optional: local AI model (no API key)

Ollama runs natively on Windows, not in Docker, to save memory. The backend reaches it at `host.docker.internal:11434`.

```powershell
# install from https://ollama.com/download/windows, then in a NEW PowerShell window:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\test-ollama.ps1
```

The script pulls `qwen2.5:3b` (about 1.9 GB) and checks it returns valid JSON. Model, context size (2048) and temperature (0.4) are set in `.env`. If Docker cannot reach Ollama, run `$env:OLLAMA_HOST="0.0.0.0"; ollama serve` and check <http://localhost:8000/health>.

### Optional: real test emails through Gmail

Create a Gmail App Password, then put `SMTP_USER` and `SMTP_APP_PASSWORD` in `.env` (never in the repo or in chat) and restart. Mail still goes only to your own address.

### Optional: Groq

Set `LLM_PROVIDER=groq`, `GROQ_API_KEY` and `GROQ_MODEL` in `.env`. Not required, and not tested in this project.

## Tests

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
```

The suite covers auth, resume parsing, profile validation, startup and founder CRUD, matching and score bounds, email validation, the recipient lock, the tracker, migrations, and one end-to-end test of the full user journey. The frontend is checked with `npm run typecheck` and `npm run build`; it has no automated UI tests.

## Project layout

```
backend/        FastAPI, SQLAlchemy, Alembic, pytest
  app/api/routes/   auth, profile, startups(+founders), matching, emails, outreach
  app/services/     resume, matching, explain, email generation, email send, email checks, llm
  data/             startups_seed.json (sourced), pending_research.json (not loaded)
  migrations/       Alembic
  scripts/          init_db, seed, email_checks
frontend/       Next.js 14, TypeScript, Tailwind
scripts/        test-ollama.ps1
```

## Data

The seed database currently holds **7 startups and 15 founders**, each with source URLs and a verification date, read from public Y Combinator pages. One shared company email alias (`founders@lab0.ai`, published by Lab0) is stored; every other founder email is `unknown`, and none was guessed. See `METHODOLOGY.md` for how it was sourced and what is missing.

To reset the database: `docker compose down -v` then `docker compose up --build`.

## Safety rules enforced in code

- Test emails go only to the logged-in user's address; extra parameters are ignored (tested).
- Sending is also blocked if the account email matches any stored founder email.
- Unknown facts stay `unknown`; emails are checked against a fact sheet before display.
- Secrets live in `.env` (git-ignored). Resume text is never logged. Uploads are PDF only, max 2 MB.
