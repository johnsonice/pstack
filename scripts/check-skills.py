#!/usr/bin/env python3
"""Lint pstack's skills for the three rules this fork needs outside Cursor.

1. A SKILL.md `name:` equals its folder name. The skills CLI and Codex look a
   skill up by that name.
2. A skill that another skill routes to has no `disable-model-invocation: true`.
   Claude Code refuses Skill-tool calls to a flagged skill and tells the model
   not to work around it, which would break poteto-mode's routing to why,
   unslop, the principles, and the rest. Entry-point skills nothing routes to
   keep the flag. poteto-mode's Principles section names each principle by
   its title, so a bold title counts as a route to that principle's skill.
3. A skill has `agents/openai.yaml` exactly when it has the flag. Codex ignores
   the flag and reads that file instead, so a routed skill that kept the file
   would stay hidden from Codex's model. The mirror's
   `mirror-assets/codex-policy.py` writes and removes the files. This lint runs
   it after rule 2, because the files follow the flags.

Usage: scripts/check-skills.py [--fix] [--graph]
  --fix    remove the flag from routed skills (rule 2), then bring the Codex
           files in step (rule 3); rule 1 is reported only
  --graph  print which skills each skill routes to
Exit 1 when a problem remains, else 0.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
CODEX_POLICY = ROOT / "mirror-assets" / "codex-policy.py"
FLAG = re.compile(r"^disable-model-invocation:[ \t]*true[ \t]*\n", re.M)
CANONICAL_FLAG = "disable-model-invocation: true"
BOLD = re.compile(r"\*\*([^*\n]+)\*\*")


def flag(text):
    """The flag's match inside the frontmatter, or None."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    return FLAG.search(text, 0, len(text) if end == -1 else end + 1)


def kebab(title):
    """poteto-mode names a principle by its title: kebab case, hyphens kept, other punctuation dropped."""
    return "-".join(re.sub(r"[^\w\s-]", "", title).lower().split())


def frontmatter(text):
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    fields = {}
    for line in text[4:end].splitlines():
        if line[:1].isspace() or ": " not in line:
            continue
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip().strip("\"'")
    return fields


def routes(skill, text, plain, principles):
    targets = set()
    for name in plain:
        if name == skill:
            continue
        n = re.escape(name)
        if re.search(rf"\*\*{n}\*\*|`/?{n}`|(?<![\w/-])/{n}\b|\b{n} skill", text):
            targets.add(name)
    bold = {kebab(title) for title in BOLD.findall(text)}
    for short, full in principles.items():
        if full == skill:
            continue
        if short in bold or re.search(rf"\b{re.escape(full)}\b", text):
            targets.add(full)
    return targets


def codex_policy(fix):
    """Rule 3. Return the problems left after running the mirror's script."""
    if not CODEX_POLICY.is_file():
        return [f"{CODEX_POLICY.relative_to(ROOT)}: missing, cannot check Codex's agents/openai.yaml files"]
    command = [sys.executable, str(CODEX_POLICY)] + ([] if fix else ["--check"])
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    lines = result.stdout.splitlines()
    for line in lines:
        if line.startswith("updated: "):
            print(f"fixed {line[len('updated: '):]}: brought in step with the flag")
    problems = [
        f"{line[len('stale: '):]}: out of step with disable-model-invocation, run with --fix"
        for line in lines
        if line.startswith("stale: ")
    ]
    problems += [
        f"{line.rsplit(': ', 1)[1]}: agents/openai.yaml not written by codex-policy.py, check it by hand"
        for line in lines
        if line.startswith("left alone")
    ]
    if result.returncode != 0 and not problems:
        problems.append(f"{CODEX_POLICY.relative_to(ROOT)} failed: {(result.stderr or result.stdout).strip()}")
    return problems


def codex_files(names, routed, problems):
    """Rule 3, checked directly. codex-policy.py leaves a file it did not write on a
    skill without the flag, and it reads the flag with a stricter match than FLAG."""
    found = []
    for skill in names:
        path = SKILLS / skill / "agents" / "openai.yaml"
        rel = str(path.relative_to(ROOT))
        flagged = bool(flag((SKILLS / skill / "SKILL.md").read_text()))
        if path.exists() == flagged or any(p.startswith(f"{rel}:") for p in problems):
            continue
        if flagged and skill in routed:
            continue
        if flagged:
            found.append(f"{rel}: missing, but SKILL.md has disable-model-invocation. Write the flag as '{CANONICAL_FLAG}'")
        else:
            found.append(f"{rel}: the skill has no disable-model-invocation, but this file is still here. --fix does not remove it, delete it by hand")
    return found


def main(argv):
    fix = "--fix" in argv
    graph = "--graph" in argv
    names = sorted(p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file())
    principles = {n[len("principle-"):]: n for n in names if n.startswith("principle-")}
    plain = [n for n in names if not n.startswith("principle-")]

    routed = set()
    for skill in names:
        text = "\n".join(p.read_text() for p in sorted((SKILLS / skill).rglob("*.md")))
        targets = routes(skill, text, plain, principles)
        routed |= targets
        if graph and targets:
            print(f"{skill}: {', '.join(sorted(targets))}")

    problems = []
    for skill in names:
        path = SKILLS / skill / "SKILL.md"
        text = path.read_text()
        name = frontmatter(text).get("name")
        if name != skill:
            problems.append(f"{path.relative_to(SKILLS.parent)}: name is {name!r}, expected {skill!r}")
        match = flag(text)
        if skill in routed and match:
            if fix:
                path.write_text(text[: match.start()] + text[match.end() :])
                print(f"fixed {skill}: removed disable-model-invocation")
            else:
                problems.append(
                    f"{path.relative_to(SKILLS.parent)}: disable-model-invocation: true, but another skill routes to it"
                )
        elif match and match.group(0).strip() != CANONICAL_FLAG:
            if fix:
                path.write_text(text[: match.start()] + CANONICAL_FLAG + "\n" + text[match.end() :])
                print(f"fixed {skill}: rewrote the flag as '{CANONICAL_FLAG}'")
            else:
                problems.append(
                    f"{path.relative_to(SKILLS.parent)}: write the flag as '{CANONICAL_FLAG}', codex-policy.py reads no other spelling, run with --fix"
                )

    problems += codex_policy(fix)
    problems += codex_files(names, routed, problems)

    for problem in problems:
        print(problem, file=sys.stderr)
    print(f"{len(names)} skills, {len(routed)} routed, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
