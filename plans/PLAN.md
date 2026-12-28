# Plan: AI Personal Coach

Status: design in progress. No code is written from this plan until the design is approved.

## Product

A personal coach you talk to. It plans your learning across several domains (guitar, chess, piano...)
and adapts the plan to what really happens.

The core loop:

> **Plan** today's actions → **Do** them → **Report** how it went → **Adapt** the next plan

- **User:** one person for now. Records carry a `user_id` so other users can be added later.
- **Interface:** a web chat, with a small **Today** panel beside it.
- **AI focus:** planning and adapting.
- **Second goal:** learn React, databases and agents by building this, so each piece stays simple.

**Not in version 1:** accounts and login, multiple agents, calendar, Todoist, Telegram, Lichess.

---

## Target Architecture

```
┌──────────────────────────────────────────────────────┐
│                   Interface Layer                     │
│  ┌──────────────────┐ ┌─────────────┐ ┌────────────┐  │
│  │ Web (React)      │ │ CLI         │ │ Telegram   │  │
│  │ chat + Today     │ │ (optional)  │ │ (future)   │  │
│  └────────┬─────────┘ └──────┬──────┘ └─────┬──────┘  │
└───────────┼──────────────────┼──────────────┼─────────┘
            │ HTTP calls       │              │
   ┌────────▼─────────┐        │ Python       │ Python
   │ REST API         │        │ calls        │ calls
   │ (FastAPI)        │        │              │
   └────────┬─────────┘        │              │
            │ Python calls     │              │
┌───────────▼──────────────────▼──────────────▼─────────┐
│                    Backend Layer                      │
│  ┌─────────────────────────────────────────────────┐  │
│  │ Coach (orchestrator)                            │  │
│  │ gathers context, runs the agent, saves messages │  │
│  └──────────┬──────────────────────────┬───────────┘  │
│  ┌──────────▼───────────┐   ┌──────────▼───────────┐  │
│  │ AI Layer             │   │ Storage Layer        │  │
│  │ one agent + tools    ├───► SQLite: facts        │  │
│  │                      │   │ Markdown: notes      │  │
│  └──────────────────────┘   └──────────────────────┘  │
└───────────────────────────────────────────────────────┘

Domain models (plain dataclasses and enums) are shared by all Python layers.
```

Dependencies point downwards only. The backend never imports an interface.

---

## Interface Layer

An interface shows things to the user and passes their input to the backend. It contains no coaching logic.

- **Web:** React runs in the browser, so it cannot call Python directly. It sends HTTP requests to the
  REST API, which calls the backend.
- **CLI and Telegram:** these are Python programs, so they call the backend functions directly.

Example, when the user sends "I played 30 min of chess":

1. React sends `POST /chat` with the message.
2. The API calls the coach.
3. The agent records the session using a tool, then writes a reply.
4. The API streams the reply back, and React displays it.

Example, when the user ticks off an action:

1. React sends `PATCH /actions/12` with `status: done`.
2. The API updates the database. No AI is involved.

The endpoints above are illustrations. The full list comes from the user journeys.

---

## Backend Layer

### Coach (orchestrator)

For each chat message, it gathers the context, runs the agent, and saves the conversation.

The context is the profile, today's plan, recent check-ins and the coach's notes.
The agent uses tools to look up anything older.

### AI Layer

One agent that loops: think, call a tool, read the result, repeat until it can reply.

- Tools are plain Python functions, so the framework can be changed later.
- Proposed framework: Pydantic AI. Check its current documentation before committing.
- Tests use a fake model and never call a real API.

### Storage Layer

| Store | Holds | Rule |
|-------|-------|------|
| SQLite | goals, plans, actions, check-ins, chat messages | the app must count it or display it |
| Markdown | what the coach learns about the user | only the coach needs to understand it |

`storage/database.py` defines the `Database` interface: the functions the app needs. `storage/sqlite.py`
implements it and holds all the SQL. Only `get_database()` in the API chooses which one is used.
Tests use a temporary SQLite file.

---

## Folder Structure (draft)

```
ai_personal_coach/
├── coach/
│   ├── models/        # dataclasses and enums
│   ├── storage/       # one small module per topic
│   ├── ai/            # agent, tools, prompts
│   ├── coach.py       # orchestrator
│   ├── api/           # FastAPI routes
│   └── cli.py         # optional
├── web/               # React app
├── data/              # SQLite file and notes (gitignored)
└── tests/
```

---

## Design Steps

Each step is approved before the next one starts.

- [ ] 1. User journeys: "I open the app in the morning", "I report a session", "I change my plan"
- [ ] 2. Screens: chat, Today panel, interactive cards
- [ ] 3. Data: tables and notes
- [ ] 4. Agent: tools, context, instructions
- [ ] 5. API: endpoints between React and the backend
- [ ] 6. Build order: small slices that each work from the screen to the database

## Open Questions

- Confirm Plan + Adapt as the AI focus.
- Confirm Pydantic AI as the framework.
- ~~Keep the CLI?~~ Removed on 2026-12-28: the web app replaces it.
