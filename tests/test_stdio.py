import json
import sys
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from orbit_planner import Agent


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SITE = FIXTURES / "planning-site.json"


def params(*options):
    return StdioServerParameters(command=sys.executable,args=["-m","orbit_mcp.server",str(SITE),*options])


class StdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_permissions_and_schema(self):
        async with stdio_client(params()) as (incoming, outgoing):
            async with ClientSession(incoming,outgoing) as client:
                initialized = await client.initialize()
                self.assertIsNotNone(initialized.capabilities.tools)
                available = await client.list_tools()
                by_name = {tool.name:tool for tool in available.tools}
                self.assertEqual(set(by_name), {"search_entities","inspect_entity","analyze_work_package"})
                self.assertTrue(by_name["inspect_entity"].annotations.readOnlyHint)
                self.assertIsNotNone(by_name["inspect_entity"].outputSchema)
                result = await client.call_tool("search_entities", {"query":"hoist"})
                self.assertFalse(result.isError)
                self.assertEqual(result.structuredContent["matches"][0]["kind"], "resource")
                self.assertTrue((await client.call_tool("apply_proposal",{})).isError)
                self.assertTrue((await client.call_tool("inspect_entity",{"path":"other.json"})).isError)

    async def test_agent_workflow_agrees_with_local_reference(self):
        candidates = json.loads((FIXTURES / "candidates.json").read_text())
        async with stdio_client(params("--allow-proposals")) as (incoming, outgoing):
            async with ClientSession(incoming,outgoing) as client:
                await client.initialize()
                names = {tool.name for tool in (await client.list_tools()).tools}
                self.assertIn("propose_work_window",names)
                results = await client.call_tool("analyze_work_package", {"package":candidates["package"]})
                self.assertEqual(results.structuredContent["status"], "blocked")
                proposal = await client.call_tool("propose_work_window",candidates)
                expected = Agent(SITE.read_bytes(), {"propose"}).dispatch("propose_work_window", candidates)
                self.assertEqual(proposal.structuredContent, expected)
                self.assertTrue(proposal.structuredContent["requiresHumanApproval"])
