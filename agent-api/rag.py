"""
Minimal RAG layer — small policy corpus, real OpenAI embeddings, in-memory
cosine similarity. No vector DB container: at this scale (5 short docs) an
in-process numpy array is the honest, fast choice and keeps the stack to
3 containers. Swap in Qdrant/pgvector/Chroma if the corpus grows — the
retrieve() interface stays the same either way, which is worth saying
out loud in the demo if asked "does this scale?".
"""
import os
import numpy as np
from openai import OpenAI

EMBED_MODEL = os.environ.get("EMBED_MODEL", "text-embedding-3-small")

_client = OpenAI()

DOCS = [
    {
        "id": "shipping-sla",
        "title": "Shipping SLA Policy",
        "text": (
            "NovaTech ships all orders within 2 business days. Standard delivery "
            "SLA is 7-10 business days domestically. An order is considered "
            "DELAYED if it has not arrived within 21 days of the order date. "
            "Delayed orders are automatically eligible for either a refund or a "
            "priority reship, customer's choice."
        ),
    },
    {
        "id": "refund-policy",
        "title": "Refund & Return Policy",
        "text": (
            "Customers may request a full refund within 30 days of delivery for "
            "any unopened item, and within 14 days for opened items showing a "
            "manufacturing defect. Refunds for delayed orders (see Shipping SLA "
            "Policy) do not require the item to be returned first."
        ),
    },
    {
        "id": "warranty-policy",
        "title": "Warranty Policy",
        "text": (
            "All NovaTech hardware carries a 12-month limited warranty covering "
            "manufacturing defects. Warranty claims require a support ticket "
            "with a description of the issue; approved claims receive a free "
            "replacement unit, not a refund."
        ),
    },
    {
        "id": "escalation-policy",
        "title": "Escalation & Priority Support Policy",
        "text": (
            "Any customer issue involving an order delayed more than 30 days, "
            "a repeated warranty failure, or an explicit request to speak to a "
            "manager must be filed as a HIGH priority support ticket for "
            "same-day human follow-up."
        ),
    },
]

_doc_embeddings: np.ndarray | None = None


def _embed(texts: list[str]) -> np.ndarray:
    resp = _client.embeddings.create(model=EMBED_MODEL, input=texts)
    return np.array([d.embedding for d in resp.data])


def build_index() -> None:
    """Call once at startup. Cheap: 4 short docs, one API call."""
    global _doc_embeddings
    _doc_embeddings = _embed([d["text"] for d in DOCS])


def retrieve(query: str, k: int = 2) -> list[dict]:
    if _doc_embeddings is None:
        build_index()
    q_emb = _embed([query])[0]
    sims = _doc_embeddings @ q_emb / (
        np.linalg.norm(_doc_embeddings, axis=1) * np.linalg.norm(q_emb) + 1e-8
    )
    top_idx = np.argsort(-sims)[:k]
    return [DOCS[i] for i in top_idx]
