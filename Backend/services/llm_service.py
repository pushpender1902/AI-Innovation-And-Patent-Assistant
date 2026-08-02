import os
import requests
from dotenv import load_dotenv

from services.pricing_service import (
    _usage,
    reset_usage,
    get_cost_summary,
)

from services.together_service import (
    chat_completion,
    create_embedding,
)

from services.ollama_service import (
    create_embedding as ollama_embedding,
    create_batch_embeddings,
)

load_dotenv(override=True)


# Read at call time so os.environ changes (from /ingest route) take effect immediately
def _embed_provider():   return os.getenv("EMBED_PROVIDER",    "together").lower()


CHAT_MODEL_FAST = os.getenv(
    "CHAT_MODEL_FAST",
    "Qwen/Qwen2.5-7B-Instruct-Turbo"
)

CHAT_MODEL_STRONG = os.getenv(
    "CHAT_MODEL_STRONG",
    "meta-llama/Llama-3.3-70B-Instruct-Turbo"
)

EMBED_MODEL = os.getenv(
    "EMBED_MODEL",
    "BAAI/bge-large-en-v1.5"
)


def chat(messages, temperature=0.3, max_tokens=1024, strong=False):
    model = CHAT_MODEL_STRONG if strong else CHAT_MODEL_FAST
    response = chat_completion(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    # Track usage
    if hasattr(response, "usage") and response.usage:
        pt = response.usage.prompt_tokens    or 0
        ct = response.usage.completion_tokens or 0
        if strong:
            _usage.strong_prompt_tokens     = getattr(_usage, "strong_prompt_tokens",     0) + pt
            _usage.strong_completion_tokens = getattr(_usage, "strong_completion_tokens", 0) + ct
            _usage.strong_calls             = getattr(_usage, "strong_calls",             0) + 1
        else:
            _usage.fast_prompt_tokens     = getattr(_usage, "fast_prompt_tokens",     0) + pt
            _usage.fast_completion_tokens = getattr(_usage, "fast_completion_tokens", 0) + ct
            _usage.fast_calls             = getattr(_usage, "fast_calls",             0) + 1

    return response.choices[0].message.content.strip()


def embed(text):
    """Embed a single text. Use embed_batch() when you have multiple texts."""
    if _embed_provider() == "ollama":
        return ollama_embedding(text)
    return _embed_together(text)


def embed_batch(texts):
    """
    Embed a list of texts in one API call.
    Ollama: uses /api/embed which accepts a list → single round-trip.
    Together.ai: no batch endpoint, falls back to sequential calls.
    """
    if not texts:
        return []
    if _embed_provider() == "ollama":
        return create_batch_embeddings(texts)
    return [_embed_together(t) for t in texts]


def _embed_together(text):
    response = create_embedding(
        model=EMBED_MODEL,
        text=text,
    )
    estimated = len(text.split())
    _usage.embed_tokens = getattr(_usage, "embed_tokens", 0) + estimated
    _usage.embed_calls  = getattr(_usage, "embed_calls",  0) + 1
    return response.data[0].embedding


def _embed_ollama(text):
    response = requests.post(
        f"{_ollama_base()}/api/embeddings",
        json={"model": _ollama_model(), "prompt": text[:2000]},
        timeout=60,
    )
    response.raise_for_status()
    _usage.embed_calls = getattr(_usage, "embed_calls", 0) + 1
    return response.json()["embedding"]


def _embed_batch_ollama(texts):
    """Single HTTP call to Ollama's /api/embed — returns all embeddings at once."""
    response = requests.post(
        f"{_ollama_base()}/api/embed",
        json={"model": _ollama_model(), "input": [t[:2000] for t in texts]},
        timeout=120,
    )
    response.raise_for_status()
    _usage.embed_calls = getattr(_usage, "embed_calls", 0) + 1
    return response.json()["embeddings"]
