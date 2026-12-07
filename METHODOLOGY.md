# FounderReach: Methodology

*Everything below describes what exists in the repository at submission. Features that are not built are labelled "proposed". Figures come from my own runs or are cited with their source and date.*

## Approach

**The problem as I understood it.** Mapped-style outreach has four steps: the user adds a background, the tool finds people, ranks them by what they share with the user, and writes a personal email the user reviews before sending. The brief asks me to rebuild this for startups in India, with my own sourced database, no paid keys, and no emails to real founders.

**What I built.** A working end-to-end app: sign up, upload a CV or type a profile, review and approve the extracted facts, browse a startup database, see founders ranked with the evidence behind each score, open a founder profile, generate and edit an email, test-send it to myself, and track it through a pipeline.

**From a minimal brief to a product.** I ordered the work by what the brief rewards most: a flow that runs end to end on a real sample first, then honest data, then the methodology, then UI. Three product decisions shaped the rest:
1. *Trust over polish.* The tool must never state something it does not know. Unknown stays "unknown" in the database, the score, the founder page and the email.
2. *Safety by construction.* Because the brief forbids emailing founders, the API has no recipient field at all, instead of a field that is merely hidden.
3. *Works without AI.* A small local model proved unreliable in my own test (see Tools), so every AI feature has a deterministic fallback and the app is fully usable without any model.

## Data sourcing

**Sources used.** Public Y Combinator pages for Indian startups: the India and India-SaaS list pages, individual company pages, founder profiles, and Lab0's YC launch post. Also one YC job page, one Accel job-board page (for stage), and one press report for two founder names. Every record stores its source URLs and the date I checked them.

**What I actually collected: 7 startups and 15 founders** (Clueso, DrDroid, Mantys, Lab0, Peoplebox.ai, Hiration, CORE). I read each company page individually and kept only what a page stated. A further 9 startups are confirmed on YC's India SaaS list (name, location) but have no founder data yet; they sit in `backend/data/pending_research.json` and are **not** loaded. Four companies on that list are marked acquired and were excluded. Three more names from a 2023 press article were left out because I could not confirm they are still operating.

**Selection criteria: why these are companies I would want to work at.** I wanted places where a junior engineer works close to the founders and owns real product. So I filtered for: based in India; early-stage with small teams, as listed on their YC pages; B2B, AI, SaaS or developer-tool products, which suit a backend and data skill set (Python, Go, PostgreSQL); listed as active; founders named on a source page; and, where visible, signs of hiring (Lab0 and DrDroid list open roles on YC). I also deliberately included hiring and career-tech companies (Peoplebox.ai, Hiration) because that is the space this role works in. These are my own criteria applied to public information. I did not judge culture, pay or growth, because the sources do not show them.

**Coverage.** Six startups in Bengaluru and one in New Delhi. SaaS, enterprise AI, HR tech and recruiting, developer tools and generative AI. No fintech, and nothing from Mumbai, Hyderabad, Pune or Gurugram yet. This is a real gap.

**Data quality.** Clueso, Lab0, Peoplebox.ai, Hiration and CORE are the strongest records: company page plus founder bios from YC. DrDroid has founder names but no backgrounds. Mantys's founder names come from a 2023 press report, which is the weakest source. Tech stacks are empty for every startup because no source stated them, and most stages are `unknown` because a YC batch is not a funding stage. Four founders have LinkedIn URLs: three from Lab0's launch post and one from a link on Peoplebox's YC page. Lab0 and Peoplebox are the only records that mention hiring signals (Lab0 lists open engineering roles on its YC page).

**Terms of use.** I read pages individually and wrote the seed file manually from what they said. I ran no crawler. I did not review each site's full terms of service, so any bulk collection would need that review first.

## Email-finding method

**Implemented**
- Founder emails are stored only if published on an official page. **Only one published address was found: `founders@lab0.ai`, a shared company alias that Lab0 publishes on its YC launch post for contacting its founders. It is stored on all three Lab0 founders and marked `published`. Every other email is `unknown`.** The app still cannot send to it.
- Syntax check and MX check (`backend/app/services/email_checks.py`, run with `python -m scripts.email_checks`), with unit tests. The code returns `mx_ok` at best. It never reports "verified", because a domain accepting mail does not prove a mailbox exists.
- Common address patterns (`first@`, `first.last@`, and so on) can be generated for display, labelled as guesses, and are never saved.

**Result on my sample:** On 7 December 2026 I ran the MX check on the 6 startups with a known website (Mantys was skipped because its website is unknown). All 6 domains have mail servers: five (Clueso, DrDroid, Lab0, Peoplebox.ai, Hiration) use Google's mail servers, and CORE (getcore.me) uses an Amazon inbound-mail service. This shows those domains accept email. It does **not** show that any founder's mailbox exists: I checked no founder address, because the only published address is Lab0's shared alias, and I ran no mailbox-level verification.

