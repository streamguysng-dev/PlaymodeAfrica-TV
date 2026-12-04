#!/bin/sh
# Push rendered videos to the throwaway 'social-media' branch (one commit, force-pushed, so no history piles up).
# usage: sh tools/viral/push_renders.sh file1.mp4 [file2.mp4 ...]   -> prints the commit SHA to use in raw URLs
set -e
REPO=$(git -C "$(dirname "$0")/../.." remote get-url origin)
D=$(mktemp -d); cd "$D"; git init -q; git checkout -q --orphan social-media
for f in "$@"; do cp "$f" .; done
printf 'Temporary social renders for the PlayMode viral engine. Replaced on every post; never merged.\n' > README.md
git add . && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Social renders (temporary)"
git remote add origin "$REPO"; git push -q -f origin social-media >/dev/null 2>&1
git rev-parse HEAD
