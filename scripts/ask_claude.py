#!/usr/bin/env python3
"""Call Claude through the user-configured Infini Messages API (stdlib only)."""
import argparse
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://cloud.infini-ai.com/maas/v1/messages"
KEY_FILE = ROOT / ".secrets" / "infini_api_key"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # Never forward credentials to a redirect destination.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--prompt", help="Question to send")
    source.add_argument("--file", type=Path, help="UTF-8 prompt file; otherwise read stdin")
    parser.add_argument("--model", default="claude-sonnet-4-6")
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--json", action="store_true", help="Return full API response")
    args = parser.parse_args()
    if args.max_tokens < 1 or args.timeout <= 0:
        parser.error("max-tokens and timeout must be positive")
    key = os.environ.get("INFINI_API_KEY", "").strip()
    try:
        if not key and KEY_FILE.exists():
            key = KEY_FILE.read_text().strip()
        if not key:
            parser.error("Set INFINI_API_KEY or configure the local .secrets/infini_api_key file")
        if args.file:
            prompt = args.file.read_text(encoding="utf-8")
        elif args.prompt is not None:
            prompt = args.prompt
        elif not sys.stdin.isatty():
            prompt = sys.stdin.read()
        else:
            parser.error("Provide --prompt, --file, or stdin")
        if not prompt.strip():
            parser.error("Prompt cannot be empty")
        body = {
            "model": args.model,
            "max_tokens": args.max_tokens,
            "stream": False,
            "messages": [{"role": "user", "content": prompt}],
        }
        request = urllib.request.Request(
            ENDPOINT,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01",
            },
        )
        with urllib.request.build_opener(NoRedirect).open(request, timeout=args.timeout) as response:
            data = json.load(response)
        if not isinstance(data, dict) or data.get("type") != "message":
            raise ValueError("API did not return a Messages response")
        answer = "\n".join(
            item.get("text", "") for item in data.get("content", [])
            if item.get("type") == "text"
        )
        if not answer.strip():
            raise ValueError("API returned no text answer")
        output = json.dumps(data, ensure_ascii=False, indent=2) if args.json else answer
        print(output.replace(key, "[REDACTED]"))
        if data.get("stop_reason") == "max_tokens":
            print("Response truncated: increase --max-tokens if needed.", file=sys.stderr)
            return 2
        return 0
    except urllib.error.HTTPError as exc:
        detail = exc.read(2000).decode("utf-8", errors="replace")
        print(f"HTTP {exc.code}: {detail}".replace(key, "[REDACTED]"), file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        message = str(exc)
        print(message.replace(key, "[REDACTED]") if key else message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
