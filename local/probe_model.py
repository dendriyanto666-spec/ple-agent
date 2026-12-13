#!/usr/bin/env python3
"""Probe the local packet proxy the way serve.py calls it."""
import asyncio, json, os, sys
import openai

MODEL = os.environ.get("MODEL_NAME", "deepseek-ai-deepseek-v4-1-flash-1017")
BASE = os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8766/v1")


async def one(name, headers=None, **kw):
    c = openai.AsyncOpenAI(base_url=BASE, api_key="local", max_retries=0, timeout=120)
    try:
        r = await c.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": "Say PONG"}], **kw)
        print(name, "OK", repr(r.choices[0].message.content)[:120], "usage", r.usage)
    except Exception as e:
        print(name, "FAIL", type(e).__name__, str(e)[:500])
    finally:
        await c.close()


async def main():
    print("base", BASE, "model", MODEL)
    await one("plain")
    await one("maxcomp", max_completion_tokens=32000)
    await one("effort", reasoning_effort="max", max_completion_tokens=32000)
    tools = [{"type": "function", "function": {"name": "bash", "description": "run",
              "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}]
    await one("tools", tools=tools, tool_choice="auto", reasoning_effort="max", max_completion_tokens=32000)

asyncio.run(main())
