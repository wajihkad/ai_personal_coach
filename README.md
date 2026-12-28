# AI Personal Coach

A coach that plans your day across everything you are learning: chess, guitar, piano...

Write one sentence, such as "I have 45 min, chess and guitar please". The coach picks the tasks, saves
them, and they appear in your Today list, ready to tick off.

It is also a task manager: add, change and delete tasks yourself, look at one goal, or find what you did on
any day in History.

## How it works

```
React (web/)  ->  REST API (coach/api/)  ->  agent (coach/chat/)  ->  OpenAI
                         |                        |
                         +---- SQLite (coach/storage/)
```

The agent is a loop: the model picks a tool (list the goals, create a task, change a task...), the
code runs it and gives back the result, until the model replies.

## Install

You need Python 3.12+ and Node.js.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env           # then write your OpenAI API key in .env

cd web && npm install
```

Without a key, everything works except the chat.

## Run

Use two terminals, both starting from the project root.

```bash
# Terminal 1: the API
source .venv/bin/activate
uvicorn coach.api.app:app --reload

# Terminal 2: the screen
cd web
npm run dev
```

Open http://localhost:3000. The API can be tried at http://localhost:8000/docs.

The database is created in `data/coach.db` the first time, with three sample goals. The OpenAI model is set
in `config.toml`.

## Test

```bash
pytest tests/                                # never calls the real OpenAI API
cd web && npm run lint && npm run build
```
