# Getting Started (for a fresh machine)

This guide assumes nothing. It walks through: getting the code, running it on your own computer, and — at the very end — putting it on the internet so anyone can use it via a link.

If a step says "open a terminal", that means: PowerShell on Windows, or Terminal on Mac/Linux.

---

## Part 1 — Things to install once

You only do this section once per computer.

1. **Git** — lets you download ("clone") the code from GitHub.
   Download from https://git-scm.com/downloads and install with default options.

2. **Python 3.11 or newer** — the language the backend and the app are written in.
   Download from https://www.python.org/downloads/. On Windows, tick "Add Python to PATH" during install.
   Check it worked: open a terminal and run `python --version` — it should print something like `Python 3.11.9`.

3. **Docker Desktop** — an easy way to run a database on your own computer without installing it directly.
   Download from https://www.docker.com/products/docker-desktop/. After installing, open the Docker Desktop app once and make sure it says "Running" (it needs to stay open in the background while you use the app).

   *(Alternative: skip Docker entirely and use a free cloud database instead — see the box below.)*

> **Don't want to install Docker?** Sign up for a free account at https://neon.tech, create a new project, and copy the "connection string" it gives you — that's a ready-made database you don't have to run yourself. Skip Part 2, Step 1 below and use that connection string instead wherever you see `DATABASE_URL`.

4. *(Optional but recommended)* **A free OpenRouter API key** — this is what lets the app generate real AI questions and AI-grade answers, instead of using its offline fallback questions.
   Go to https://openrouter.ai, sign up, go to "Keys", and create a new key. Also note down the name of at least one free model (OpenRouter lists which ones are free on their models page — free model names typically end in `:free`).
   *You can skip this — the app works without it, just with less variety in its questions.*

---

## Part 2 — Get the code running on your computer

### Step 1: Download the code

Open a terminal, go to the folder where you keep projects, then run:

```bash
git clone <the-github-url-you-were-given>
cd "Duolingo-style AI concepts learner"
```

### Step 2: Start a database

If you installed Docker Desktop, run this once (leave Docker Desktop open):

```bash
docker run -d --name learnly-db -e POSTGRES_USER=learnly -e POSTGRES_PASSWORD=learnly -e POSTGRES_DB=learnly -p 5432:5432 pgvector/pgvector:pg16
```

