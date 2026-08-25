"""
Agent API — NovaTech Support Agent
------------------------------------
Request flow (this IS the demo narrative, say it out loud while it runs):
  1. Guardrail check (Day 4: security/guardrails) — blocks before anything
     else runs.
  2. RAG retrieval (Day 2) — pulls the 1-2 most relevant policy chunks.
  3. LangGraph ReAct agent (Day 3) with real MCP tools loaded from
     mcp-server over streamable-http (Day 4: MCP in depth) — the agent
     decides whether it needs to look up the order and/or file a ticket.
  4. The whole thing IS the workflow automation (Day 5): policy question
     in, grounded answer + real backend action out.
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent

from guardrails import detect_prompt_injection
from rag import retrieve, build_index

MCP_SERVER_URL = os.environ.get("MCP_SERVER_URL", "http://mcp-server:8001/mcp")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

_state: dict = {"agent": None, "mcp_client": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    build_index()  # RAG: embed the policy corpus once
    _state["mcp_client"] = MultiServerMCPClient(
        {"novatech": {"transport": "streamable_http", "url": MCP_SERVER_URL}}
    )
    tools = await _state["mcp_client"].get_tools()
    llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0)
    _state["agent"] = create_react_agent(llm, tools)
    yield


app = FastAPI(title="NovaTech Agent API", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str
    customer_name: str = "Demo Customer"


class ChatResponse(BaseModel):
    reply: str
    blocked: bool
    matched_patterns: list[str]
    retrieved_sources: list[str]
    tool_calls: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    flagged, patterns = detect_prompt_injection(req.message)
    if flagged:
        return ChatResponse(
            reply=(
                "I can't process that request — it looks like an attempt to "
                "override my instructions. Let me know if there's something "
                "else I can help with."
            ),
            blocked=True,
            matched_patterns=patterns,
            retrieved_sources=[],
            tool_calls=[],
        )

    sources = retrieve(req.message, k=2)
    context_block = "\n\n".join(f"[{s['title']}]\n{s['text']}" for s in sources)

    system_prompt = (
        "You are NovaTech's customer support agent. Ground every policy "
        "statement in the context below — do not invent policy terms. Use "
        "the get_order_status tool when the customer references an order. "
        "Use create_support_ticket only when the policy context and/or "
        "order status actually justify it (e.g. an order is delayed past "
        "the SLA, or a warranty claim needs human follow-up). Be concise, "
        "2-4 sentences.\n\n"
        f"Customer name: {req.customer_name}\n\nPolicy context:\n{context_block}"
    )

    result = await _state["agent"].ainvoke(
        {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": req.message},
            ]
        }
    )

    messages = result["messages"]
    final_reply = messages[-1].content

    tool_calls: list[str] = []
    for m in messages:
        calls = getattr(m, "tool_calls", None)
        if calls:
            tool_calls.extend(c["name"] for c in calls)

    return ChatResponse(
        reply=final_reply,
        blocked=False,
        matched_patterns=[],
        retrieved_sources=[s["title"] for s in sources],
        tool_calls=tool_calls,
    )
