# Hermes Review Bot

Quick, accurate AI code review for GitHub pull requests — a tiny composite GitHub Action powered by OpenCode Go (default model `deepseek-v4.1-flash`).

On every non-draft PR open, push, reopen, or ready-for-review it:

1. Pulls the PR metadata, changed files, and annotated diffs through the GitHub API (no checkout, no code execution from the PR).
2. Adds full-file context for changed files (or relevant slices for very large files) so findings are verified against the real code, not just the diff.
3. Sends the review material to the model with a low-false-positive reviewer prompt and strict JSON output schema.
4. Validates every inline finding against lines that actually exist in the diff, dedupes, caps the count, and posts one `COMMENT` review with inline comments plus a summary.
5. Replaces its previous review on subsequent pushes (deletes its old bot review first), so the PR stays clean.

## Install in a repo

1. Add the repo secret **`OPENCODE_GO_API_KEY`** (Settings → Secrets and variables → Actions → New repository secret), or with the CLI:

   ```bash
   gh secret set OPENCODE_GO_API_KEY -R OWNER/REPO
   ```

2. Add `.github/workflows/hermes-review.yml`:

   ```yaml
   name: Hermes Review Bot
   on:
     pull_request_target:
       types: [opened, synchronize, reopened, ready_for_review]

   permissions:
     contents: read
     pull-requests: write

   concurrency:
     group: hermes-review-${{ github.event.pull_request.number }}
     cancel-in-progress: true

   jobs:
     review:
       runs-on: ubuntu-24.04
       timeout-minutes: 6
       steps:
         - uses: DehydratedFlask/hermes-review-bot@main
           with:
             api-key: ${{ secrets.OPENCODE_GO_API_KEY }}
   ```

The workflow must be on the default branch to run for `pull_request_target`. No checkout step is needed; the action talks to the GitHub REST API directly.

## Options

Pass these under `with:`:

| Input | Default | Notes |
| --- | --- | --- |
| `api-key` | — | Required. OpenCode Go key; use a repo secret. |
| `model` | `deepseek-v4.1-flash` | Also available on the same endpoint: `glm-5.3`, `glm-5.3-flash`. |
| `api-base` | `https://opencode.ai/inference/go/openai/v1` | OpenAI-compatible chat completions base URL. |
| `max-comments` | `10` | Cap on inline comments per review. |
| `extra-instructions` | empty | Appended to the project guidance. |
| `review-forks` | `false` | Fork PRs are skipped by default (protects credits and avoids untrusted triggers). |

## Project-specific review guidance

Add `.github/review-bot.md` to the repo (read from the PR head). The bot includes it as owner guidance — use it for architecture notes, required checks, or things to ignore.

## Skips

The bot skips drafts, PRs labelled `skip-review`, titles containing `[skip review]`, bot authors, fork PRs (unless enabled), lockfiles, generated/vendor directories, binaries, and diffs without patch data. If a PR has no reviewable code changes it exits quietly.

## Safety

- The workflow uses `pull_request_target` only to get a write token; the script never checks out or runs PR code. It only reads diffs/files through the GitHub API.
- PR title/body/diff/file contents are passed as untrusted data with instructions to ignore prompt-injection attempts.
- The API key is sent only to the configured model endpoint as a bearer token; it never enters the prompt or the posted review.

## Run locally

```bash
GITHUB_TOKEN=$(gh auth token) REPO=OWNER/REPO PR_NUMBER=12 \
REVIEW_API_KEY=... python3 review_bot.py --dry-run
```

`--dry-run` prints the review body and inline findings without posting. Omit it to post the review (as the token's identity).
