"""Smoke tests for path references in tracked docs and skills.

Catches dangling references like `docs/spec/req-2.md` or
`requirements-dev.txt` after a refactor moves or removes a file.
"""

import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent

DOCS_TO_SCAN = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "CLAUDE.md",
    *sorted((REPO_ROOT / ".claude" / "skills").glob("*/SKILL.md")),
]

# Tracked roots whose paths, when referenced, must exist in the repo.
TRACKED_PREFIXES = (
    ".claude/",
    "tests/",
    "scripts/",
    "docs/",
)

# Tracked single-file references (no slash, but real files at repo root).
TRACKED_FILES = {
    "CLAUDE.md",
    "README.md",
    "pyproject.toml",
    "requirements-dev.txt",
    ".gitignore",
}

# Skip anything containing these markers — placeholders, shell vars, runtime paths.
PLACEHOLDER_MARKERS = ("<", ">", "$", "*", "?", "{")


# Capture a backticked path. Stops at whitespace, backtick, closing brace, etc.
PATH_RE = re.compile(r"`([^`\s]+)`")


def _candidate_paths(text: str) -> set[str]:
    out: set[str] = set()
    for raw in PATH_RE.findall(text):
        token = raw.rstrip(".,;:)")
        if any(marker in token for marker in PLACEHOLDER_MARKERS):
            continue
        if token.startswith(".dev/"):
            continue  # runtime workspace, not committed
        if token in TRACKED_FILES:
            out.add(token)
            continue
        if not token.startswith(TRACKED_PREFIXES):
            continue
        # Require at least three path segments (.claude/hooks/foo.py) or a file
        # extension — single-segment refs like `scripts/` are generic prose.
        segments = [s for s in token.rstrip("/").split("/") if s]
        if len(segments) < 3 and "." not in segments[-1]:
            continue
        out.add(token)
    return out


def test_doc_path_references_resolve():
    missing: list[tuple[str, str]] = []
    for doc in DOCS_TO_SCAN:
        text = doc.read_text(encoding="utf-8")
        for path in _candidate_paths(text):
            target = REPO_ROOT / path
            if not target.exists():
                missing.append((str(doc.relative_to(REPO_ROOT)), path))
    assert not missing, (
        "Tracked docs reference paths that no longer exist:\n"
        + "\n".join(f"  {src} -> {p}" for src, p in missing)
    )


def test_install_command_in_readme_works():
    """README's `pip install ...` line must name a real package, not a missing file."""
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    if "pip install -r" in text:
        for match in re.finditer(r"pip install -r\s+(\S+)", text):
            requirements = REPO_ROOT / match.group(1)
            assert requirements.exists(), (
                f"README references requirements file that does not exist: {match.group(1)}"
            )
