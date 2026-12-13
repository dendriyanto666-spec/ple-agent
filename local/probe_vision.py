#!/usr/bin/env python3
"""Does model 1 accept image input? Bounded probe with one task PNG."""
import asyncio, base64, os, sys
import openai

BASE = "http://127.0.0.1:8766/v1"
MODEL = "deepseek-ai-deepseek-v4-1-flash-1017"
PNG = sys.argv[1]


async def main():
    b64 = base64.b64encode(open(PNG, "rb").read()).decode()
    c = openai.AsyncOpenAI(base_url=BASE, api_key="local", max_retries=0, timeout=180)
    try:
        r = await c.chat.completions.create(model=MODEL, messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": "This is an engineering drawing. In one sentence, what drawing is it and what are the two largest readable labels?"},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
            ],
        }])
        print("VISION OK:", repr(r.choices[0].message.content)[:600])
        print("usage:", r.usage)
    except Exception as e:
        print("VISION FAIL:", type(e).__name__, str(e)[:800])
    finally:
        await c.close()

asyncio.run(main())
