---
name: safe-feature-workflow
description: Enforces a safe Git workflow before, during, and after feature development. Use before starting any feature, bug fix, refactor, test task, or other code change in this repository.
---

# Safe Feature Workflow

## Purpose

Protect existing developer work and ensure every feature is developed on an isolated branch, validated, pushed, reviewed, and merged into `staging` before the next feature begins.

This skill is mandatory whenever work involves changing repository files.

## Non-negotiable safety rules

1. Inspect the repository before changing files or switching branches.
2. Never discard, overwrite, hide, or silently reassign existing changes.
3. Never commit changes unless their ownership and purpose are clear.
4. Never stage everything automatically. Stage only reviewed, intended paths.
5. Never develop directly on `staging`, `main`, or another protected branch.
6. Never assume the default integration branch is `staging`; verify it.
7. Never claim that a push, PR, check, or merge succeeded without verifying the result.
8. Stop and ask the developer when repository state is ambiguous or an action could affect existing work.
9. Do not run destructive Git commands or bypass hooks and repository protections.
10. Do not begin the next feature until the previous feature's merge into `staging` is verified and local `staging` is synchronized and clean.

## Phase 1 — Inspect repository state

Before implementation, run these read-only commands from the repository root:

```bash
git rev-parse --show-toplevel
git status --short --branch
git branch --show-current
git branch -vv
git remote -v
git diff
git diff --cached
git ls-files --others --exclude-standard
```

Review:
- Current branch and upstream.
- Staged changes.
- Unstaged tracked-file changes.
- Untracked files.
- Any divergence from the upstream branch.
- Whether the expected remote and integration branch exist.

Do not infer that a repository is clean from the current branch name alone.

### If the working tree is not clean

Inspect the actual contents of every changed or untracked file before deciding what to do.

**Changes clearly belonging to the completed task**
- Confirm with the developer before committing unless the developer has already explicitly authorized the agent to commit this task.
- Run relevant checks.
- Stage only the intended paths.
- Review the staged diff.
- Commit with a meaningful message.
- Push only the current task branch, never a protected branch.

**Changes belonging to another task, or with unclear ownership**
- Do not stage, commit, stash, reset, clean, restore, or switch branches.
- Explain which files are changed and whether they are staged, unstaged, or untracked.
- Ask the developer how to proceed.

**Sensitive or local files**
- Never stage or commit credentials, access tokens, private keys, `.env` files, local databases, or other secrets.
- Check ignore rules where appropriate.
- If a secret appears to have been committed already, stop and alert the developer; do not attempt history rewriting.

Do not create a new feature branch until the working tree is clean and all existing work has been accounted for.

## Phase 2 — Verify the integration branch

The expected integration branch is `staging`, unless repository documentation or the developer explicitly specifies another branch.

Inspect local and remote branches:

```bash
git branch --list
git branch --remotes
git remote show origin
```

If `origin` or `origin/staging` is missing, stop and ask the developer. Do not create a replacement branch or guess the repository's branch policy.

Before switching to `staging`, verify that the working tree is clean:

```bash
git status --short
```

Then synchronize:

```bash
git fetch origin
git switch staging
git pull --ff-only origin staging
```

If the local `staging` branch does not exist but `origin/staging` does, create a tracking branch:

```bash
git switch --track origin/staging
```

If switching or fast-forwarding is refused, stop and inspect the reason. Do not force the operation or attempt an automatic reset.

Verify:

```bash
git status --short --branch
git branch --show-current
git rev-parse HEAD
git rev-parse origin/staging
```

Proceed only when:
- The current branch is `staging`.
- Local `staging` matches `origin/staging`.
- The working tree is clean.

## Phase 3 — Create the feature branch

Create each feature from the freshly synchronized `staging` branch.

Naming convention:

```text
feat/<short-kebab-case-feature-name>
```

Examples:

```text
feat/user-authentication
feat/staff-management
feat/dashboard-analytics
feat/appointment-booking
feat/expense-management
```

Create and verify the branch:

