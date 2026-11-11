"""Two process-isolated, deterministic agents with a verified MCP handoff."""

import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel, ConfigDict, Field


class Handoff(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str
    workspace: Literal["training"]
    resource: Literal["truck-1"]
    expires_at: float
    allocator_pid: int


class State(TypedDict, total=False):
    handoff: dict
    receipt: dict


class Receipt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    allowed: bool
    request_id: str
    reviewer_pid: int
    actual_dispatch: Literal[False] = False
    reason: str


def worker(role):
    server = MCPServer(f"logistics-{role}", version="1.0.0")
    if role == "allocator":
        @server.tool(structured_output=True)
        def allocate(request_id: str, workspace: Literal["training"]) -> Handoff:
            """Allocate one synthetic resource; no real dispatch."""
            return Handoff(request_id=request_id, workspace=workspace, resource="truck-1",
                           expires_at=time.time() + 30, allocator_pid=os.getpid())
    else:
        @server.tool(structured_output=True)
        def review(handoff: Handoff, expected_request_id: str, confirmed: bool) -> Receipt:
            """Check the handoff binding and explicit synthetic confirmation."""
            allowed = confirmed and handoff.request_id == expected_request_id and handoff.expires_at > time.time()
            return Receipt(
                allowed=allowed,
                request_id=expected_request_id,
                reviewer_pid=os.getpid(),
                reason="reviewed" if allowed else "confirmation, binding, or expiry failed",
            )
    return server


async def invoke(role, name, arguments):
    parameters = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).resolve()), "--worker", role])
    async with Client(parameters) as client:
        descriptors = (await client.list_tools()).tools
        if {item.name for item in descriptors} != {name}:
            raise ValueError("Worker capability boundary differs from the reviewed role.")
        result = await client.call_tool(name, arguments)
        if result.is_error or not isinstance(result.structured_content, dict):
            raise ValueError("Worker rejected the handoff.")
        return result.structured_content


async def coordinate(confirmed=True, mismatch=False, expired=False, deadline=30):
    request_id = uuid.uuid4().hex

    async def allocate(state):
        result = await invoke("allocator", "allocate", {"request_id": request_id, "workspace": "training"})
        handoff = Handoff.model_validate(result).model_dump()
        if expired:
            handoff["expires_at"] = time.time() - 1
        return {"handoff": handoff}

    async def review(state):
        receipt = await invoke("reviewer", "review", {"handoff": state["handoff"],
            "expected_request_id": "different-request" if mismatch else request_id, "confirmed": confirmed})
        return {"receipt": receipt}

    graph = StateGraph(State)
    graph.add_node("allocator", allocate)
    graph.add_node("reviewer", review)
    graph.add_edge(START, "allocator")
    graph.add_edge("allocator", "reviewer")
    graph.add_edge("reviewer", END)
    async with asyncio.timeout(deadline):
        return await graph.compile().ainvoke({})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", choices=["allocator", "reviewer"])
    parser.add_argument("--deny", action="store_true")
    args = parser.parse_args()
    if args.worker:
        worker(args.worker).run(transport="stdio")
    else:
        print(json.dumps(asyncio.run(coordinate(confirmed=not args.deny)), indent=2))