#!/usr/bin/env python3
"""docs_lint.py -- mechanical documentation contract checker.

Design goal: a daily documentation patrol must be *mechanical*. Rules that
require taste ("this paragraph is unclear") produce noise and get ignored;
rules that are checkable produce a diff a reviewer can accept or reject.

Three rule families, mapped to the reported symptoms:

  A. structure  -- 章节错乱: heading level jumps, duplicate headings, multiple
     H1 in a body file, broken TOC anchors, unbalanced code fences, relative
     links pointing at missing files, missing trailing newline.
  B. emoji      -- emoji 严重: emoji in headings (error), emoji density in body
     (warn). Pictographs and dingbats are counted separately -- a section
     marker is not the same offence as a decorative rocket per sentence.
  C. drift      -- 描述滞后: backticked CLI-looking tokens (--flag, path/to/x,
     snake_case names) that do not appear anywhere in the repo. This catches
     the "docs promise something that does not exist" bug class. Opt-in via
     --check-symbols because a fresh repo has not been indexed yet.

Exit codes: 0 = clean, 1 = at least one error, 2 = usage/IO failure.

Stdlib only, Python 3.7+ (organisation red line: keep 3.7 compatible).

Usage:
    python docs_lint.py <repo-or-file> [<more>...] [--json] [--check-symbols]
                        [--max-emoji-density 0.10] [--exclude-dir .git,node_modules]
"""

from __future__ import print_function

import argparse
import json
import os
import re
import sys

try:  # Windows consoles default to a legacy codepage and choke on emoji.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # pragma: no cover - Python <3.7 or non-reconfigurable stream
    pass

# --------------------------------------------------------------------------- #
# Emoji classification
# --------------------------------------------------------------------------- #

# True pictographs / emoji proper.
_PICTOGRAPH = (
    "\U0001f300-\U0001f5ff"
    "\U0001f600-\U0001f64f"
    "\U0001f680-\U0001f6ff"
    "\U0001f700-\U0001f77f"
    "\U0001f780-\U0001f7ff"
    "\U0001f800-\U0001f8ff"
    "\U0001f900-\U0001f9ff"
    "\U0001fa00-\U0001faff"
)
# Dingbats, arrows, misc symbols -- softer, often legitimate section markers.
_SYMBOL = "☀-➿⬀-⯿"

RE_EMOJI = re.compile("[" + _PICTOGRAPH + "]")
RE_SYMBOL = re.compile("[" + _SYMBOL + "]")
RE_KEYCAP = re.compile("[0-9#*]️")

# --------------------------------------------------------------------------- #
# Markdown parsing
# --------------------------------------------------------------------------- #

RE_ATX = re.compile(r"^(#{1,6})(\s+)(.*?)\s*$")
RE_FENCE = re.compile(r"^\s*(```|~~~)")
RE_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
RE_ANCHOR = re.compile(r"\[[^\]]*\]\(#([^)\s]+)\)")
RE_SETEXT = re.compile(r"^(=+|-+)\s*$")
RE_BACKTICK = re.compile(r"`([^`\n]+)`")

DEFAULT_EXCLUDE = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__",
    "target", "dist", "build", ".mypy_cache", ".pytest_cache", ".idea",
    ".vscode", "site-packages", ".tox", ".next", ".nuxt",
}

MD_SUFFIXES = (".md", ".markdown", ".mdx")


def _slug(text):
    """GitHub-flavoured heading slug, good enough for anchor matching."""
    s = text.strip().lower()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[^\w\-一-鿿 ]", "", s)
    s = s.replace(" ", "-")
    return s


def _iter_files(targets, exclude):
    for target in targets:
        if os.path.isfile(target):
            yield target
            continue
        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if d not in exclude]
            for name in sorted(files):
                if name.lower().endswith(MD_SUFFIXES):
                    yield os.path.join(root, name)


# --------------------------------------------------------------------------- #
# Rule family A -- structure
# --------------------------------------------------------------------------- #