```bash
git switch staging
git switch -c feat/<feature-name>
git status --short --branch
git branch --show-current
```

Replace `<feature-name>` with a concise, descriptive name. Do not type the angle brackets literally.

Rules:
- One feature or cohesive task per feature branch.
- Do not reuse an unrelated branch.
- Do not create a branch if a branch with that name already exists; inspect it and ask the developer how to proceed.
- Do not start work on `staging` or `main`.

## Phase 4 — Test branch convention

Ordinary unit and component tests belong with the feature they test. Do not create a separate branch just because test files are being added.

Only when the developer requests an independently developed or reviewed test-only branch, use:

```text
feat/<feature-name>-test
```

Example:

```text
feat/user-authentication-test
```

Create it from the corresponding feature branch:

```bash
git switch feat/<feature-name>
git status --short
git switch -c feat/<feature-name>-test
```

The test branch must ultimately be integrated into its corresponding feature branch before that feature is submitted for final merge into `staging`. Do not merge a test-only branch directly into `staging` unless the developer explicitly requests it.

Use the project's existing test-file conventions. For React projects, common names include:

```text
Component.test.jsx
Component.test.tsx
feature.spec.jsx
feature.spec.tsx
```

## Phase 5 — Understand and implement the feature

Before editing:
1. Inspect the project structure and relevant files.
2. Read the existing architecture, conventions, and documentation.
3. Inspect related components, services, APIs, types, and tests.
4. Identify dependencies and integration points.
5. Present a concise implementation plan when the task is substantial.
6. Keep changes limited to the requested feature.

During implementation:
- Reuse established project patterns.
- Prefer small, cohesive, maintainable changes.
- Avoid unrelated refactors and dependency changes.
- Handle loading, empty, success, and error states where applicable.
- Validate user input and handle failures.
- Add or update appropriate tests.
- Update documentation when behavior or setup changes.

Do not overwrite user-authored work or unrelated changes.

## Phase 6 — Validate the feature

Inspect `package.json`, project documentation, and CI configuration to determine the commands actually supported by the project. Do not assume every script exists.

Run applicable checks, for example:

```bash
npm run lint
npm run test
npm run build
```

Run additional checks only if configured:

```bash
npm run typecheck
npm run test:e2e
```

For other package managers, use the repository's established package manager and lockfile.

Then inspect the final changes:

```bash
git status --short
git diff --check
git diff
```

Review all changed and untracked files. Check for:
- Unrelated edits.
- Debug statements or temporary files.
- Secrets or local configuration.
- Generated files that should not be committed.
- Missing tests or documentation.
- Accidental dependency or lockfile changes.

If a check fails, investigate and fix the issue when it is within the task scope. Report failures honestly; do not claim validation passed when it did not.

## Phase 7 — Stage and commit safely

Stage only the exact files or directories that belong to this feature:

```bash
git add path/to/first-file path/to/second-file
```

Do not use `git add .` or `git add -A` by default.

Review the staged content before committing:

```bash
git status --short
git diff --cached
git diff --cached --check
```

If anything unexpected is staged, stop and ask the developer. Do not automatically unstage or discard it.

Use a clear Conventional Commit-style message:

```bash
git commit -m "feat(auth): add user authentication"
```

Common types:
- `feat`: new functionality
- `fix`: bug fix
- `test`: tests only
- `refactor`: code restructuring without behavior change
- `docs`: documentation
- `chore`: maintenance or tooling
- `style`: formatting-only changes

After committing, verify:

```bash
git status --short --branch
git log -1 --oneline
```

If Git hooks fail, investigate and fix the underlying issue. Never bypass hooks with `--no-verify`.

## Phase 8 — Push and open a Pull Request

Confirm the current branch is the intended feature branch:

```bash
git branch --show-current
git status --short --branch
```

Push the current feature branch:

```bash
git push --set-upstream origin HEAD
```

Do not push feature work to `staging` or `main`.

Open a Pull Request using the repository's approved GitHub workflow:
- Base: `staging`
- Compare: `feat/<feature-name>`
- Include a clear summary.
- Include relevant tests and validation results.
- Link related issues when applicable.

