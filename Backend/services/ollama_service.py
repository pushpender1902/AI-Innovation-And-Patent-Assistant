import os
import requests


def ollama_base():
    return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def ollama_embed_model():
    return os.getenv("OLLAMA_EMBED_MODEL", "bge-large")


def generate_chat(model, messages, temperature=0.3):
    response = requests.post(
        f"{ollama_base()}/api/chat",
        json={
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        },
        timeout=120,
    )

    response.raise_for_status()

    return response.json()["message"]["content"]


def create_embedding(text):
    response = requests.post(
        f"{ollama_base()}/api/embeddings",
        json={
            "model": ollama_embed_model(),
            "prompt": text[:2000],
        },
        timeout=60,
    )

    response.raise_for_status()

    return response.json()["embedding"]


def create_batch_embeddings(texts):
    response = requests.post(
        f"{ollama_base()}/api/embed",
        json={
            "model": ollama_embed_model(),
            "input": [t[:2000] for t in texts],
        },
        timeout=120,
    )

    response.raise_for_status()

    return response.json()["embeddings"]