def check_structure(rel, text):
    findings = []
    lines = text.split("\n")

    fences = 0
    in_fence = False
    headings = []  # (line_no, level, raw_text)
    h1_count = 0
    # Duplicate detection is scoped by ancestor path, not by whole file:
    # a changelog repeats "Added" under every release heading, and that is
    # correct. Only *siblings* colliding is an error.
    stack = []  # open ancestor headings as (level, slug)
    seen_keys = {}

    for i, line in enumerate(lines, start=1):
        stripped = line.rstrip()
        if RE_FENCE.match(line):
            in_fence = not in_fence
            fences += 1
            continue
        if in_fence:
            continue

        m = RE_ATX.match(stripped)
        if m:
            level = len(m.group(1))
            title = m.group(3)
            headings.append((i, level, title))
            if level == 1:
                h1_count += 1
            slug = _slug(title)

            while stack and stack[-1][0] >= level:
                stack.pop()
            key = (level, slug, tuple(s for _, s in stack))
            if key in seen_keys:
                findings.append({
                    "rule": "structure/duplicate-heading",
                    "severity": "warning",
                    "line": i,
                    "message": "duplicate sibling heading, first seen at line "
                               "%d: %r" % (seen_keys[key], title),
                })
            else:
                seen_keys[key] = i
            stack.append((level, slug))

            if headings and len(headings) >= 2:
                prev_level = headings[-2][1]
                if level > prev_level + 1:
                    findings.append({
                        "rule": "structure/heading-level-jump",
                        "severity": "error",
                        "line": i,
                        "message": "heading jumps from H%d (line %d) to H%d"
                                   % (prev_level, headings[-2][0], level),
                    })

    if in_fence:
        findings.append({
            "rule": "structure/unclosed-code-fence",
            "severity": "error",
            "line": len(lines),
            "message": "code fence opened but never closed",
        })

    if h1_count > 1:
        findings.append({
            "rule": "structure/multiple-h1",
            "severity": "warning",
            "line": headings[0][0] if headings else 1,
            "message": "%d level-1 headings in one document; a doc body should "
                       "start at H2 unless the H1 is the document title"
                       % h1_count,
        })

    # TOC anchors that match no heading. Re-walk with a local fence flag: the
    # loop above leaves `in_fence` True on an unclosed fence, and reusing it
    # here silently skips every anchor in that file.
    known = set(_slug(t) for _, _, t in headings)
    fence_open = False
    for i, line in enumerate(lines, start=1):
        if RE_FENCE.match(line):
            fence_open = not fence_open
            continue
        if fence_open:
            continue
        for anchor in RE_ANCHOR.findall(line):
            if known and anchor.lower() not in known:
                findings.append({
                    "rule": "structure/broken-toc-anchor",
                    "severity": "error",
                    "line": i,
                    "message": "table-of-contents anchor #%s matches no heading"
                               % anchor,
                })

    if text and not text.endswith("\n"):
        findings.append({
            "rule": "structure/missing-trailing-newline",
            "severity": "warning",
            "line": len(lines),
            "message": "file does not end with a newline",
        })
    if "\t" in text:
        findings.append({
            "rule": "structure/tab-indentation",
            "severity": "warning",
            "line": 1,
            "message": "tab characters in a Markdown source; prefer spaces",
        })

    return findings


RE_URI_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def check_links(rel, text, base_dir, findings_out):
    """Relative link / image targets that do not resolve on disk."""
    for i, line in enumerate(text.split("\n"), start=1):
        for target in RE_LINK.findall(line):
            if target.startswith(("http://", "https://", "mailto:", "#", "<")):
                continue
            # Any other explicit scheme (mention://, gh://, ...) is not a file
            # path and must not be resolved against the filesystem.
            if RE_URI_SCHEME.match(target):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            candidate = os.path.normpath(os.path.join(base_dir, target))
            if not os.path.exists(candidate):
                findings_out.append({
                    "rule": "drift/broken-relative-link",
                    "severity": "error",
                    "line": i,
                    "message": "link target does not exist: %s" % target,
                })


# --------------------------------------------------------------------------- #
# Rule family B -- emoji
# --------------------------------------------------------------------------- #

# A backticked span is code; emoji inside code samples are content, not style.
RE_CODE_SPAN = re.compile(r"`[^`\n]*`")


def _strip_code(line):
    return RE_CODE_SPAN.sub("", line)


def check_emoji(rel, text, max_density):
    findings = []
    body_lines = 0
    emoji_lines = 0
    pictographs = 0
    symbols = 0

    in_fence = False
    for i, line in enumerate(text.split("\n"), start=1):
        if RE_FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        is_heading = bool(RE_ATX.match(line.rstrip()))
        content = _strip_code(line)
        n_pic = len(RE_EMOJI.findall(content)) + len(RE_KEYCAP.findall(content))
        n_sym = len(RE_SYMBOL.findall(content))

        if n_pic or n_sym:
            pictographs += n_pic
            symbols += n_sym
            if is_heading and n_pic:
                findings.append({
                    "rule": "emoji/emoji-in-heading",
                    "severity": "error",
                    "line": i,
                    "message": "heading contains %d emoji; headings are the "
                               "navigation surface, keep them plain text"
                               % n_pic,
                })

        if content.strip():
            body_lines += 1
            if n_pic:
                emoji_lines += 1

    density = (float(emoji_lines) / body_lines) if body_lines else 0.0
    if body_lines >= 20 and density > max_density:
        findings.append({
            "rule": "emoji/emoji-density",
            "severity": "warning",
            "line": 1,
            "message": "emoji on %.1f%% of %d body lines (threshold %.1f%%); "
                       "%d pictographs, %d symbols"
                       % (density * 100, body_lines, max_density * 100,
                          pictographs, symbols),
        })
    return findings


# --------------------------------------------------------------------------- #
# Rule family C -- drift (opt-in)
# --------------------------------------------------------------------------- #

RE_CLI_FLAG = re.compile(r"^(--?[A-Za-z][\w-]{2,})$")
RE_CODE_PATH = re.compile(r"^([\w.\-]+(?:/[\w.\-]+)+)$")
RE_SNAKE_CALL = re.compile(r"^([a-z][a-z0-9_]{4,})(?:\(\))?$")

