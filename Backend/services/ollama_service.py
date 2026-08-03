import os
import requests


def ollama_base():
    return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def ollama_embed_model():
    return os.getenv("OLLAMA_EMBED_MODEL", "bge-large")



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


def chat_completion(messages, temperature=0.3, max_tokens=512):
    response = requests.post(
        f"{ollama_base()}/api/chat",
        json={
            "model": os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:3b"),
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        },
        timeout=120,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Ollama Error ({response.status_code}): {response.text}"
        )

    data = response.json()

    return data["message"]["content"]