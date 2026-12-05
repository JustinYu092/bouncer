# Tasks for parallel agents

Each file here is a self-contained brief. Give one brief to one agent in its own
worktree; the "Files" line keeps them from touching the same code.

| Task | Files | Needs |
|---|---|---|
| [shadow-dom](shadow-dom.md) | `benchmarks/crawl.py` | Playwright + Chromium locally |
| [login-before-captcha](login-before-captcha.md) | `rules/generic/captcha*.yaml`, `rules/generic/login-form.yaml`, tests, corpus | nothing extra |
| [thin-pages](thin-pages.md) | new `benchmarks/thin_pages.py`, `docs/thin-pages.md` | `gh` signed in (reads a crawl run) |

## With Orca

Set the repository's **Setup Script** to `bash scripts/setup-worktree.sh`
(Windows: `powershell -File scripts/setup-worktree.ps1`). Then one worktree per task:

```bash
orca worktree create --name shadow-dom --agent claude --prompt "$(cat tasks/shadow-dom.md)"
orca worktree create --name login-before-captcha --agent claude --prompt "$(cat tasks/login-before-captcha.md)"
orca worktree create --name thin-pages --agent claude --prompt "$(cat tasks/thin-pages.md)"
```

Or click "New worktree" in Orca, pick the agent, and paste a brief as the first prompt.
Review each diff in Orca, then merge the branches you're happy with.
