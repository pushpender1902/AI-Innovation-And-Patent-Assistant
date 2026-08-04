import os
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================
# Shared HTTP Session
# ============================================================

_session = requests.Session()

retry = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[500, 502, 503, 504],
)

adapter = HTTPAdapter(max_retries=retry)

_session.mount("http://", adapter)
_session.mount("https://", adapter)

# ============================================================
# Configuration
# ============================================================

OLLAMA_BASE = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)

OLLAMA_CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL",
    "qwen2.5:3b",
)

OLLAMA_EMBED_MODEL = os.getenv(
    "OLLAMA_EMBED_MODEL",
    "bge-large",
)

# ============================================================
# Health Check
# ============================================================

def health():

    try:

        response = _session.get(
            f"{OLLAMA_BASE}/api/tags",
            timeout=5,
        )

        return response.status_code == 200

    except Exception:

        return False


# ============================================================
# Single Embedding
# ============================================================

def create_embedding(text):

    response = _session.post(
        f"{OLLAMA_BASE}/api/embeddings",
        json={
            "model": OLLAMA_EMBED_MODEL,
            "prompt": text[:2000],
        },
        timeout=60,
    )

    response.raise_for_status()

    return response.json()["embedding"]


# ============================================================
# Batch Embeddings
# ============================================================

def create_batch_embeddings(texts):

    if not texts:
        return []

    response = _session.post(
        f"{OLLAMA_BASE}/api/embed",
        json={
            "model": OLLAMA_EMBED_MODEL,
            "input": [t[:2000] for t in texts],
        },
        timeout=120,
    )

    response.raise_for_status()

    return response.json()["embeddings"]


# ============================================================
# Chat Completion
# ============================================================

def chat_completion(
    messages,
    temperature=0.3,
    max_tokens=512,
):

    payload = {
        "model": OLLAMA_CHAT_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    }

    try:

        response = _session.post(
            f"{OLLAMA_BASE}/api/chat",
            json=payload,
            timeout=180,
        )

        response.raise_for_status()

        data = response.json()

        return data["message"]["content"]

    except requests.exceptions.Timeout:

        logger.error("Ollama request timed out.")

        raise RuntimeError("Ollama timeout")

    except requests.exceptions.ConnectionError:

        logger.error("Cannot connect to Ollama.")

        raise RuntimeError("Ollama server unavailable")

    except Exception as e:

        logger.error(f"Ollama Error: {e}")

        raise