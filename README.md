# FounderReach

Find the right founders. Start meaningful conversations.

FounderReach is a cold-emailing tool for job seekers who want to work at Indian startups. You add your background, it ranks founders from a hand-sourced startup database, and it drafts a short personalised email that you review, edit and **test-send to yourself**. Built for the Proofr Founding Full-Stack Tech Internship assignment.

**It never emails founders.** The test-send recipient is fixed to your own account address on the server. There is no recipient field in the API.

Methodology (approach, data sourcing, email-finding method, costs, limitations): see [`METHODOLOGY.md`](METHODOLOGY.md).

**Hosted link:** none. The brief allows a repository with clear setup steps, so the app runs locally with Docker (see "Run it" below).

## Try it in 5 minutes (for reviewers)

No AI model, API key or Gmail account is needed. After `docker compose up --build`:

1. Open <http://localhost:3000> and create an account.
2. My Profile: upload any text-based PDF resume, or type a few skills and an industry. Review the fields and click **Approve & save profile**.
3. Founder Matches: click **Run matching**. Each score shows its evidence and flags unknown data.
4. Open a founder (for example Onkar Borade at Lab0), then **Write email**. Edit it and click **Send test to myself**.
5. See the result: `Get-ChildItem .\outbox` lists the `.eml` file, and its `To:` line is your own address. The Outreach Tracker shows the draft as "Test sent".

`TESTING.md` maps every requirement to the test that checks it, and lists what is not verified.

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
git clone https://github.com/BasavarajBankolli/Founder-reach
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

### Optional: local AI model with Ollama (no API key)

The app works fully without this. With Ollama running, the app also uses a small open model (`qwen2.5:3b`) to help read resumes, write clearer match explanations, and draft emails. Without it, it uses rule-based parsing and template emails, and tells you which one was used.

Needs: Windows, 8 GB RAM is enough (CPU only, no GPU), and about 2 GB of free disk for the model. Ollama runs directly on Windows, not inside Docker, to save memory. The backend container reaches it at `host.docker.internal:11434` (already set in `.env.example`).

**1. Download and install Ollama**

Either download the installer from <https://ollama.com/download/windows> and run it, or use PowerShell:

```powershell
winget install Ollama.Ollama
```

Then **close PowerShell and open a new window**, so it can find the new command, and check it:

```powershell
ollama --version
```

If it says the command is not recognised, Ollama is probably installed but not on the PATH for this window:

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" --version
$env:Path += ";$env:LOCALAPPDATA\Programs\Ollama"
```

**2. Download the model and test it**

From the project folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\test-ollama.ps1
```

The first line only lets scripts run in this window (Windows blocks unsigned scripts by default); it changes nothing permanently. The script downloads `qwen2.5:3b` (about 1.9 GB, one time), sends one test request, and prints the answer, the seconds taken, and `Valid JSON: YES`. The first call is slow (about 20 seconds on a laptop CPU) because the model has to load into memory.

You can also do it by hand:

```powershell
ollama pull qwen2.5:3b
ollama run qwen2.5:3b "Say hello in five words"
```

A small model sometimes returns empty skill lists in the test. That is expected, and the app is built for it: rule-based extraction is the base and the model can only add to it.

**3. Keep Ollama running**

Leave Ollama running (its icon sits in the Windows system tray), then start the app with `docker compose up --build`.

**4. Check the app can reach it**

Open <http://localhost:8000/health>. You want `"llm_provider":"ollama"` and `"ollama_ready":true`. The Settings page in the app shows the same: "Ollama (local model ready)".

**Troubleshooting**

| Problem | Fix |
|---|---|
| `ollama_ready` is `false` while Ollama is running | Docker cannot reach Ollama. Quit Ollama from the system tray, then run `$env:OLLAMA_HOST="0.0.0.0"; ollama serve` and leave that window open. Recheck `/health`. This makes Ollama listen on your whole network, so close it when you are done. If Windows asks about network access, allow it on private networks only |
| Model not found | Run `ollama pull qwen2.5:3b` again |
| Very slow, or a timeout | Normal on CPU: drafts can take tens of seconds. Raise `LLM_TIMEOUT_SECONDS` in `.env` if needed |
| Out of memory or the laptop freezes | Close other apps. Create `C:\Users\<you>\.wslconfig` containing `[wsl2]` and `memory=3GB` to cap Docker, then restart Docker Desktop. Do not use a model larger than 3B on 8 GB |
| You want no AI at all | Set `LLM_PROVIDER=none` in `.env` |

After editing `.env`, apply it with:

```powershell
docker compose up -d --force-recreate backend
```

To try a different model, `ollama pull <name>`, set `OLLAMA_MODEL=<name>` in `.env`, and recreate the backend as above. Context size (`OLLAMA_NUM_CTX=2048`) and temperature (`LLM_TEMPERATURE=0.4`) are in `.env` too.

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
