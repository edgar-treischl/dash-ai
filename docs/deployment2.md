# Deploy the RAG backend with Docker

This guide deploys the API, SQLite storage, and Ollama with Docker Compose. It
does not deploy the frontend.

## Requirements

- Docker Engine or Docker Desktop with the Compose plugin.
- Internet access to download the container images and the Ollama model.
- Enough disk space and memory for the images, model, and knowledge database.
  Allow additional RAM for the operating system, Docker, the model's runtime
  and context, and concurrent requests; model file size alone is not the memory
  requirement. Model download and inference can take several minutes on CPU.

On the test VM with 1.9 GiB RAM and no swap, the 4.4 GB Mistral download
succeeded, but inference failed because Ollama could not allocate memory.
TinyLlama worked on that VM, but its answer quality was limited. Size the new
machine for the chosen model and expected workload, and verify with a real
query before relying on it.

Run the following commands from the repository root on the deployment host.
The host does not need a separate Python or Ollama installation.

## Configure and start the services

On the deployment host, create a root-level `.env` file:

```dotenv
API_BIND=127.0.0.1
API_PORT=8000
MODEL_NAME=mistral
MODEL_TIMEOUT=120
```

Keep the API bound to loopback for the remote-access setup below. For a smaller
test model, set `MODEL_NAME=tinyllama` instead. Compose reads `.env` from the
repository root; it does not read a file on the consuming machine. Shell
variables take precedence over `.env`.

```bash
mkdir -p data/knowledge
docker compose up --build -d
docker compose ps -a
```

Compose starts Ollama, downloads the configured model, and starts the
API after the model pull succeeds. The model and SQLite database are stored in
Docker named volumes, so they persist when containers are recreated.

Check the API and inspect logs:

```bash
curl --fail http://127.0.0.1:8000/health
docker compose logs --tail=100 ollama-model-init api
```

The health endpoint checks that the API process responds; it does not verify
model inference or retrieval. On the small test VM, TinyLlama completed a
query in about 80 seconds; Mistral could not load due to insufficient memory.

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

Send a question to the API **from the deployment host**:

```bash
curl --fail-with-body http://127.0.0.1:8000/api/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What do the documents say about this topic?"}'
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

## Access from one remote service

The API has no authentication. For a service on another machine over the
internet, an SSH tunnel provides encryption and authenticates a dedicated SSH
key without exposing port 8000 publicly. Keep `API_BIND=127.0.0.1` on the
deployment host, and restrict SSH access at the cloud/network firewall to the
service machine's public IP where possible. Do not open port 8000 to the
internet. Access on the loopback interface is still possible for other local
processes on either machine.

1. On the service machine, create a dedicated key and protect the private key:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/dash-ai-service -C dash-ai-service
   ```

   Use a secure secret-management mechanism appropriate for the service to
   provide the key and any passphrase. Do not copy the private key to the
   deployment host or commit it.

2. On the deployment host, create a dedicated SSH account if needed:

   ```bash
   sudo useradd -m -s /bin/sh dash-api
   sudo install -d -m 700 -o dash-api -g dash-api /home/dash-api/.ssh
   ```

   Add the **public** key from `~/.ssh/dash-ai-service.pub` on the service
   machine as one line in `/home/dash-api/.ssh/authorized_keys`, prefixed
   with the following options and a space:

   ```text
   restrict,port-forwarding,permitopen="127.0.0.1:8000",command="/bin/false" ssh-ed25519 PUBLIC_KEY_CONTENT dash-ai-service
   ```

   Replace the example key with the actual public key, then set its ownership
   and permissions:

   ```bash
   sudo chown dash-api:dash-api /home/dash-api/.ssh/authorized_keys
   sudo chmod 600 /home/dash-api/.ssh/authorized_keys
   ```

   Restrict the dedicated account in the SSH server configuration:

   ```text
   Match User dash-api
       AuthenticationMethods publickey
       PasswordAuthentication no
       KbdInteractiveAuthentication no
       AllowTcpForwarding local
       PermitOpen 127.0.0.1:8000
       PermitTTY no
       AllowAgentForwarding no
       X11Forwarding no
       ForceCommand /bin/false
   ```

   Apply this `Match` block using the host's SSH configuration conventions;
   validate with `sudo sshd -t` and reload the SSH service. Retain an existing
   administrative session while checking the new configuration to avoid
   locking yourself out. Ensure no other authorized keys or authentication
   methods for this account bypass these restrictions. The account can still
   forward to the API, but cannot open a shell or use remote forwarding.
   If `API_PORT` differs from 8000, use that host port in both `permitopen`
   and `PermitOpen`, and in the tunnel command below.

3. On the service machine, verify the host's SSH fingerprint through a trusted
   channel, then start the tunnel:

   ```bash
   ssh -N -o ExitOnForwardFailure=yes -o IdentitiesOnly=yes \
     -i ~/.ssh/dash-ai-service \
     -L 127.0.0.1:18000:127.0.0.1:8000 dash-api@DEPLOYMENT_HOST
   ```

   Leave it running while the service uses the API. Configure the service
   manager to restart the tunnel on disconnect for a longer-running test.
   Use a unique local port if `18000` is already taken.

4. On the service machine, check and query through the tunnel:

   ```bash
   curl --fail http://127.0.0.1:18000/health
   curl --fail-with-body http://127.0.0.1:18000/api/query \
     -H 'Content-Type: application/json' \
     -d '{"question":"What do the documents say about Dash AI?"}'
   ```

   Configure the consuming service's base URL as `http://127.0.0.1:18000`.
   If the service runs in a container, its loopback is separate from the host:
   arrange a private connection to the tunnel without exposing it publicly.
   Verify connectivity from the service's actual network namespace.

For deployments needing a conventional HTTPS URL instead, use a properly
configured TLS reverse proxy with service authentication and network
restrictions; the API itself does not provide either. Do not assume that CORS
restricts non-browser clients.

## Configuration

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

The API binds to `127.0.0.1` by default and currently allows all CORS origins.
Do not expose it directly to the internet. Docker-published ports can bypass
some host firewall rules, so verify effective restrictions rather than relying
on a host firewall alone.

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
is long enough. A healthy API and a successful model download do not prove
the model fits in memory: an Ollama `insufficient memory` error requires more
available memory or a smaller model. An HTTP 502 may indicate an inference
failure; check Ollama logs for the cause. The standard query endpoint has a
separate 300-second timeout, so increasing `MODEL_TIMEOUT` does not extend it.