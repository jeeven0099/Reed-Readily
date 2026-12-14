# The Readily app as one container: FastAPI + the static page, local search, Reed through the API.
# Built and smoke-tested by CI (.github/workflows/ci.yml), then run as a Hugging Face Space.
#
# Secrets come from the environment (Space settings), never from the image:
#   ANTHROPIC_API_KEY   the API key for Reed's paid calls
#   APP_PASSCODE        unlocks paid and saving actions in the app
#   DATABASE_URL        the main Postgres database (Supabase: the Session pooler address, which keeps
#                       one connection per session, as the vector database worker's lock needs)
#   SEARCH_DATABASE_URL the vector database, if not in the same database as the main one
#   HF_TOKEN, READILY_SYNC_REPO   the private dataset that keeps uploaded PDFs across restarts
# Without the first two the app still opens read-only. Without DATABASE_URL it runs on the files.
#
# TZ is the zone the app shows and writes times in (the journal, answers, jobs, the spend record).
# Times in the database are stored with their zone, so changing it changes only how they are shown.
# A Space variable TZ overrides it (for example America/Los_Angeles).

FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    TZ=America/Chicago

# The zone database, so TZ takes effect; the build stops if it does not.
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/* \
 && python -c "import time; assert time.tzname == ('CST', 'CDT'), time.tzname"

# Hugging Face Spaces run the container as user 1000.
RUN useradd -m -u 1000 user && mkdir /app && chown user:user /app
WORKDIR /app

# CPU-only torch first (the default wheel pulls in GPU libraries the Space does not have),
# then the pinned rest.
COPY requirements.txt .
RUN pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install -r requirements.txt

USER user
ENV HOME=/home/user HF_HOME=/home/user/.cache/huggingface

# Bake in the search model (about 1.3 GB) so a cold start does not download it. The app loads
# it from this copy without network calls (build_index.load_model). The network stays on for
# saving Alex's work to a private dataset (readily/persist.py).
# Must be build_index.MODEL (tests/test_index_inputs.py checks this line).
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-large-en-v1.5', device='cpu')"

COPY --chown=user:user . .

EXPOSE 7860
# One worker: jobs and their progress live in this process's memory.
CMD ["python", "-m", "uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "7860"]
