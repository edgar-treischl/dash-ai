# Deploy the RAG backend with Docker

This guide deploys the API, SQLite storage, and Ollama with Docker Compose. It
does not deploy the frontend.

## Requirements

- Docker Engine or Docker Desktop with the Compose plugin.
- Internet access to download the container images and the Ollama model.
- Enough disk space and memory for the images, model, and knowledge database.
  Model download and inference can take several minutes, especially on CPU.

Run the following commands from the repository root on the deployment host.
The host does not need a separate Python or Ollama installation.

## Start the services

```bash
mkdir -p data/knowledge
docker compose up --build -d
docker compose ps -a
```

Compose starts Ollama, downloads the default `mistral` model, and starts the
API after the model pull succeeds. The model and SQLite database are stored in
Docker named volumes, so they persist when containers are recreated.

Check the API and inspect logs:

```bash
curl --fail http://127.0.0.1:8000/health
docker compose logs --tail=100 ollama-model-init api
```

The health endpoint checks that the API process responds; it does not verify
model inference or retrieval. The Docker setup has been tested with TinyLlama;
the default Mistral model has not yet been tested end-to-end.

## Add knowledge and query

Place Markdown files in `data/knowledge/` on the host. This directory is
mounted read-only at `/knowledge` inside the API container. Importing copies
their contents into SQLite; adding files alone does not index them.

```bash
docker compose exec api dash-ai ingest /knowledge
docker compose exec api dash-ai list
```

To import one file, use its container path, for example
`docker compose exec api dash-ai ingest /knowledge/notes.md`. Re-run ingestion
after changing files. The CLI requires Ollama and the configured model to be
available, including for ingestion and listing. Files with the same basename
can overwrite each other's indexed chunks. Re-ingesting a shortened file can
also leave old chunks in the database; remove obsolete chunks separately with
`dash-ai delete` using their document IDs.

Send a question to the API:

```bash
curl --fail-with-body http://127.0.0.1:8000/api/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What do the documents say about Dash AI?"}'

curl --fail-with-body 142.93.106.126:8000/api/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What do the documents say about Dash AI?"}'
```

The JSON response contains the answer and retrieved sources. For streamed
server-sent events, use `/api/query/stream` instead:

```bash
curl --no-buffer --fail-with-body http://127.0.0.1:8000/api/query/stream \
  -H 'Content-Type: application/json' \
  -d '{"question":"What do the documents say about this topic?"}'
```

The streaming endpoint emits answer chunks and may emit an `error` event; it
does not currently return a separate source list.

## Configuration

Compose reads variables from the shell or a root-level `.env` file. For example:

```dotenv
API_BIND=127.0.0.1
API_PORT=8000
MODEL_NAME=mistral
MODEL_TIMEOUT=120
```

After changing settings, run `docker compose up -d` to recreate affected
containers. Supported model settings are `MODEL_NAME`, `MODEL_TEMPERATURE`,
`MODEL_TOP_P`, `MODEL_NUM_CTX`, `MODEL_TIMEOUT`, and `MODEL_MAX_RETRIES`.
The defaults are defined in `compose.yaml`. Changing `MODEL_NAME` triggers
the model initialization service to pull that model. Use an untagged model
name: the current model availability check does not support names with tags.

Compose sets `OLLAMA_HOST`, `STORAGE_PATH`, and `DATA_DIR` inside the container;
host values for those variables do not override the Compose configuration.
Other settings come from `config/settings.yaml` copied into the image; rebuild
with `docker compose up --build -d` after changing that file.

## Security and operations

The API binds to `127.0.0.1` by default and has no built-in authentication.
Do not expose it directly to the internet. For remote access, use a properly
configured reverse proxy with TLS and authentication, network restrictions,
and an appropriate CORS policy. The API currently allows all CORS origins.
Only change `API_BIND` to `0.0.0.0` if network access is protected.

The `app_data` volume contains the SQLite database, including imported content
and conversation history. The `ollama_data` volume contains downloaded models.
Back up the database regularly to a secure location. For a consistent SQLite
backup while the API is running:

```bash
docker compose exec -T api python -c \
  'import sqlite3; src = sqlite3.connect("/app/data/knowledge.db"); dst = sqlite3.connect("/tmp/knowledge-backup.db"); src.backup(dst); dst.close(); src.close()'
docker compose cp api:/tmp/knowledge-backup.db ./knowledge-backup.db
docker compose exec -T api rm /tmp/knowledge-backup.db
```

Keep the backup outside the repository and protect it as sensitive data. If the
database has not yet been initialized, ingest a document or run `dash-ai list`
first. Original Markdown files should also be backed up separately.

To stop the stack without deleting data:

```bash
docker compose down
```

Do **not** add `--volumes` unless you intend to delete the database and
downloaded models. To start it again, run `docker compose up -d`.

If startup or requests fail, inspect `docker compose ps -a` and
`docker compose logs --tail=100 ollama ollama-model-init api`. Check model
download completion, available disk and memory, and whether the model timeout
is long enough. The standard query endpoint has a separate 300-second timeout.