Wait for required CI checks and reviews. Address feedback with additional commits. Do not bypass branch protection, required reviews, or failing required checks.

A successful push does not mean the PR is merged. Verify the PR's actual state in GitHub or through an available, authorized GitHub integration. If no verification method is available, ask the developer to confirm the merge.

Do not merge the PR yourself unless the developer has explicitly authorized the agent to do so and the repository policy permits it.

## Phase 9 — Verify merge and synchronize staging

Only after the PR is confirmed as merged into `staging`:

```bash
git fetch origin
git status --short
git switch staging
git pull --ff-only origin staging
```

If the working tree is not clean, stop. Do not switch branches with changes present.

Verify:

```bash
git status --short --branch
git branch --show-current
git rev-parse HEAD
git rev-parse origin/staging
git log -5 --oneline
```

Proceed to the next feature only when:
- The previous PR is confirmed merged into `staging`.
- The current branch is `staging`.
- Local `staging` matches `origin/staging`.
- The working tree is clean.

Keep feature branches unless the developer or repository policy explicitly authorizes deletion. Never automatically delete local or remote branches.

## Safe command policy

### Generally safe inspection commands

```bash
git status
git diff
git diff --cached
git branch -vv
git branch --list
git branch --remotes
git log
git show
git remote -v
git fetch origin
git ls-remote --heads origin
```

`git fetch` updates remote-tracking references; it does not merge changes into the working branch.

### Commands requiring explicit developer authorization

Do not run these automatically:

```bash
git reset
git clean
git restore
git stash
git revert
git cherry-pick
git rebase
git merge
git branch -d
git branch -D
git push --force
git push --force-with-lease
```

Some of these commands can be safe in specific circumstances, but they can also alter, hide, remove, or rewrite work. Explain the exact operation and its impact and obtain approval first.

### Never use to bypass safeguards

```bash
git reset --hard
git clean -fd
git clean -fdx
git push --force
git push -f
git commit --no-verify
git push --no-verify
```

Never rewrite shared branch history or bypass Git hooks and repository protections.

## Required behavior when blocked

Stop and ask the developer if:
- Existing changes are present and their ownership is unclear.
- The working tree cannot be made clean without altering existing work.
- The expected remote or `staging` branch is missing.
- A branch switch, fetch, or fast-forward operation fails unexpectedly.
- The feature branch name already exists and its purpose is unclear.
- Required tests or builds cannot be run.
- GitHub merge status cannot be verified.
- Any proposed operation could discard work or rewrite shared history.

When asking, report:
1. Current branch.
2. Working-tree status.
3. Files involved.
4. The exact blocker.
5. The safest next action.

## Completion checklist

### Before starting a feature
- [ ] Repository root and current branch verified.
- [ ] Staged changes inspected.
- [ ] Unstaged changes inspected.
- [ ] Untracked files inspected.
- [ ] Existing work preserved and accounted for.
- [ ] Working tree clean.
- [ ] Previous PR merge verified, if applicable.
- [ ] Local `staging` synchronized with `origin/staging`.
- [ ] Feature branch created from `staging`.

### Before submitting a feature
- [ ] Scope and implementation reviewed.
- [ ] Relevant tests added or updated.
- [ ] Lint, tests, and build run where available.
- [ ] Full diff reviewed.
- [ ] Only intended files staged.
- [ ] Staged diff reviewed.
- [ ] Meaningful commit created.
- [ ] Feature branch pushed.
- [ ] PR opened against `staging`.
- [ ] Required CI and reviews passed.
- [ ] Merge into `staging` verified.

### Before the next feature
- [ ] Returned to `staging`.
- [ ] Pulled latest `origin/staging` with fast-forward only.
- [ ] Local and remote staging match.
- [ ] Working tree clean.

## Workflow summary

**Inspect → Protect existing work → Synchronize staging → Create feature branch → Implement → Test → Review diff → Commit → Push → PR review → Verify merge → Synchronize staging → Start next feature**
