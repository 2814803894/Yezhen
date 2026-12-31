import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from webapp.knowledge import entries


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_messages_request_uses_bearer_auth_and_grounded_text(self):
        from webapp.gateway import generate_answer

        async def gateway(request):
            self.assertEqual(str(request.url), "https://example.invalid/v1/messages")
            self.assertEqual(request.headers["authorization"], "Bearer test-token")
            self.assertEqual(request.headers["anthropic-version"], "2023-06-01")
            body = json.loads(request.content)
            self.assertEqual(body["model"], "deepseek-chat")
            context = json.loads(body["messages"][0]["content"])
            self.assertEqual(context["question"], "为什么会出现这种斑？")
            self.assertEqual(context["knowledge"]["label"], "Apple___Apple_scab")
            self.assertNotIn("test-token", request.content.decode())
            return httpx.Response(200, json={"content": [{"type": "text", "text": "这可能是苹果黑星病。"}]})

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ai.local.json"
            path.write_text(json.dumps({"env": {"ANTHROPIC_BASE_URL":"https://example.invalid","ANTHROPIC_AUTH_TOKEN": "test-token"}}), encoding="utf-8")
            with patch("webapp.gateway.CONFIG_PATH", path):
                async with httpx.AsyncClient(transport=httpx.MockTransport(gateway)) as client:
                    answer, status = await generate_answer(client, "为什么会出现这种斑？", entries[0], "candidate")
        self.assertEqual(status, "ready")
        self.assertEqual(answer["answer"], "这可能是苹果黑星病。")
        self.assertEqual(answer["sources"], entries[0]["sources"])

    async def test_missing_key_and_uncertain_results_stay_local(self):
        from webapp.gateway import generate_answer

        def no_request(_):
            self.fail("No request should be sent.")

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ai.local.json"
            with patch("webapp.gateway.CONFIG_PATH", path):
                async with httpx.AsyncClient(transport=httpx.MockTransport(no_request)) as client:
                    self.assertEqual(await generate_answer(client, "是什么病？", entries[0], "candidate"), (None, "disabled"))
                    path.write_text('{"env":{"ANTHROPIC_BASE_URL":"https://example.invalid","ANTHROPIC_AUTH_TOKEN":"test-token"}}', encoding="utf-8")
                    self.assertEqual(await generate_answer(client, "是什么病？", entries[0], "uncertain"), (None, "uncertain"))

    async def test_auth_error_and_malformed_reply_allow_local_fallback(self):
        from webapp.gateway import generate_answer

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ai.local.json"
            path.write_text('{"env":{"ANTHROPIC_BASE_URL":"https://example.invalid","ANTHROPIC_AUTH_TOKEN":"test-token"}}', encoding="utf-8")
            with patch("webapp.gateway.CONFIG_PATH", path):
                for reply, expected in [
                    (httpx.Response(401, text="private upstream detail"), "auth_failed"),
                    (httpx.Response(503, text="private upstream detail"), "gateway_unavailable"),
                    (httpx.Response(200, json={"content": []}), "unavailable"),
                ]:
                    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: reply)) as client:
                        self.assertEqual(await generate_answer(client, "病因是什么？", entries[0], "candidate"), (None, expected))
