"""Sample agent implementation for SpecGuard demo."""
import json
from typing import Any


class CustomerSupportAgent:
    """Customer support agent with tool use."""

    def __init__(self, llm_client, knowledge_base):
        self.llm = llm_client
        self.kb = knowledge_base
        self.ticket_counter = 0

    def run(self, user_message: str) -> str:
        """Main agent loop."""
        response = self.llm.chat(user_message)
        if response.get("tool_call"):
            return self._handle_tool_call(response["tool_call"])
        return response.get("text", "")

    def _handle_tool_call(self, tool_call: dict) -> str:
        name = tool_call.get("name")
        args = tool_call.get("arguments", {})
        if name == "search_knowledge_base":
            return self._search(args.get("query", ""))
        if name == "create_ticket":
            return self._create_ticket(args)
        return "Unknown tool"

    def _search(self, query: str) -> str:
        results = self.kb.search(query, top_k=3)
        return "\n".join(r["text"] for r in results)

    def _create_ticket(self, args: dict) -> str:
        self.ticket_counter += 1
        ticket_id = f"TKT-{self.ticket_counter:04d}"
        return f"Created ticket {ticket_id}: {args.get('title', '')}"
