"""
MCP Tool Server — NovaTech Order & Support Tools
--------------------------------------------------
A real MCP server (not a mocked function-call shim) exposing two tools
over the streamable-http transport. The agent-api service connects to
this as an MCP client — this is the actual protocol the TOC's Day 4
(MCP in Depth) covers, not a simulation of it.

Run standalone for a sanity check:
    python server.py
Then it listens on 0.0.0.0:8001/mcp
"""
from datetime import datetime, timedelta
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("novatech-tools", host="0.0.0.0", port=8001)

# ---- Tiny in-memory "backend systems" the tools operate against ----
_ORDERS = {
    "1001": {"status": "delivered", "days_since_order": 3, "item": "Wireless Mouse"},
    "1042": {"status": "in_transit", "days_since_order": 22, "item": "Mechanical Keyboard"},
    "1099": {"status": "delayed", "days_since_order": 31, "item": "USB-C Dock"},
}
_TICKETS: list[dict] = []


@mcp.tool()
def get_order_status(order_id: str) -> dict:
    """Look up the current shipping status of a customer's order by order ID."""
    order = _ORDERS.get(order_id)
    if not order:
        return {"found": False, "order_id": order_id}
    return {"found": True, "order_id": order_id, **order}


@mcp.tool()
def create_support_ticket(customer_name: str, issue_summary: str, priority: str = "normal") -> dict:
    """File a support ticket for a customer issue. Use when a policy or order lookup
    indicates the customer is entitled to a refund, replacement, or escalation."""
    ticket_id = f"TCK-{1000 + len(_TICKETS) + 1}"
    ticket = {
        "ticket_id": ticket_id,
        "customer_name": customer_name,
        "issue_summary": issue_summary,
        "priority": priority,
        "created_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
    }
    _TICKETS.append(ticket)
    return {"created": True, **ticket}


@mcp.tool()
def list_tickets() -> dict:
    """List all support tickets filed so far in this session (for demo/debrief purposes)."""
    return {"count": len(_TICKETS), "tickets": _TICKETS}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
