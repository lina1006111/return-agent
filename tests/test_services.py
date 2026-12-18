import json
import sys
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from rag import search_policy

ROOT = Path(__file__).resolve().parents[1]


class ServicesTest(unittest.IsolatedAsyncioTestCase):
    def test_policy_search_cites_preorder_rule(self):
        result = search_policy("預購商品可以直接適用7天退貨規則嗎？")
        self.assertIn("[來源：return_policy.md #P03]", result)
        self.assertIn("預購商品須查詢專屬退貨條款", result)

    async def test_mcp_lists_tools_and_finds_order(self):
        orders = json.loads((ROOT / "data/orders.json").read_text(encoding="utf-8"))
        order_id = orders[0]["order_id"]
        params = StdioServerParameters(
            command=sys.executable, args=[str(ROOT / "mcp_server.py")]
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                self.assertTrue(
                    {"get_order", "calculate_return_days", "create_return_request"}
                    <= {tool.name for tool in tools.tools}
                )
                result = await session.call_tool("get_order", {"order_id": order_id})
                self.assertFalse(result.isError)
                payload = result.structuredContent or json.loads(result.content[0].text)
                self.assertEqual(payload["order_id"], order_id)
