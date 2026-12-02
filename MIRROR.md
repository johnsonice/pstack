# Syncing this fork

This repo is a fork of [`backnotprop/pstack`](https://github.com/backnotprop/pstack). That repo mirrors [`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack) and adds its own edits: the top of `README.md` and harness-neutral rewrites in some skills. This fork adds its own edits on top. `README.md` lists them under "What this mirror changes".

```text
cursor/plugins/pstack  ->  backnotprop/pstack  ->  johnsonice/pstack
```

Two branches keep those edits safe:

- `upstream` holds Cursor's files exactly, with no local edits.
- `main` is `upstream` plus the mirror's edits and this fork's edits.

Never copy Cursor's files onto `main` directly. That erases the edits.

## Option A: pull from backnotprop (usual)

backnotprop already syncs Cursor and rewrites new Cursor-only text, so merging their `main` is usually enough.

1. Add their repo as a remote, once. If you cloned with `gh repo clone`, it already exists as `upstream`. Rename it with `git remote rename upstream backnotprop` so it doesn't clash with the `upstream` branch.

   ```bash
   git remote add backnotprop https://github.com/backnotprop/pstack.git
   ```

2. Merge their `main`:

   ```bash
   git fetch backnotprop
   git switch main
   git merge backnotprop/main
   ```

   A conflict is usually in the top of `README.md`. Keep this fork's install command (`npx skills add johnsonice/pstack`) and its own sections, and take the rest of their change. Delete `SYNC-LOG.md` again when the merge brings it back. This fork doesn't keep one.

   This fork also edits five files under `skills/` and `agents/`. Keep these edits, and take their side for everything else in the file:

   - `skills/poteto-help/SKILL.md`: the repo name, the `install.sh` mention, the public-copy URL with the paragraph on `../../` links, the two statements on which skills load on their own, and "Custom Modes are a Cursor feature."
   - `skills/poteto-mode/SKILL.md`, Harness section: the Skills, Agent store, and Scripts entries, the `poteto-agent` entry from "Where it is registered" on, and the `/goal` fallback.
   - `skills/poteto-mode/playbooks/autopilot-full.md`: the installed-file path written with `<pstack skills dir>`.
   - `skills/make-bot-ui/SKILL.md`: the Cursor-only note at the top.
   - `agents/poteto-agent.md`: where it looks for `poteto-mode/SKILL.md` when its parent gave no path.

   Resolve a conflict hunk by hunk. `git checkout --theirs` on a whole file also drops this fork's edits that did not conflict. To list the files that carry this fork's edits, with their added and removed line counts, run:

   ```bash
   git diff backnotprop/main --numstat -- skills agents | grep -v agents/openai.yaml | awk '!($1==0 && $2==1)'
   ```

   Read one file's lines with `git diff backnotprop/main -- <file>`.

3. Run step 3 of Option B before you push. Their new and changed skills arrive with `disable-model-invocation: true` and an `agents/openai.yaml`, and the lint takes both off every skill another skill routes to. For the grep, read `git diff ORIG_HEAD HEAD -- skills` after you commit the merge.

4. Push `main`, then mirror their `upstream` branch so Option B still works later:

   ```bash
   git push origin main
   git push origin refs/remotes/backnotprop/upstream:refs/heads/upstream
   ```

   If the last push is rejected as non-fast-forward, the two `upstream` branches diverged because this fork once synced Cursor itself (Option B). Skip that push, and use Option B when you need Cursor's latest.

## Option B: sync straight from Cursor

Use this when backnotprop falls behind Cursor.

1. Copy Cursor's latest `pstack/` folder onto the `upstream` branch:

   ```bash
   git clone --depth 1 --filter=blob:none --sparse https://github.com/cursor/plugins.git /tmp/cursor-plugins
   git -C /tmp/cursor-plugins sparse-checkout set pstack
   git fetch origin
   git switch -C upstream origin/upstream
   rsync -a --delete --exclude .git --exclude MIRROR.md --exclude /STATUS.md --exclude node_modules /tmp/cursor-plugins/pstack/ ./
   git add -A
   git commit -m "upstream: cursor/plugins/pstack @ $(git -C /tmp/cursor-plugins rev-parse --short HEAD)"
   ```

2. Merge it into `main`. Git applies only what changed upstream and keeps the mirror's edits:

   ```bash
   git switch main
   git merge upstream
   ```

   A conflict means Cursor changed a line this mirror also changed. Keep Cursor's new meaning and reapply the harness-neutral wording.

   Also keep the community fixes listed under "What this mirror changes" in `README.md`, unless Cursor has shipped the same fix. Then take Cursor's version and drop the fix from that list.

3. Refresh the bundled Comment Sicko prompt, run this fork's lint with `--fix`, then check that no new Cursor-only instructions arrived:

   ```bash
   cp agents/comment-sicko.md skills/no-comments/references/comment-sicko.md
   python3 scripts/check-skills.py --fix
   git diff upstream@{1} upstream -- skills | grep -nE '\.cursor/|agent-transcripts|cursor-team-kit|create-skill|Task|AskQuestion|pstack/skills|git show origin/main'
   ```

   Rewrite any new hits the same way as the existing edits. The Harness section in `skills/poteto-mode/SKILL.md` lists the mappings. `pstack/skills` paths become `<pstack skills dir>`, which the Skills entry of that section explains.

   `check-skills.py` enforces the fork's three rules:

   - A `name:` equals its folder name. The lint only reports this one.
   - A skill another skill routes to has no `disable-model-invocation: true`. `--fix` removes the mark.
   - A skill has an `agents/openai.yaml` exactly when it has the mark. Codex ignores the mark and reads that file instead. `--fix` runs the mirror's `mirror-assets/codex-policy.py`, which writes and removes those files.

   Don't run `codex-policy.py` on its own before the lint. backnotprop marks nearly every skill, so the files it ships hide routed skills from Codex until the lint has taken the marks off.

   Commit what this step changed before you push. If the merge is still open, `git add -A` puts the lint's result into the merge commit:

   ```bash
   git add -A
   git commit
   ```

4. Push both branches:

   ```bash
   git push origin main upstream
   ```

## After either option

If you installed with `install.sh`, run `./install.sh` from this checkout again when the sync added a skill, then start a new session. Existing links pick up edits at once, but a new skill has no link until the script runs. A skill the sync removed leaves a dangling link in `~/.claude/skills/` and `~/.agents/skills/`. Delete that link by hand.

When `skills/setup-pstack/SKILL.md` changed, run `/setup-pstack` again. It rewrites your settings file for the new roles and keeps your choices.
