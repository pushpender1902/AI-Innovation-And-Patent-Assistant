import os

from together import Together

_client = None


def get_client():
    global _client

    if _client is None:
        api_key = os.getenv("TOGETHER_API_KEY")

        if not api_key:
            raise ValueError("TOGETHER_API_KEY not set in .env")

        _client = Together(api_key=api_key)

    return _client


def chat_completion(model, messages, temperature=0.3, max_tokens=1024):
    client = get_client()

    return client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )


def create_embedding(model, text):
    client = get_client()

    return client.embeddings.create(
        model=model,
        input=text[:2000],
    )