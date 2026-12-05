# Git, GitHub and CodeRabbit Setup

## 0. Event-rule check

The PromptWars brief states “No pre-built projects.” Before using an existing repository as source code, ask the organisers whether a modified MIT-licensed open-source starter is allowed. Permission under a software licence and permission under event rules are separate questions.

## 1. Fork the chosen repository

Starting repository: https://github.com/MOHAMEDPARVEZMAHAROOF/scamlens

1. Open the repository on GitHub.
2. Select **Fork** and create a fork under your GitHub account, using a distinct project description/name such as PauseFirst.
3. Keep the original `LICENSE` file and upstream notices unchanged.
4. Clone your fork to your machine.

Example commands (replace the placeholder with your actual fork URL):

```bash
git clone https://github.com/<YOUR_GITHUB_USERNAME>/scamlens.git
cd scamlens
git remote add upstream https://github.com/MOHAMEDPARVEZMAHAROOF/scamlens.git
git remote -v
git status
```

If you already cloned the original repository directly, rename `origin` to `upstream` and add your fork as `origin` only after confirming the current remotes:

```bash
git remote -v
git remote rename origin upstream
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/scamlens.git
```

Do not run `git init` inside an existing clone. It already has Git history. Use `git init` only if you intentionally create a new repository without cloning.

## 2. Baseline commit and feature branch

After confirming the existing project runs and tests have a recorded baseline:

```bash
git checkout -b feat/pausefirst-intervention
git status
git add docs todo.md AGENTS.md .coderabbit.yaml .gitignore
git commit -m "docs: add PauseFirst product and engineering foundation"
git push -u origin feat/pausefirst-intervention
```

Adjust the `git add` paths to the files actually copied into the repository. Merge `.gitignore.additions` into the existing `.gitignore`, then stage the resulting `.gitignore` (do not commit the additions helper unless you intentionally want to keep it). Do not add `.env`, API keys, local databases or generated data.

Use focused commits, for example:

```bash
git add web scamlens tests
git commit -m "feat: add evidence-linked scam intervention flow"
```

Only stage the paths that are actually changed and reviewed.

## 3. Add CodeRabbit

1. Visit https://www.coderabbit.ai/.
2. Sign in using GitHub.
3. Select only the repository you want CodeRabbit to review and grant the requested permissions.
4. Copy `.coderabbit.yaml` from this pack to the repository root. If one already exists, merge its settings instead of overwriting it.
5. Open a pull request from your feature branch to your fork's default branch.
6. Review CodeRabbit's summary and comments. Treat it as a reviewer, not an authority: verify every finding, fix valid issues and run tests again.
7. For a small solo hackathon project, keep automatic reviews enabled but avoid enabling an automatic merge workflow.

CodeRabbit's documentation describes `.coderabbit.yaml` as a repository-level configuration file and supports path-specific review instructions. See:
- https://docs.coderabbit.ai/getting-started/configure-coderabbit/
- https://kb.coderabbit.ai/articles/1134523355-configure-path-instructions

## 4. Git ignore rules

Merge `.gitignore.additions` into the existing `.gitignore`. Never replace the repository's existing file blindly. Verify ignored files with:

```bash
git status --short
git check-ignore -v .env .venv data
```

If a sensitive file was already committed, adding it to `.gitignore` does not remove it from Git history. Rotate exposed credentials immediately and follow GitHub's secret-removal guidance.

## 5. Suggested pull-request checklist

- [ ] PR title describes one focused change.
- [ ] PR body links the matching todo item.
- [ ] User-visible behaviour and limitations are described.
- [ ] Tests and exact commands are recorded.
- [ ] No secret or personal data is included.
- [ ] Existing upstream licence and attribution are preserved.
- [ ] CodeRabbit comments have been reviewed, not blindly applied.
