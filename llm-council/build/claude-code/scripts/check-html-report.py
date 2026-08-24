#!/usr/bin/env python3
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


BLOCKED_TAGS = {
    "script",
    "iframe",
    "object",
    "embed",
    "link",
    "base",
    "form",
    "img",
    "video",
    "audio",
    "source",
    "track",
    "picture",
}
URL_ATTRS = {
    "href",
    "action",
    "formaction",
    "poster",
    "data",
    "cite",
    "background",
    "xlink:href",
}
DANGEROUS_SCHEMES = ("http:", "https:", "//", "data:", "javascript:")
REQUIRED_META_FIELDS = {
    "context-used",
    "privacy-checklist",
    "skipped-steps",
    "quorum-status",
    "source-verification",
}


def unsafe_css(value: str) -> str | None:
    lowered = value.lower()
    if re.search(r"@import\b", lowered):
        return "css import"
    if re.search(r"url\s*\(\s*['\"]?\s*(https?:|//|data:|javascript:)", lowered):
        return "css remote URL"
    return None


def unsafe_url_attr(name: str, value: str) -> str | None:
    stripped = value.strip().lower()
    if name == "src":
        return "src attribute"
    if name == "srcset":
        candidates = [part.strip().split()[0] for part in stripped.split(",") if part.strip()]
        if any(candidate.startswith(DANGEROUS_SCHEMES) for candidate in candidates):
            return "dangerous srcset URL"
    if name in URL_ATTRS and stripped.startswith(DANGEROUS_SCHEMES):
        return f"dangerous {name} URL"
    return None


class ReportHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.in_style = False
        self.dynamic_stack: list[str] = []
        self.meta_fields_seen: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {name.lower(): (value or "") for name, value in attrs}
        if self.dynamic_stack:
            self.errors.append(f"raw HTML tag <{tag}> inside data-dynamic region")
        if tag in BLOCKED_TAGS:
            self.errors.append(f"active or embedding tag <{tag}>")
        if tag == "style":
            self.in_style = True
        if attr_map.get("data-council-meta") in REQUIRED_META_FIELDS:
            self.meta_fields_seen.add(attr_map["data-council-meta"])
        if "data-dynamic" in attr_map:
            self.dynamic_stack.append(tag)
        if tag == "meta" and attr_map.get("http-equiv", "").strip().lower() == "refresh":
            self.errors.append("meta refresh")
        for name, value in attr_map.items():
            stripped = value.strip().lower()
            if name.startswith("on"):
                self.errors.append(f"event handler attribute {name}")
            reason = unsafe_url_attr(name, value)
            if reason:
                self.errors.append(reason)
            if name == "style":
                reason = unsafe_css(value)
                if reason:
                    self.errors.append(reason)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "style":
            self.in_style = False
        if self.dynamic_stack and self.dynamic_stack[-1] == tag:
            self.dynamic_stack.pop()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.dynamic_stack:
            self.errors.append(f"raw HTML tag <{tag.lower()}> inside data-dynamic region")
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_data(self, data: str) -> None:
        if self.in_style:
            reason = unsafe_css(data)
            if reason:
                self.errors.append(reason)


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {Path(sys.argv[0]).name} /path/to/council-report.html", file=sys.stderr)
        return 2

    report = Path(sys.argv[1])
    if not report.is_file():
        print(f"report not found: {report}", file=sys.stderr)
        return 2

    parser = ReportHTMLParser()
    parser.feed(report.read_text(encoding="utf-8", errors="replace"))
    missing_meta = REQUIRED_META_FIELDS - parser.meta_fields_seen
    if missing_meta:
        print(
            f"unsafe HTML report: missing council metadata fields {sorted(missing_meta)} in {report}",
            file=sys.stderr,
        )
        return 1
    if parser.errors:
        print(f"unsafe HTML report: {parser.errors[0]} found in {report}", file=sys.stderr)
        return 1

    print(f"PASS council HTML report safety scan: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
