import threading

# Pricing per million tokens (Together.ai, June 2026)
_PRICING = {
    "fast_input": 0.30,
    "fast_output": 0.30,
    "strong_input": 0.88,
    "strong_output": 0.88,
    "embed": 0.02,
}

_usage = threading.local()


def reset_usage():
    _usage.fast_prompt_tokens = 0
    _usage.fast_completion_tokens = 0
    _usage.strong_prompt_tokens = 0
    _usage.strong_completion_tokens = 0
    _usage.embed_tokens = 0
    _usage.fast_calls = 0
    _usage.strong_calls = 0
    _usage.embed_calls = 0


def get_cost_summary():
    fpt = getattr(_usage, "fast_prompt_tokens", 0)
    fct = getattr(_usage, "fast_completion_tokens", 0)
    spt = getattr(_usage, "strong_prompt_tokens", 0)
    sct = getattr(_usage, "strong_completion_tokens", 0)
    et = getattr(_usage, "embed_tokens", 0)

    fcc = getattr(_usage, "fast_calls", 0)
    scc = getattr(_usage, "strong_calls", 0)
    ec = getattr(_usage, "embed_calls", 0)

    fast_cost = (fpt + fct) / 1_000_000 * _PRICING["fast_input"]
    strong_cost = (spt + sct) / 1_000_000 * _PRICING["strong_input"]
    embed_cost = et / 1_000_000 * _PRICING["embed"]

    total = fast_cost + strong_cost + embed_cost

    return {
        "fast_calls": fcc,
        "strong_calls": scc,
        "embed_calls": ec,
        "fast_tokens": fpt + fct,
        "strong_tokens": spt + sct,
        "embed_tokens": et,
        "total_tokens": fpt + fct + spt + sct + et,
        "fast_cost_usd": round(fast_cost, 6),
        "strong_cost_usd": round(strong_cost, 6),
        "embed_cost_usd": round(embed_cost, 6),
        "total_cost_usd": round(total, 6),
        "total_cost_inr": round(total * 83.5, 4),
        "total_cost_display": f"${total:.4f} (₹{total*83.5:.2f})",
    }