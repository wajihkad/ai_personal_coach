<div align="center">

<img src="web/public/favicon.svg" alt="" width="96">

# Sherpa

**Your guide to the top of your goals** ⛰️

Chess, guitar, running... Tell Sherpa how much time you have, and it plans your day.

<img src="docs/goal-page.png" alt="The page of a goal: mini goals with 1 of 3 reached, then tasks and routines" width="850">

</div>

## ✨ What it does

- 💬 **Plan by talking.** Write "I have 45 min, chess and guitar please": the coach picks the tasks and saves
  them in your Today list.
- 🎯 **See if you really progress.** Each goal has mini goals: real results to reach, such as "Reach 1100 on
  Lichess". The coach plans tasks to get you there, but only you say when one is reached.
- ✅ **Manage your tasks yourself.** Add, change, tick off or delete them without the coach.
- 🔁 **Build routines.** "Guitar on Monday and Wednesday" creates its own tasks.
- 📅 **Look back.** History shows what you did on any day.

## 🧭 How it works

```mermaid
flowchart LR
    web["🖥️ Web app<br/>React"]
    api["🚪 REST API<br/>FastAPI"]
    agent["🤖 Coach<br/>agent and its tools"]
    planner["📋 Planner<br/>the rules"]
    db[("💾 SQLite")]
    openai["☁️ OpenAI"]

    web -->|HTTP| api
    api -->|a click| planner
    api -->|a message| agent
    agent <-->|asks the model| openai
    agent -->|runs a tool| planner
    planner -->|reads and saves| db
```

Your clicks and the coach go through the same `Planner`, so they follow the same rules.

### When you talk to the coach

The agent is a loop: the model asks for a tool, the code runs it and sends back the result, until the model
replies.

```mermaid
sequenceDiagram
    actor You
    participant Coach as 🤖 Coach
    participant Model as ☁️ OpenAI
    participant Planner as 📋 Planner

    You->>Coach: I have 20 min for chess
    loop until the model replies
        Coach->>Model: the conversation and the tools
        Model-->>Coach: use create_task
        Coach->>Planner: create the task
        Planner-->>Coach: saved
    end
    Model-->>Coach: the reply
    Coach-->>You: Planned: one slow game, 20 min
```

## 🚀 Install

You need **[uv](https://docs.astral.sh/uv/getting-started/installation/)** and **Node.js 24**. uv installs Python 3.12+ if you do not
have it.

```bash
# The API: creates .venv with the exact versions of uv.lock
uv sync

# The web app
cd web && npm install && cd ..

# The settings: then write your OpenAI API key in .env
cp .env.example .env
```

> [!NOTE]
> Without an OpenAI key, everything works except the chat.

## ▶️ Run

Use two terminals, both starting from the project root.

```bash
# Terminal 1: the API
uv run uvicorn coach.api.app:app --reload
```

```bash
# Terminal 2: the web app
cd web
npm run dev
```

| What | Where |
|---|---|
| 🖥️ The app | http://localhost:3000 |
| 🔎 The API, to try it | http://localhost:8000/docs |
| 💾 Your data, created the first time with three sample goals | `data/coach.db` |
| ⚙️ The OpenAI model | `config.toml` |

## 🧪 Test

```bash
uv run pytest tests/                         # never calls the real OpenAI API
cd web && npm run lint && npm test && npm run build
```

## 🗂️ Find your way in the code

| Folder | What is inside |
|---|---|
| [`coach/`](coach) | the rules of the app, in `planning.py` |
| [`coach/api/`](coach/api) | the endpoints used by the web app |
| [`coach/chat/`](coach/chat) | the agent, its tools and its instructions |
| [`coach/storage/`](coach/storage) | the SQL |
| [`web/src/`](web/src) | the React app, one folder per subject |
| [`plans/`](plans) | the plan of each day, and the backlog |