TEXT_EXTS = {
    ".py", ".rs", ".ts", ".js", ".tsx", ".jsx", ".toml", ".yaml", ".yml",
    ".json", ".sh", ".bash", ".c", ".cpp", ".h", ".hpp", ".go",
    ".java", ".cs", ".txt", ".cfg", ".ini",
}


def _build_corpus(root, exclude):
    """Concatenate the repo's *code and config* files for substring lookups.

    Markdown is deliberately excluded. If docs were part of the corpus, a
    document would validate its own claims -- which is precisely the failure
    mode this check exists to catch (a README advertising a tool count the
    code does not have). "Mentioned only in docs" is the signal, not noise.
    """
    chunks = []
    for base in root:
        if os.path.isfile(base):
            candidates = [base]
        else:
            candidates = []
            for dirpath, dirs, files in os.walk(base):
                dirs[:] = [d for d in dirs if d not in exclude]
                for name in files:
                    if os.path.splitext(name)[1].lower() in TEXT_EXTS:
                        candidates.append(os.path.join(dirpath, name))
        for path in candidates:
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    chunks.append(fh.read())
            except OSError:
                continue
    return "\n".join(chunks)


def check_symbols(rel, text, corpus):
    """Backticked CLI flags / paths / identifiers absent from the whole repo."""
    findings = []
    in_fence = False
    for i, line in enumerate(text.split("\n"), start=1):
        if RE_FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for token in RE_BACKTICK.findall(line):
            token = token.strip()
            if not token or " " in token:
                continue
            if not (RE_CLI_FLAG.match(token) or RE_CODE_PATH.match(token)
                    or RE_SNAKE_CALL.match(token)):
                continue
            needle = token.rstrip("()")
            if needle not in corpus:
                findings.append({
                    "rule": "drift/documented-symbol-missing",
                    "severity": "warning",
                    "line": i,
                    "message": "documented `%s` is not found anywhere in the "
                               "repository (stale doc or removed feature)"
                               % token,
                })
    return findings


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #


def lint_file(path, args, corpus):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        return [{"rule": "io/read-error", "severity": "error", "line": 0,
                 "message": str(exc)}]

    findings = check_structure(path, text)
    findings += check_emoji(path, text, args.max_emoji_density)
    check_links(path, text, os.path.dirname(path) or ".", findings)
    if args.check_symbols and corpus:
        findings += check_symbols(path, text, corpus)
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Mechanical documentation contract checker.")
    parser.add_argument("targets", nargs="+",
                        help="Markdown files or repository roots")
    parser.add_argument("--json", action="store_true",
                        help="emit JSON instead of a text report")
    parser.add_argument("--check-symbols", action="store_true",
                        help="also verify documented flags/paths/identifiers "
                             "exist somewhere in the repo (slower)")
    parser.add_argument("--max-emoji-density", type=float, default=0.10,
                        help="warn when emoji appear on more than this "
                             "fraction of body lines (default 0.10)")
    parser.add_argument("--exclude-dir", default=",".join(sorted(DEFAULT_EXCLUDE)),
                        help="comma-separated directory names to skip")
    parser.add_argument("--fail-on", choices=("error", "warning"),
                        default="error",
                        help="minimum severity that sets exit code 1")
    args = parser.parse_args(argv)

    exclude = set(d for d in args.exclude_dir.split(",") if d)
    targets = [t for t in args.targets if os.path.exists(t)]
    missing = [t for t in args.targets if not os.path.exists(t)]
    if not targets:
        sys.stderr.write("no existing targets: %s\n" % ", ".join(missing))
        return 2

    corpus = _build_corpus(targets, exclude) if args.check_symbols else ""

    report = {}
    for path in _iter_files(targets, exclude):
        findings = lint_file(path, args, corpus)
        if findings:
            report[path] = findings

    if args.json:
        payload = {
            "targets": targets,
            "missing_targets": missing,
            "files_with_findings": len(report),
            "findings": [
                dict(f, file=p) for p, fl in sorted(report.items())
                for f in sorted(fl, key=lambda x: (x["line"], x["rule"]))
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        total_e = total_w = 0
        for path in sorted(report):
            print("\n%s" % path)
            for f in sorted(report[path], key=lambda x: (x["line"], x["rule"])):
                sev = f["severity"]
                total_e += sev == "error"
                total_w += sev == "warning"
                print("  %-8s %-38s L%-5d %s"
                      % (sev.upper(), f["rule"], f["line"], f["message"]))
        print("\n%d file(s), %d error(s), %d warning(s)"
              % (len(report), total_e, total_w))
        for path in missing:
            print("skipped (not found): %s" % path)

    errors = sum(1 for fl in report.values() for f in fl
                 if f["severity"] == "error")
    warnings = sum(1 for fl in report.values() for f in fl
                   if f["severity"] == "warning")
    if errors:
        return 1
    if args.fail_on == "warning" and warnings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
