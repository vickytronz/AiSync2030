#!/usr/bin/env bash
# One-command publish: AiSync2030 -> github.com/vickytronz/AiSync2030
#
# Before running this, sign in once:   gh auth login
# Then:                                ./publish.sh
#
# Requires the GitHub CLI: https://cli.github.com
set -euo pipefail

REPO="vickytronz/AiSync2030"
DESCRIPTION="A self-updating daily AI & tech intelligence briefing. Collects hundreds of sources, merges duplicate coverage into storylines, and explains why each story matters. Zero dependencies, Python 3.9+."
TOPICS="ai news rss digest intelligence python dashboard automation"

# --- 1. Check the GitHub CLI is installed ----------------------------------
if ! command -v gh >/dev/null 2>&1; then
  echo "GitHub CLI (gh) is not installed. Get it from https://cli.github.com" >&2
  exit 1
fi

# --- 2. Check we are signed in ---------------------------------------------
if ! gh auth status >/dev/null 2>&1; then
  echo "You are not signed in to GitHub yet."
  echo
  echo "  1. Run:  gh auth login"
  echo "  2. Run:  ./publish.sh"
  echo
  exit 1
fi

# --- 3. Make sure we are on main -------------------------------------------
BRANCH="$(git branch --show-current)"
if [ "$BRANCH" != "main" ]; then
  echo "Expected branch 'main', found '$BRANCH'. Run: git checkout -b main" >&2
  exit 1
fi

# --- 4. Check the repo doesn't already exist -------------------------------
if gh repo view "$REPO" >/dev/null 2>&1; then
  echo "Repo $REPO already exists. Pushing to it instead of creating a new one."
  git remote remove origin 2>/dev/null || true
  git remote add origin "https://github.com/$REPO.git"
  git push -u origin main
else
  echo "Creating public repo $REPO ..."
  gh repo create "$REPO" \
    --public \
    --description "$DESCRIPTION" \
    --source=. \
    --remote=origin \
    --push
fi

# --- 5. Add topic tags (best-effort) ---------------------------------------
echo "Adding topic tags ..."
for t in $TOPICS; do
  gh repo edit "$REPO" --add-topic "$t" >/dev/null 2>&1 || true
done

# --- 6. Done ---------------------------------------------------------------
echo
echo "Published: https://github.com/$REPO"
echo
echo "Optional finishing touches:"
echo "  - Settings -> Pages -> Source: main / docs"
echo "      -> https://vickytronz.github.io/AiSync2030/"
echo "  - Actions tab -> enable the daily briefing workflow"
echo
