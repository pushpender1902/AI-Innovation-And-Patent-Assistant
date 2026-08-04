import os
import logging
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
    chat_completion as ollama_chat_completion,
    create_embedding as ollama_embedding,
    create_batch_embeddings,
)

load_dotenv(override=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================
# Models
# ============================================================

CHAT_MODEL_FAST = os.getenv(
    "CHAT_MODEL_FAST",
    "Qwen/Qwen2.5-7B-Instruct-Turbo",
)

CHAT_MODEL_STRONG = os.getenv(
    "CHAT_MODEL_STRONG",
    "meta-llama/Llama-3.3-70B-Instruct-Turbo",
)

EMBED_MODEL = os.getenv(
    "EMBED_MODEL",
    "BAAI/bge-large-en-v1.5",
)


def _embed_provider():
    return os.getenv("EMBED_PROVIDER", "together").lower()


# ============================================================
# Chat
# ============================================================

def chat(messages, temperature=0.3, max_tokens=1024, strong=False):

    model = CHAT_MODEL_STRONG if strong else CHAT_MODEL_FAST

    provider = os.getenv("PRIMARY_PROVIDER", "together").lower()
    fallback = os.getenv("FALLBACK_PROVIDER", "ollama").lower()

    # ========================================================
    # PRIMARY = OLLAMA
    # ========================================================

    if provider == "ollama":

        logger.info("Using Ollama as primary provider")

        _usage.fast_calls = getattr(
            _usage,
            "fast_calls",
            0,
        ) + 1

        return ollama_chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    # ========================================================
    # PRIMARY = TOGETHER
    # ========================================================

    try:

        response = chat_completion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if hasattr(response, "usage") and response.usage:

            pt = response.usage.prompt_tokens or 0
            ct = response.usage.completion_tokens or 0

            if strong:

                _usage.strong_prompt_tokens = getattr(
                    _usage,
                    "strong_prompt_tokens",
                    0,
                ) + pt

                _usage.strong_completion_tokens = getattr(
                    _usage,
                    "strong_completion_tokens",
                    0,
                ) + ct

                _usage.strong_calls = getattr(
                    _usage,
                    "strong_calls",
                    0,
                ) + 1

            else:

                _usage.fast_prompt_tokens = getattr(
                    _usage,
                    "fast_prompt_tokens",
                    0,
                ) + pt

                _usage.fast_completion_tokens = getattr(
                    _usage,
                    "fast_completion_tokens",
                    0,
                ) + ct

                _usage.fast_calls = getattr(
                    _usage,
                    "fast_calls",
                    0,
                ) + 1

        return response.choices[0].message.content.strip()

    except Exception as e:

        logger.warning(f"Together AI failed: {e}")

        if fallback == "ollama":

            logger.info("Falling back to Ollama")

            _usage.fast_calls = getattr(
                _usage,
                "fast_calls",
                0,
            ) + 1

            return ollama_chat_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        raise RuntimeError("No AI provider available.")


# ============================================================
# Embeddings
# ============================================================

def embed(text):

    if _embed_provider() == "ollama":

        _usage.embed_calls = getattr(
            _usage,
            "embed_calls",
            0,
        ) + 1

        return ollama_embedding(text)

    response = create_embedding(
        model=EMBED_MODEL,
        text=text,
    )

    estimated = len(text.split())

    _usage.embed_tokens = getattr(
        _usage,
        "embed_tokens",
        0,
    ) + estimated

    _usage.embed_calls = getattr(
        _usage,
        "embed_calls",
        0,
    ) + 1

    return response.data[0].embedding


def embed_batch(texts):

    if not texts:
        return []

    if _embed_provider() == "ollama":

        _usage.embed_calls = getattr(
            _usage,
            "embed_calls",
            0,
        ) + 1

        return create_batch_embeddings(texts)

    embeddings = []

    for text in texts:
        embeddings.append(embed(text))

    return embeddings