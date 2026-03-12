#!/bin/bash
# ============================================================
# NEXUS ClawHub Publisher
# Publishes all 31 NEXUS AI service skills to ClawHub
#
# Prerequisites:
#   1. npm install -g @openclaw/clawhub-cli
#   2. clawhub login  (authenticates via GitHub)
#
# Usage:
#   ./publish_to_clawhub.sh           # Publish all skills
#   ./publish_to_clawhub.sh llm-gateway  # Publish one skill
# ============================================================

set -euo pipefail

SKILLS_DIR="/app/clawhub-skills"
VERSION="1.0.0"

if [ ! -d "$SKILLS_DIR" ]; then
    echo "Error: Skills directory not found at $SKILLS_DIR"
    echo "Run: cd /app/backend && python3 generate_clawhub_skills.py"
    exit 1
fi

publish_skill() {
    local skill_dir="$1"
    local skill_name=$(basename "$skill_dir")
    
    echo "Publishing $skill_name..."
    clawhub publish "$skill_dir" \
        --slug "$skill_name" \
        --name "$skill_name" \
        --version "$VERSION" \
        --tags latest
    echo "  Published: $skill_name v$VERSION"
}

if [ $# -gt 0 ]; then
    # Publish specific skill
    TARGET="$SKILLS_DIR/nexus-$1"
    if [ ! -d "$TARGET" ]; then
        TARGET="$SKILLS_DIR/$1"
    fi
    if [ ! -d "$TARGET" ]; then
        echo "Error: Skill not found: $1"
        echo "Available skills:"
        ls "$SKILLS_DIR" | sed 's/^/  /'
        exit 1
    fi
    publish_skill "$TARGET"
else
    # Publish all skills
    COUNT=0
    for skill_dir in "$SKILLS_DIR"/nexus-*; do
        if [ -d "$skill_dir" ] && [ -f "$skill_dir/SKILL.md" ]; then
            publish_skill "$skill_dir"
            COUNT=$((COUNT + 1))
        fi
    done
    echo ""
    echo "Published $COUNT skills to ClawHub"
fi

echo ""
echo "Done! Verify at: https://clawhub.ai/search?q=nexus"
