# Testing: how each requirement is checked

Run the automated suite: `cd backend; python -m pytest -q` (54 tests, all passing at submission). Items marked **manual** need a person at a browser; items marked **not verified** have no test and no evidence.

## Requirements from the Proofr brief

| Requirement | How it is checked | Where |
|---|---|---|
| Add background: CV upload or profile, facts extracted | Automated: regex extraction only returns terms present in the resume; model output is filtered against the resume text; an empty model answer never erases results; upload rules (PDF only, size limit, bad file); profile validation and de-duplication; nothing saved before approval | `test_profile_startups.py` |
| Ranked people with a reason each | Automated: weights sum to 100%, strong and weak matches, score bounds with empty input, unknown data is neutral and flagged, custom weights, every factor has evidence, sort and filter, results private per user, explanation falls back to a template and rejects invented numbers | `test_matching.py`, `test_matches.py` |
| Profile view of each person | Automated: founder endpoint returns sources and startup; the end-to-end test opens it. Manual: page layout | `test_workflow.py` step 7 |
| Short personalised email, reviewed and edited | Automated: template passes validation for full, minimal and empty profiles; validator rejects short text, wrong company, clichés, unfilled placeholders, invented technologies and numbers; invalid model output falls back; edit, regenerate and privacy between users | `test_emails.py` |
| Test send to yourself only; never real people | Automated: recipient is always the account email even when a query parameter, JSON body and header try to change it; blocked if account email equals a stored founder email; SMTP failure returns a clear error and logs it; local outbox mode writes a file addressed to the user. Manual: open the `.eml` in `outbox` | `test_emails.py` |
| Track outreach | Automated: manual statuses only, `test_sent` cannot be set by hand, search and filters, stats, event timeline | `test_emails.py`, `test_workflow.py` |
| Own startup database, sourced | Automated: every seed record has a source URL and no guessed email; seeding twice does not duplicate; startup and founder create, read, update and delete, admin only, source required | `test_seed.py`, `test_profile_startups.py` |
| Founder-email method and cost per 1,000 | Syntax and MX logic tested with a fake DNS resolver; the code never reports "verified". The cost table is documentation, not a test. MX checks were run against 6 real startup domains on 2026-12-07 and all have mail servers (output summarised in `METHODOLOGY.md`). **Not verified:** any mailbox, and no real email lookups were run | `test_email_checks.py`, `METHODOLOGY.md` |
| No paid keys, free tools only | The whole suite runs with the AI model switched off; the app runs with templates and a local outbox. Manual: your Docker run worked without any key | `conftest.py`, README |
| No keys in the repository | Manual: `git ls-files` must not list `.env`; `.env.example` holds placeholders only | see checklist |
| Methodology doc with the required headings, in order | Automated: heading names and order | `test_docs.py` |

## Requirements from the build prompt

| Item | Status |
|---|---|
| Auth: sign up, login, logout, protected routes, hashed passwords | Automated, `test_auth.py` |
| Migrations match the models; existing databases are stamped, not recreated | Automated, `test_migrations.py` (SQLite only; Postgres is exercised by your Docker run) |
| Full journey: sign up, upload resume, extract, approve, discover, score, founder page, generate, edit, test-send, tracker | Automated, one test in `test_workflow.py` |
| Frontend | Type-checked and built (`npm run typecheck`, `npm run build`). **No automated UI tests.** Covered by the manual checklist below |
| Real local model in the app | One real JSON request to `qwen2.5:3b` succeeded (and returned empty skill lists, which is why regex is the base). The full resume-to-profile path with the real model is **not verified**; tests mock the model |
| Real Gmail SMTP | **Not verified.** Tests use a fake SMTP server |
| Deployment to a public URL | Not done; delivered as a repository with setup steps |
| Load, penetration and accessibility testing | Not done |

## Manual checklist (about 15 minutes, in a browser at http://localhost:3000)

Start fresh: `docker compose down -v` then `docker compose up --build`. Tick each item.

1. Open the site while logged out and visit `/discover`: you should be sent to the login page.
2. Create an account with a password under 8 characters: it should be refused. Then create it properly.
3. My Profile: choose a `.txt` file. Expect "Only PDF files are accepted".
4. Upload your real resume (PDF). Check every extracted field against the PDF. Fix anything wrong, add industries, locations and roles, then Approve & save. The badge should turn green.
5. Reload the page: your saved profile should still be there.
6. Discover Startups: you should see 7 startups. Search "hiring", filter by industry, filter skill "Python". Bookmark one: its card should jump to the top and the header should say "1 saved". Click "Saved only (1)": only that card remains. Bookmark a second one: both are listed first. Reload: bookmarks and ordering persist. Remove a bookmark: the card drops back into name order. With nothing saved, "Saved only" shows "No saved startups here".
7. Founder Matches: click Run matching. Check that the order makes sense for your profile, that every factor has an evidence line, and that the scores are between 0 and 100.
8. Click "Write a clearer explanation" on one match. Expect either a short sentence or the rule-built one, and a label saying which wrote it.
9. Open a founder page (try Onkar Borade at Lab0). Check the background, LinkedIn, sources and email status match what YC shows. Check a founder with unknown data shows "Unknown".
10. Write email: it should open in Email Studio with a word count between 80 and 130. Read every sentence and confirm each fact is true about you and about the company.
11. Edit the subject and body, save, reload: your edits must persist. Regenerate: it should warn before replacing your edits.
12. Send test to myself. Then in PowerShell: `Get-ChildItem .\outbox` and `Select-String -Path .\outbox\*.eml -Pattern "^To:"`. The To line must be your own email address, and the file must say it was not sent to the founder.
13. Outreach Tracker: the draft should show "Test sent". Change another draft to Contacted and Replied, search by founder name, and filter by status. Confirm "Test sent" cannot be chosen by hand.
14. Dashboard: the counts should match the tracker. Settings: the test recipient should be your own email, marked locked.
15. Log out, then press the browser Back button: protected pages should not show your data.

## Before you submit

```powershell
cd backend
python -m pytest -q
cd ..
git ls-files | Select-String -Pattern "^\.env$|node_modules|pytest_cache|__pycache__"
Select-String -Path METHODOLOGY.md -Pattern "TODO"
```
The first command should end with `54 passed`. The second and third should print nothing.
