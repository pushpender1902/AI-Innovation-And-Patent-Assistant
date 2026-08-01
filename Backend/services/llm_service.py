import os
import threading
import requests
from together import Together
from dotenv import load_dotenv

load_dotenv(override=True)

_client = None

# Read at call time so os.environ changes (from /ingest route) take effect immediately
def _embed_provider():   return os.getenv("EMBED_PROVIDER",    "together").lower()
def _ollama_base():      return os.getenv("OLLAMA_BASE_URL",   "http://localhost:11434")
def _ollama_model():     return os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

# Pricing per million tokens (Together.ai, June 2026)
_PRICING = {
    "fast_input":   0.30,  # $/M tokens  — Qwen2.5-7B-Instruct-Turbo
    "fast_output":  0.30,
    "strong_input":  0.88, # $/M tokens  — Llama-3.3-70B-Instruct-Turbo
    "strong_output": 0.88,
    "embed":        0.02,  # $/M tokens  — intfloat/multilingual-e5-large-instruct
}

# Per-request usage tracker (thread-local so concurrent requests don't mix)
_usage = threading.local()


def reset_usage():
    _usage.fast_prompt_tokens      = 0
    _usage.fast_completion_tokens  = 0
    _usage.strong_prompt_tokens    = 0
    _usage.strong_completion_tokens = 0
    _usage.embed_tokens            = 0
    _usage.fast_calls              = 0
    _usage.strong_calls            = 0
    _usage.embed_calls             = 0


def get_cost_summary():
    fpt = getattr(_usage, "fast_prompt_tokens",     0)
    fct = getattr(_usage, "fast_completion_tokens", 0)
    spt = getattr(_usage, "strong_prompt_tokens",   0)
    sct = getattr(_usage, "strong_completion_tokens", 0)
    et  = getattr(_usage, "embed_tokens",           0)
    fcc = getattr(_usage, "fast_calls",             0)
    scc = getattr(_usage, "strong_calls",           0)
    ec  = getattr(_usage, "embed_calls",            0)

    fast_cost   = (fpt + fct) / 1_000_000 * _PRICING["fast_input"]
    strong_cost = (spt + sct) / 1_000_000 * _PRICING["strong_input"]
    embed_cost  = et          / 1_000_000 * _PRICING["embed"]
    total       = fast_cost + strong_cost + embed_cost

    return {
        "fast_calls":           fcc,
        "strong_calls":         scc,
        "embed_calls":          ec,
        "fast_tokens":          fpt + fct,
        "strong_tokens":        spt + sct,
        "embed_tokens":         et,
        "total_tokens":         fpt + fct + spt + sct + et,
        "fast_cost_usd":        round(fast_cost,   6),
        "strong_cost_usd":      round(strong_cost, 6),
        "embed_cost_usd":       round(embed_cost,  6),
        "total_cost_usd":       round(total,          6),
        "total_cost_inr":       round(total * 83.5,   4),
        "total_cost_display":   f"${total:.4f}  (₹{total * 83.5:.2f})",
    }


def _get_client():
    global _client
    if _client is None:
        api_key = os.getenv("TOGETHER_API_KEY")
        if not api_key:
            raise ValueError("TOGETHER_API_KEY not set in .env")
        _client = Together(api_key=api_key)
    return _client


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
    client = _get_client()
    model = CHAT_MODEL_STRONG if strong else CHAT_MODEL_FAST
    response = client.chat.completions.create(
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
        return _embed_ollama(text)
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
        return _embed_batch_ollama(texts)
    return [_embed_together(t) for t in texts]


def _embed_together(text):
    client = _get_client()
    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=text[:2000],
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
