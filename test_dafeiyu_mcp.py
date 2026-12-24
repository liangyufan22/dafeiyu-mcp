import sys
import unittest
import dafeiyu_mcp as mod


class MCPTest(unittest.TestCase):
    def test_initialize_list_and_call(self):
        with mod.MCPClient(sys.executable, ["-u", "-c", mod.SERVER]) as c:
            tools = c.list_tools()
            self.assertEqual([t["name"] for t in tools], ["echo"])
            result = c.call_tool("echo", {"text": "hi"})
            self.assertIn("echo: hi", result["content"][0]["text"])

    def test_client_requires_start(self):
        with self.assertRaises(RuntimeError):
            mod.MCPClient("x").list_tools()


if __name__ == "__main__":
    unittest.main()
