#!/usr/bin/env python3
"""Gemini vision helper for PLE: describe/analyse an image with a Gemini model.

Usage:
  python3 gemini-vision.py --image <path.png> --prompt "Describe this drawing in detail"
  python3 gemini-vision.py --image <path.png> --prompt-file <prompt.txt> [--model gemini-flash-latest]

Auth: same as the custom.gemini helper — API key from the registered
custom.gemini connection, sent as x-goog-api-key via the surrogate.
The key itself lives in the Secure Vault; this script only handles the surrogate.

Output: the model's text reply on stdout; usage on stderr.
Exit non-zero with the HTTP error body on failure.
"""
import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = "https://generativelanguage.googleapis.com"
HOST = "generativelanguage.googleapis.com"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call(method, path, body=None, timeout=600):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", UA)
    add_surrogate_to_request(req, "custom.gemini", allowed_hosts=[HOST])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as resp:
            return read_json_response(resp)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise SystemExit("HTTP %s on %s %s:\n%s" % (e.code, method, path, detail))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="path to PNG/JPG image")
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--prompt-file", default=None)
    ap.add_argument("--model", default="gemini-3-flash-preview")
    args = ap.parse_args()

    if args.prompt_file:
        prompt = open(args.prompt_file).read()
    elif args.prompt:
        prompt = args.prompt
    else:
        raise SystemExit("--prompt or --prompt-file is required")

    with open(args.image, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    mime, _ = mimetypes.guess_type(args.image)
    if mime not in ("image/png", "image/jpeg", "image/webp", "image/gif"):
        mime = "image/png"

    body = {"contents": [{"parts": [
        {"text": prompt},
        {"inline_data": {"mime_type": mime, "data": img_b64}},
    ]}]}
    out = call("POST", "/v1beta/models/%s:generateContent" % args.model, body)
    try:
        print(out["candidates"][0]["content"]["parts"][0]["text"])
    except (KeyError, IndexError, TypeError):
        print(json.dumps(out, indent=2))
    usage = out.get("usageMetadata") or {}
    if usage:
        print("usage: in=%s out=%s total=%s" % (
            usage.get("promptTokenCount"),
            usage.get("candidatesTokenCount"),
            usage.get("totalTokenCount")), file=sys.stderr)


if __name__ == "__main__":
    main()
