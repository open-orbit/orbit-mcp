"""Expose a pinned ORBIT snapshot as limited, structured MCP tools over stdio."""

import argparse
import asyncio
import json
from pathlib import Path

from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.types import CallToolResult, TextContent, Tool, ToolAnnotations
from orbit_planner import Agent


def create_server(agent):
    server = Server("orbit-mcp", version="0.2.0.dev1")

    @server.list_tools()
    async def tools():
        return [Tool(name=rule["name"], description=rule["description"], inputSchema=rule["inputSchema"],
                     outputSchema=rule["outputSchema"],
                     annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
                for rule in agent.discover()]

    @server.call_tool(validate_input=False)
    async def call(name, arguments):
        try:
            result = agent.dispatch(name, arguments)
        except (ValueError, PermissionError) as error:
            return CallToolResult(isError=True, content=[TextContent(type="text", text=str(error))])
        return CallToolResult(structuredContent=result, content=[TextContent(type="text", text=json.dumps(result))])

    return server


async def serve(server):
    async with stdio_server() as (incoming, outgoing):
        await server.run(incoming, outgoing, server.create_initialization_options())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="One local snapshot selected by the operator")
    parser.add_argument("--allow-proposals", action="store_true")
    args = parser.parse_args()
    permissions = {"read","propose"} if args.allow_proposals else {"read"}
    try:
        agent = Agent(args.snapshot.read_bytes(), permissions)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    asyncio.run(serve(create_server(agent)))


if __name__ == "__main__":
    main()
