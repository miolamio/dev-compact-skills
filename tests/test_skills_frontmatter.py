from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".claude" / "skills"

DISABLED_INVOCATION = {"dev-init", "dev-checkpoint", "dev-clean"}


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---\n"):
        raise ValueError("missing frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("unterminated frontmatter")
    block = text[4:end]
    out: dict = {}
    for line in block.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


@pytest.mark.parametrize("skill_dir", sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()))
def test_skill_frontmatter(skill_dir: Path):
    skill_md = skill_dir / "SKILL.md"
    assert skill_md.exists(), f"missing SKILL.md in {skill_dir.name}"
    fm = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    assert fm.get("name") == skill_dir.name, f"name mismatch in {skill_dir.name}"
    assert fm.get("description"), f"missing description in {skill_dir.name}"
    if skill_dir.name in DISABLED_INVOCATION:
        assert fm.get("disable-model-invocation") == "true", \
            f"{skill_dir.name} must set disable-model-invocation: true"
    else:
        assert fm.get("disable-model-invocation") in (None, "false"), \
            f"ambient skill {skill_dir.name} must NOT set disable-model-invocation"
