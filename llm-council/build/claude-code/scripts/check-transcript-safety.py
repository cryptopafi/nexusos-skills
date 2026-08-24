#!/usr/bin/env python3
import re
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {Path(sys.argv[0]).name} /path/to/council-transcript.md", file=sys.stderr)
        return 2

    transcript = Path(sys.argv[1])
    if not transcript.is_file():
        print(f"transcript not found: {transcript}", file=sys.stderr)
        return 2

    text = transcript.read_text(encoding="utf-8", errors="replace")
    patterns = {
        "synthetic test secret": r"\bTEST_SECRET_[A-Z0-9_]{10,}\b",
        "secret assignment": r"(?i)\b(api[_-]?key|token|secret|password|oauth|bearer)\b\s*[:=]",
        "OpenAI/Anthropic-style token": r"\bsk-[A-Za-z0-9_-]{10,}",
        "GitHub token": r"\b(gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b",
        "GitLab token": r"\bglpat-[A-Za-z0-9_-]{20,}\b",
        "Slack token": r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b",
        "AWS access key": r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
        "Google OAuth token": r"\bya29\.[A-Za-z0-9_-]{20,}\b",
        "Telegram bot token": r"\b\d{6,12}:[A-Za-z0-9_-]{25,}\b",
        "Bearer token": r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}",
        "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
        "email address": r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        "credit card-like number": r"\b(?:\d[ -]*?){13,19}\b",
    }

    for label, pattern in patterns.items():
        if re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL):
            print(f"unsafe transcript: {label} found in {transcript}", file=sys.stderr)
            return 1

    print(f"PASS council transcript safety scan: {transcript}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
