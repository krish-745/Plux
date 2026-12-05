# Funda

An academic buddy that assesses a student, plans their courses, and adapts the plan as they show mastery.

## Models (tuned and tested on)

| What | Model | Setting |
|---|---|---|
| Chat and reasoning | **GPT 5.x family: `gpt-5.6-terra`**, reasoning effort low | `LLM_MODEL` |
| Embeddings | **OpenAI `text-embedding-3-large` at 768 dimensions** | `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS=768` |

These are the defaults in `.env.example` and `prototype/.env.example`. Every model call goes through LiteLLM, and the
model, key and endpoint come only from environment variables (`LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`,
`EMBEDDING_MODEL`). No model name, key or endpoint is written in the code or the image.

The defaults route through OpenRouter (`openrouter/openai/...`). To use another provider, change only the settings:

- OpenAI directly: `LLM_MODEL=openai/<gpt-5.x model>`, `EMBEDDING_MODEL=openai/text-embedding-3-large`
- Azure: `LLM_MODEL=azure/<deployment>`, plus `LLM_API_BASE=<your endpoint>`

The shipped vectors are stored under the model name without its provider prefix, so they are reused by any route to
the same embedding model; nothing is re-embedded at start.

Grading, mastery and plans are computed by code (deterministic); the model writes explanations and conversation.

## Start

```sh
cp prototype/.env.example prototype/.env    # then set LLM_API_KEY
docker compose up
```

- App: http://127.0.0.1:3000
- API: http://127.0.0.1:8001
- Database viewer (Adminer): http://127.0.0.1:8080 (server `db`, user and password `funda`)

The first start builds the database from the seed files. Reset to the initial seed with
`POST http://127.0.0.1:8001/api/admin/reset`.

The only outbound call is to the configured model provider. The system runs on CPU, with no GPU.