**Proposed (not built)**
1. Identify the founder from an official page or accelerator listing.
2. Get the company domain from its website.
3. Look for a published address on that site first; use guessed patterns only as candidates.
4. Run syntax, then MX, then a catch-all test.
5. Verify the surviving candidates with a paid verifier. A self-run SMTP mailbox probe is unreliable: many mail servers accept everything or block probes, and consumer ISPs commonly block outbound port 25.

**Cost per 1,000 founders.** Prices are USD list prices as reported by comparison pages that read the vendors' pages in October to November 2026. Check the vendor's page before buying; I have not bought or used any of these.

| Item | Published price |
|---|---|
| Hunter, 1 credit per email found, 0.5 per verification (Hunter help centre) | Starter $49/month for 2,000 credits ($34/month billed yearly); Growth $149/month for 10,000 ($104 yearly); Scale $299/month for 25,000 ($209 yearly) |
| ZeroBounce verification | $129 for 10,000 ($12.90 per 1,000); $649 for 100,000 ($6.49 per 1,000) |
| NeverBounce verification | about $4 to $5 per 1,000 in most sources; one source lists $8 per 1,000 at 100,000 |

The cost per 1,000 founders is: (emails found × credits per find) + (emails verified × credits per verification), multiplied by the credit price. **I have not measured a hit rate**, because I ran no lookups. A competitor's blog claims Hunter returns an email on about a third of lookups; I treat that as unconfirmed. Scenario costs, using Hunter's pay-per-found-email credits and verifying every found email (1.5 credits each), assuming misses are not charged:

| Assumed hit rate | Credits per 1,000 founders | Growth, billed yearly ($10.40 per 1,000 credits) | Starter, monthly ($24.50 per 1,000 credits) |
|---|---|---|---|
| 30% | 450 | about $4.70 | about $11.00 |
| 60% | 900 | about $9.40 | about $22.10 |

These are scenarios, not results. The free path (published emails plus my own syntax and MX checks) costs no money but yields fewer and less certain addresses, and costs my time.

## Matching and personalisation

**Scoring.** A deterministic weighted sum in Python, no AI involved: technical skills 35%, industry interest 25%, experience relevance 20%, location 10%, career goals 10%. Weights are set in `.env` and normalised to 100%. Each factor returns a 0 to 1 score and a plain-text evidence line (for example "Shared technologies: go, postgresql").

**Weight choice.** These are my judgment, not tuned on data, because I have no outcome data to tune on. Skills weigh most because they are the most direct signal for an engineering role; industry next because interest drives whether the work is wanted.

**Unknown data.** A missing value scores a neutral 0.5 and is flagged "Unknown" in the UI. When a startup has no tech stack but has a description, skills are matched against the description instead, and that is shown in the evidence line. In a run with a realistic test profile (Python, Go, PostgreSQL, Docker; HR tech and SaaS; Bengaluru; backend roles) on the 7-startup seed, scores ranged from 13 to 50, with Peoplebox.ai first because its industry matched. That is a plausible order, but seven companies is too few to say the ranking is good.

**Explanation.** Every match gets an instant, rule-built reason from the evidence. An optional button asks the model for a clearer two-sentence version; it is discarded in favour of the rule-built one if it adds a number not in the evidence or is the wrong length.

**Keeping each email true and personal.** The email is built from a fact sheet: my approved profile, plus the startup's and founder's sourced fields, with unknown values removed. Before display, a validator checks: 80 to 130 words; the founder's first name and company name appear; no cliché or fake-connection phrases (such as "we met" or "huge fan"); no unfilled placeholders; no technology from a list of about 45 common ones unless it is in the fact sheet; no number that is not in the fact sheet. A draft that fails is replaced by a template built only from the fact sheet. **Limit:** the validator cannot catch every false claim. An invented employer name or project, for instance, would pass the technology and number checks. That is why you must review every email, and why the AI path is optional.

## Tools and AI used

- **Model:** Ollama running `qwen2.5:3b` on CPU, context 2048, temperature 0.4, chosen for an 8 GB laptop without a GPU. No API key is needed. Groq is supported as an optional provider through its REST API, but I have not used it and did not verify its model list or free-tier limits.
- **My own test:** one request to the local model took 21.1 seconds including the first model load, and returned valid JSON, but with **empty** skill and language lists on text that clearly named four skills. That finding led to the design in which regex extraction is the base and the model can only add to it, and every skill it adds must literally appear in the resume. A regression test covers this.
- **Resume reading:** PyMuPDF for text, regex section splitting, and only a compact slice (about 2,000 characters) sent to the model, once per upload.
- **Other libraries:** FastAPI, SQLAlchemy, Alembic, Pydantic, bcrypt, PyJWT, httpx, dnspython, pytest; Next.js, React, Tailwind CSS, lucide-react.
- **Development:** I used Claude (Anthropic) as an AI coding assistant throughout: to plan the architecture and milestones, write the backend, frontend and tests, research the startup data and vendor prices with web search, and draft these documents. I ran every milestone on my Windows laptop with Docker Compose, tested the screens by hand, and fed back what failed. Manual testing found problems the automated suite had missed: re-saving an approved profile crashed the server (fixed, with a regression test), and bookmarks did nothing visible (now saved startups sort first and can be filtered). I reviewed the data and the decisions, and I am responsible for them.