This downloads and starts a database in the background. You won't see anything happen — that's normal. (If you're using Neon instead, skip this step.)

### Step 3: Set up the backend (the "engine" of the app)

```bash
cd backend
python -m venv .venv
```

Now "activate" that virtual environment (a private, isolated copy of Python for this project only):

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Windows (Git Bash): `source .venv/Scripts/activate`
- Mac/Linux: `source .venv/bin/activate`

You'll know it worked because your terminal prompt now starts with `(.venv)`.

Install everything the backend needs:

```bash
pip install -r requirements.txt
```

This takes a couple of minutes the first time.

Now create your settings file:

```bash
cp .env.example .env
```

Open the new `.env` file in a text editor and fill in:

- `DATABASE_URL` — if you used the Docker command above, use exactly this:
  `postgresql+psycopg://learnly:learnly@localhost:5432/learnly`
  (If you used Neon instead, paste the connection string Neon gave you, but change its `postgresql://` prefix to `postgresql+psycopg://`.)
- `SECRET_KEY` — any long random string of letters/numbers (this signs login sessions; just mash the keyboard for 40+ characters).
- `OPENROUTER_API_KEY`, `MODEL_PRIMARY`, `MODEL_FALLBACKS` — only if you got a key in Part 1, step 4. Otherwise leave blank — the app still works.

Set up the database tables and starter content:

```bash
python -m alembic upgrade head
python -m scripts.seed_concepts
python -m scripts.seed_knowledge_base
python -m scripts.seed_demo_user
```

Each of these prints a short summary when it finishes. The `seed_knowledge_base` one downloads a small AI model the first time (for understanding text) — this can take a minute, that's normal.

Start the backend:

```bash
uvicorn app.main:app --reload
```

Leave this terminal window open and running. You should see a line like `Uvicorn running on http://127.0.0.1:8000`.

### Step 4: Set up the app you actually look at (the Streamlit frontend)

Open a **new** terminal window (leave the backend one running) and go back to the project folder:

```bash
cd streamlit_app
python -m venv .venv
```

Activate it the same way as before (Windows PowerShell: `.venv\Scripts\Activate.ps1`, etc.), then:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Open `streamlit_app/.env` and check `API_BASE_URL=http://localhost:8000` (that should already be correct — it's pointing at the backend you started in Step 3). Leave `POSTHOG_API_KEY` blank unless you have a PostHog account (see `docs/POSTHOG_SETUP.md`).

Start the app:

```bash
streamlit run app.py
```

Your browser should open automatically to `http://localhost:8501`. If not, open that link yourself.

### Step 5: Try it out

- Log in with the built-in demo account: **demo@example.com** / **Demo1234!**
- Or click "Sign up" and make your own account.
- Click "Practice" on the first (unlocked) concept and answer a question.

If something goes wrong, see **Troubleshooting** below.

---

## Troubleshooting

- **"Could not reach the API"** on the Streamlit side → the backend terminal (Step 3) probably isn't running, or crashed. Scroll up in that terminal window to read the error.
- **A database connection error when starting the backend** → Docker Desktop isn't running, or `DATABASE_URL` in `backend/.env` doesn't match what you actually set up. Double check Docker Desktop shows the container running (`docker ps` should list `learnly-db`).
- **"Address already in use" / port errors** → something else on your computer is already using port 8000 or 8501. Close the other program, or start these with a different port: `uvicorn app.main:app --reload --port 8010` (and update `API_BASE_URL` in `streamlit_app/.env` to match).
- **Questions all look the same / never change** → you haven't set an `OPENROUTER_API_KEY`. That's expected — the app falls back to a small set of offline template questions. Add a key (Part 1, step 4) for real AI-generated variety.

---

## Part 3 — Putting it on the internet (deployment)

This makes the app reachable by anyone with a link, without your own computer needing to be on. It uses three free services. Do these in order.

### 1. The database — Neon

1. Go to https://neon.tech and sign up (free).
2. Create a new project.
3. In the Neon dashboard, open the SQL editor and run: `CREATE EXTENSION IF NOT EXISTS vector;`
4. Copy the "connection string" shown in your project dashboard — it looks like `postgresql://user:password@ep-something.neon.tech/dbname`. Change `postgresql://` to `postgresql+psycopg://` at the start. Save this somewhere — you'll paste it into Render in the next step.

### 2. The backend — Render

1. Push your code to GitHub if you haven't already (`git push`).
2. Go to https://render.com and sign up (free), connecting your GitHub account.
3. Click "New +" → "Web Service", and pick this repository.
4. Set:
   - **Root directory**: `backend`
   - **Build command**: `pip install -r requirements.txt`
   - **Start command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Under "Environment", add the same variables you put in `backend/.env` locally (`DATABASE_URL` — this time your Neon connection string, `SECRET_KEY`, `OPENROUTER_API_KEY`, `MODEL_PRIMARY`, `MODEL_FALLBACKS`, `EMBEDDING_MODEL_NAME`, `CORS_ORIGINS`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `ENVIRONMENT=production`).
6. Click "Create Web Service". Render will build and start it — watch the logs until it says the server is running.
7. Once it's live, open a "Shell" tab from the Render dashboard for this service and run the same one-time setup commands from Step 3 above (`python -m alembic upgrade head`, then the three `seed_` scripts).
8. Copy the URL Render gives your service (something like `https://learnly-backend.onrender.com`) — you need it for the next step.

*Note: Render's free tier "falls asleep" after 15 minutes of no traffic and takes a few seconds to wake back up on the next request — visit the URL once before showing it to anyone, to wake it up first.*

### 3. The frontend — Streamlit Community Cloud

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click "New app", pick your repository, and set:
   - **Main file path**: `streamlit_app/app.py`
3. Under "Advanced settings" → "Secrets", add:
   ```
   API_BASE_URL = "https://learnly-backend.onrender.com"
   POSTHOG_API_KEY = ""
   POSTHOG_HOST = "https://us.i.posthog.com"
   ```
   (use the real Render URL from the previous step)
4. Click "Deploy". After a minute or two you'll get a public link like `https://your-app-name.streamlit.app` — that's the link you share with anyone.

That's it — the database, the backend, and the app you interact with are now all running on the internet instead of your own computer.
