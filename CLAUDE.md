# CLAUDE.md: AI Personal Coach

The rules of this repository. Read this before making any change.

## Overview

A web app where the user talks to a coach that plans their day. The big picture is in `plans/PLAN.md`, and
the current work is in the latest `plans/plan-YYYY-MM-DD.md`.

The project is also for learning React, databases and agents: prefer simple, readable code.

## Layout

```
ai_personal_coach/
├── .github/workflows/ci.yml # the checks GitHub runs at each push
├── config.toml              # settings, committed
├── .env                     # secrets, NEVER committed (template: .env.example)
├── pyproject.toml           # dependencies and project metadata
├── uv.lock                  # the exact versions, written by uv: never edit it by hand
├── coach/
│   ├── config.py            # loads config.toml and .env
│   ├── models.py            # Goal, Task, Routine, Milestone (a mini goal)
│   ├── planning.py          # Planner: the rules of the app, without SQL or JSON
│   ├── repositories.py      # Storage interface: what the app needs to keep its data
│   ├── recurrence.py        # when a routine happens (RRULE)
│   ├── api/
│   │   ├── app.py           # FastAPI endpoints used by the web app
│   │   ├── schemas.py       # the JSON sent and received, same fields as types.ts
│   │   └── mappers.py       # converts between the schemas and the models
│   ├── chat/                # the chat agent
│   │   ├── agent.py         # Agent: the loop, works with any list of tools
│   │   ├── tool.py          # @tool: turns a function into a tool
│   │   ├── planning_tools.py # the tools: manage the tasks, the routines and the mini goals
│   │   └── prompts.py       # the instructions given to the model
│   └── storage/
│       ├── sqlite.py        # SQLite version: the connection and the transactions
│       ├── goals.py, tasks.py, routines.py, milestones.py # the queries, one file per subject
│       ├── schema.py        # the SQLite tables, and the migrations
│       └── mappers.py       # converts between the SQLite rows and the models
├── data/                    # SQLite database, ignored by Git
├── docs/                    # the images of the README
├── plans/                   # the big picture and the daily plans
├── tests/                   # fake_openai.py is the fake model used by the tests
└── web/src/                 # React app
    ├── App.tsx, Menu.tsx    # the frame: the menu, the current page and the coach
    ├── api.ts               # all the calls to the API
    ├── types.ts             # the shape of the data, same fields as schemas.py
    ├── useList.ts           # loads a list of goals, tasks, routines or milestones
    ├── pages/               # Today, History, a goal
    ├── goals/, milestones/, tasks/, routines/, chat/, calendar/ # one folder per subject
    └── shared/              # what several subjects use
```

If you add a module, update this layout.

## Python

- Python 3.12+. Prefer the standard library and few dependencies, declared in `pyproject.toml`.
- Use `uv`, not `pip`: `uv sync` to install, `uv add httpx` to add a dependency (`--dev` if only the tests need
  it), `uv run ...` to run a command. Commit `uv.lock`.
- Start every file with `from __future__ import annotations`, and type all function signatures.
- Format with `uv run ruff format`, lint with `uv run ruff check`.
- No `print()` in `coach/`: use `logger = logging.getLogger(__name__)`.
- Write a docstring only when the name and signature are not enough.
- Catch specific exceptions, never a bare `Exception`. Leave no commented-out code.
- Use `httpx` for HTTP calls, not `requests`.

## Models and storage

- The app's data structures live in `models.py`, without SQL or JSON.
- The API and the coach's tools use the `Planner`, never the storage directly. The rules live in `planning.py`:
  what is allowed, and what changes together. A `Planner` method is one transaction.
- The `Planner` uses the `Storage` interface. Only `get_storage()` in the API chooses the implementation.
- `models.py`, `recurrence.py`, `planning.py` and `repositories.py` never import `api/`, `chat/` or `storage/`.
- All the SQL lives in `storage/`: the tables in `schema.py`, the queries in
  `goals.py`, `tasks.py` and `routines.py`. These classes receive the connection, they never open it, and they
  contain no rule.
- A task has no status: it is done when `completed_at` is set. Today and History are filters, not columns.
- When a routine happens is an RRULE (RFC 5545, the calendar standard), read only by `recurrence.py`.
- When a table changes, `create_tables()` moves the existing data to the new format.

## Chat agent (`coach/chat/`)

- Uses the OpenAI Responses API and the `openai` SDK, with a hand-written loop limited to `max_turns`. No
  agent framework.
- `Agent` knows no tool: it receives a list. Do not add a global registry.
- Write a tool as a typed function with a docstring and `@tool`, in `planning_tools.py`. The schema is
  generated: never write it by hand.
- In a tool, raise `ToolError` for a mistake the model can correct: it is sent back as the tool result.
  Let real bugs raise.
- What the agent plans is saved through its tools, never parsed from its reply.
- Prompts live in `prompts.py`.
- The OpenAI client is passed as a parameter, so tests can replace it.

## Web app (`web/src/`)

- Plain CSS, no library. The colours are variables in `index.css`, for light and dark mode.
- Write a component in this order: props, `useState`, `handle...` functions, `return`. No logic of more than
  one line inside the JSX, and one component per file.
- Bright colours are only for the goals, with `goalColor()`.
- A new file goes in the folder of its subject, or in `shared/` if several subjects use it.
- Change data with `save()` from `App.tsx`: it shows the error, or reloads the screen.
- In JSON, names are in camelCase (`plannedFor`). In Python, they are in snake_case.

## Configuration

- `config.toml` holds the settings, `.env` the secrets. Only `config.py` reads them.
- Never write a secret in code, comments, logs or `config.toml`.

## Tests

- Use `pytest`. Run with `uv run pytest tests/`.
- Never call the real OpenAI API: use `tests/fake_openai.py`.
- Never read or write `data/`: use `tmp_path`.
- For the web app, `npm run lint`, `npm test` and `npm run build` must pass.
- In `web/src/`, test the functions that calculate, not the components. The test goes next to its file:
  `rrule.test.ts`.

## Git

- Conventional Commits: `feat: ...`, `fix: ...`, `chore: ...`, `test: ...`, `docs: ...`.
- Never commit `.env`, `data/`, `.venv/` or `__pycache__/`.

## Not now

Multiple users, login, a CLI, and integrations such as Todoist or Telegram.