## Tech stack and architecture

Next.js 14 and TypeScript frontend; FastAPI backend with SQLAlchemy and Alembic migrations; PostgreSQL 16; everything started by `docker compose up`, except Ollama, which runs natively on Windows to save memory. The browser talks to the API with an httpOnly cookie holding a JWT. Business logic is in service modules, separate from the routes.

Why: FastAPI and Postgres are what I know best; Docker makes the setup reproducible for a reviewer; keeping scoring, validation and the send restriction as plain code means they are testable and do not depend on a model.

**Differences from my original plan.** No shadcn/ui (hand-built components), no charts, no semantic embeddings, no Supabase, and no hosted deployment: the app is delivered as a GitHub repository with setup steps, which the brief allows.

## Costs

- **Building and running it:** no cash cost. Docker, Ollama and PostgreSQL run locally; there are no API keys.
- **Time cost:** local model calls take tens of seconds on my CPU. That is why explanations are generated on demand.
- **At larger scale (proposed, not measured):** the main costs would be email finding and verification (the table above), hosted PostgreSQL, hosting for the app, and AI inference, either a self-hosted model on a GPU or a paid API. I have no measured figures for hosting or inference, so I give none.

## Limitations and trade-offs

**Works (tested):** sign up and login; CV upload and review; profile approval; startup search and filters; ranked matches with evidence; founder pages with sources; email generation with validation and template fallback; edit, save, copy, preview, regenerate; test-send locked to my own address (through Gmail SMTP when configured, otherwise written to a local outbox file); tracker with manual statuses; migrations; 54 backend tests including one that walks the whole user journey.

**Does not work or is missing**
- The database has only 7 startups and 15 founders, mostly in Bengaluru, with one shared published email alias, four LinkedIn URLs, no tech stacks, and mostly unknown stages.
- With this little data, the ranking is a demonstration of the method, not a reliable recommendation.
- Mantys's founder names rest on a 2023 press report.
- Email discovery and mailbox verification are described, not built into the app; only syntax and MX checks exist.
- The local 3B model is unreliable for extraction; AI output needs human review.
- The frontend has been type-checked and built, and I walked through every page by hand locally in Docker (the checklist is in `TESTING.md`), but it has no automated UI tests.
- Not deployed to a public URL.
- Tests ran on Linux during development; the Docker run was on my Windows machine.

**Not yet verified by me:** real Gmail SMTP delivery (tests use a fake SMTP server) and the AI resume path end to end with the local model (tests use a mocked model, apart from one real JSON call).

**Cut on purpose:** hosted deployment, charts, semantic matching, real founder emailing (forbidden by the brief), open and reply tracking (the app cannot know them, so "Contacted" and "Replied" are statuses I set myself).

## Beyond the product

*All of this is proposed; none is built.*

- **How this goes beyond Mapped:** Mapped serves investment banking. This version targets Indian startups, where founders can be reached directly and one short, honest email beats volume. What I built differently: every fact carries a source and unknown stays unknown, scores are explainable down to the evidence line, and the send step is locked to the user's own address. The ideas below are what I would add next.

- **Follow-up sequences:** suggest a follow-up date and a short second email, and stop when I mark a reply.
- **Hiring-signal detection:** read public careers and job pages (for example a startup's YC jobs page) and boost companies that are hiring for my target role.
- **Founder relationship mapping:** find real overlaps from public bios, such as the same college or a past employer, and use only those as email hooks.
- **Better ranking:** semantic matching with embeddings, then learn from which emails get replies once there is real outcome data.
- **Reply classification:** let me paste a reply and have it labelled (interested, not now, no), to update the tracker.
- **Analytics:** reply rate by industry, subject line and email length, from my own recorded outcomes.
- **Job discovery:** list open roles at ranked startups so outreach can be targeted.
- **CRM export:** export the tracker to CSV or a CRM.
- **At scale:** a background queue for model calls, caching, pgvector for similarity, and a review of India's data-protection rules for storing founder details before collecting more.
- **If I owned the product:** I would start with quality of data over quantity, because a short list of accurate, current founders makes a person send the email, while a long list of stale ones destroys trust. Distribution would come from a community that already trusts the list.
