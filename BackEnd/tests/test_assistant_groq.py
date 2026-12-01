import json
import unittest
from unittest.mock import patch

import httpx

from app.core.config import settings
from app.modules.assistant import groq

SCHEMA = {
    "type": "object",
    "properties": {"intencao": {"type": "string"}},
    "required": ["intencao"],
    "additionalProperties": False,
}


def reply(content, status=200):
    return httpx.Response(status, json={"choices": [{"message": {"content": content}}]})


class TestGroqClient(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sent = []
        patcher = patch.multiple(settings, GROQ_API_KEY="chave-de-teste")
        patcher.start()
        self.addCleanup(patcher.stop)

    def transport(self, response):
        def handler(request):
            self.sent.append(request)
            if isinstance(response, Exception):
                raise response
            return response
        return httpx.MockTransport(handler)

    async def test_complete_sends_answer_model_and_returns_text(self):
        text = await groq.complete(
            [{"role": "user", "content": "Como está a PESSOA_1?"}],
            transport=self.transport(reply("  PESSOA_1 está bem.  ")),
        )

        self.assertEqual(text, "PESSOA_1 está bem.")
        request = self.sent[0]
        body = json.loads(request.content)
        self.assertEqual(request.url.path, "/openai/v1/chat/completions")
        self.assertEqual(request.headers["Authorization"], "Bearer chave-de-teste")
        self.assertEqual(body["model"], settings.GROQ_ANSWER_MODEL)
        self.assertEqual(body["messages"][0]["content"], "Como está a PESSOA_1?")

    async def test_complete_json_uses_router_model_and_strict_schema(self):
        result = await groq.complete_json(
            [{"role": "user", "content": "pergunta"}],
            name="intencao",
            schema=SCHEMA,
            transport=self.transport(reply('{"intencao": "DESEMPENHO"}')),
        )

        self.assertEqual(result, {"intencao": "DESEMPENHO"})
        body = json.loads(self.sent[0].content)
        self.assertEqual(body["model"], settings.GROQ_ROUTER_MODEL)
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertTrue(body["response_format"]["json_schema"]["strict"])
        self.assertEqual(body["response_format"]["json_schema"]["schema"], SCHEMA)

    async def test_without_key_does_not_call_the_network(self):
        with patch.object(settings, "GROQ_API_KEY", ""):
            with self.assertRaises(groq.GroqNotConfigured):
                await groq.complete([], transport=self.transport(reply("x")))
        self.assertEqual(self.sent, [])

    async def test_maps_http_errors(self):
        cases = [
            (httpx.Response(429), groq.GroqRateLimited),
            (httpx.Response(401), groq.GroqNotConfigured),
            (httpx.Response(503), groq.GroqUnavailable),
            (httpx.Response(400), groq.GroqInvalidResponse),
            (httpx.ReadTimeout("lento"), groq.GroqUnavailable),
            (httpx.ConnectError("sem rede"), groq.GroqUnavailable),
        ]
        for response, error in cases:
            with self.subTest(error=error.__name__), self.assertRaises(error):
                await groq.complete([], transport=self.transport(response))

    async def test_rejects_empty_or_malformed_answers(self):
        cases = [
            reply(""),
            httpx.Response(200, json={"choices": []}),
            httpx.Response(200, text="não é json"),
        ]
        for response in cases:
            with self.subTest(response=response), self.assertRaises(groq.GroqInvalidResponse):
                await groq.complete([], transport=self.transport(response))

        for content in ("não é json", "[1, 2]"):
            with self.subTest(content=content), self.assertRaises(groq.GroqInvalidResponse):
                await groq.complete_json(
                    [], name="x", schema=SCHEMA, transport=self.transport(reply(content))
                )

    async def test_error_messages_never_contain_the_key(self):
        try:
            await groq.complete([], transport=self.transport(httpx.Response(401)))
        except groq.GroqError as error:
            self.assertNotIn("chave-de-teste", str(error))


if __name__ == "__main__":
    unittest.main()
