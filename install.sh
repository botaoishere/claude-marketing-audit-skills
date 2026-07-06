#!/usr/bin/env bash
# Install the sidebyside + report skills into ~/.claude/skills/
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"

mkdir -p "$DEST"
for skill in sidebyside report; do
  echo "Installing $skill -> $DEST/$skill"
  rm -rf "${DEST:?}/$skill"
  cp -R "$SRC/$skill" "$DEST/$skill"
done

echo
echo "Done. Installed to $DEST"
echo "Next: pip install -r requirements.txt   (PyMuPDF, python-docx, Pillow)"
echo "Then restart Claude Code and run /sidebyside or /report."
