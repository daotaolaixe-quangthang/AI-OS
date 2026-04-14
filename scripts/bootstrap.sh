#!/bin/sh
# bootstrap.sh -- AI-OS Universal Quick Installer
#
# One-liner install:
#   curl -fsSL https://raw.githubusercontent.com/YOUR_ORG/AI-OS/main/scripts/bootstrap.sh | sh
#
# Or clone yourself and run:
#   sh scripts/bootstrap.sh
#   sh scripts/bootstrap.sh --skill mitmproxy-traffic-capture
#   sh scripts/bootstrap.sh --list
#   sh scripts/bootstrap.sh --dry-run
#   sh scripts/bootstrap.sh --all
#
# What it does:
#   1. Clone AI-OS repo into ~/.agents/skills/ai-os  (or use existing clone)
#   2. Detect all AI tools present on this system (14 platforms)
#   3. Symlink each skill into detected tool's config directory
#   4. Print activation instructions
#
# POSIX-compatible: works with bash, dash, zsh, ash (no bash-isms)

set -e

# ---------------------------------------------------------------------------
# Config -- update REPO_URL to your actual repo
# ---------------------------------------------------------------------------

REPO_URL="https://github.com/YOUR_ORG/AI-OS.git"
INSTALL_BASE="${HOME:-$USERPROFILE}/.agents/skills/ai-os"
SKILLS_SUBDIR="skills"

# ---------------------------------------------------------------------------
# Flags
# ---------------------------------------------------------------------------

DRY_RUN=0
LIST_ONLY=0
INSTALL_ALL_PLATFORMS=0
SPECIFIC_SKILL=""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

log()  { printf '[INFO]  %s\n' "$*"; }
ok()   { printf '[OK]    %s\n' "$*"; }
warn() { printf '[WARN]  %s\n' "$*"; }
err()  { printf '[ERROR] %s\n' "$*" >&2; exit 1; }
dry()  { printf '[DRY]   %s\n' "$*"; }
skip() { printf '[SKIP]  %s\n' "$*"; }

H="${HOME:-$USERPROFILE}"

# 14 platform detection: name|check_path|target_base|description
PLATFORMS="
claude|${H}/.claude|${H}/.claude/skills|Claude Code (Anthropic)
cursor_project|.cursor|.cursor/rules/skills|Cursor IDE (project)
cursor_user|${H}/.cursor|${H}/.cursor/skills|Cursor IDE (user)
copilot|.github|.github/instructions|GitHub Copilot
windsurf|${H}/.codeium|${H}/.codeium/windsurf/skills|Windsurf (Codeium)
cline|.clinerules|.clinerules/skills|Cline
gemini|${H}/.gemini|${H}/.gemini/skills|Gemini CLI
kiro|.kiro|.kiro/skills|Kiro (Amazon)
trae|.trae|.trae/skills|Trae IDE
roo|.roo|.roo/skills|Roo Code
goose|${H}/.config/goose|${H}/.config/goose/skills|Goose (Block)
opencode|${H}/.config/opencode|${H}/.config/opencode/skills|OpenCode
universal|${H}/.agents|${H}/.agents/skills|Universal (~/.agents/skills/)
antigravity|${H}/.gemini/antigravity|${H}/.gemini/antigravity/skills|Google Antigravity
"

# ---------------------------------------------------------------------------
# Arg parsing
# ---------------------------------------------------------------------------

while [ "$#" -gt 0 ]; do
    case "$1" in
        --dry-run)   DRY_RUN=1 ;;
        --list)      LIST_ONLY=1 ;;
        --all)       INSTALL_ALL_PLATFORMS=1 ;;
        --skill)
            shift
            [ -z "$1" ] && err "--skill requires a skill name"
            SPECIFIC_SKILL="$1"
            ;;
        --help|-h)
            printf 'Usage: %s [OPTIONS]\n' "$0"
            printf '\n'
            printf 'Options:\n'
            printf '  --skill NAME    Install only a specific skill\n'
            printf '  --all           Symlink into ALL 14 platforms\n'
            printf '  --list          List detected platforms (no install)\n'
            printf '  --dry-run       Preview actions (no changes)\n'
            printf '  --help          Show this help\n'
            printf '\nOne-liner:\n'
            printf '  curl -fsSL https://raw.githubusercontent.com/YOUR_ORG/AI-OS/main/scripts/bootstrap.sh | sh\n'
            exit 0
            ;;
        *)
            warn "Unknown argument: $1 (ignored)"
            ;;
    esac
    shift
done

# ---------------------------------------------------------------------------
# Step 1: Ensure repo is cloned
# ---------------------------------------------------------------------------

ensure_repo() {
    if [ -d "${INSTALL_BASE}/.git" ]; then
        log "Repo already cloned at: ${INSTALL_BASE}"
        if [ "$DRY_RUN" = "0" ]; then
            log "Pulling latest changes..."
            git -C "${INSTALL_BASE}" pull --ff-only --quiet 2>/dev/null || \
                warn "git pull failed -- using existing clone"
        else
            dry "Would: git -C ${INSTALL_BASE} pull"
        fi
    else
        log "Cloning AI-OS into: ${INSTALL_BASE}"
        if [ "$DRY_RUN" = "1" ]; then
            dry "Would: git clone ${REPO_URL} ${INSTALL_BASE}"
        else
            mkdir -p "$(dirname "${INSTALL_BASE}")"
            git clone --depth=1 "${REPO_URL}" "${INSTALL_BASE}" || \
                err "git clone failed. Check REPO_URL: ${REPO_URL}"
        fi
    fi
}

# ---------------------------------------------------------------------------
# Step 2: Detect or list platforms
# ---------------------------------------------------------------------------

list_platforms() {
    printf '\nDetected AI tools on this system:\n\n'
    found=0
    while IFS='|' read -r name check_path target desc; do
        [ -z "$name" ] && continue
        if [ -e "${check_path}" ]; then
            printf '  [DETECTED] %-20s %s\n' "${name}" "${desc}"
            found=$((found + 1))
        else
            printf '  [absent]   %-20s %s\n' "${name}" "${desc}"
        fi
    done <<EOF
$(printf '%s' "${PLATFORMS}" | grep -v '^$')
EOF
    printf '\nDetected: %d platform(s)\n' "${found}"
}

# ---------------------------------------------------------------------------
# Step 3: Symlink skills into detected platforms
# ---------------------------------------------------------------------------

link_skill() {
    skill_src="$1"   # absolute path to skill directory
    target_base="$2" # target base dir for this platform
    skill_name="$(basename "${skill_src}")"
    target="${target_base}/${skill_name}"

    if [ "$DRY_RUN" = "1" ]; then
        dry "Would symlink: ${skill_src} -> ${target}"
        return 0
    fi

    mkdir -p "${target_base}"

    # Remove stale symlink or old copy
    if [ -L "${target}" ]; then
        rm "${target}"
    elif [ -d "${target}" ]; then
        warn "Directory exists (not a symlink): ${target} -- skipping"
        return 0
    fi

    ln -sf "${skill_src}" "${target}"
    ok "Linked: ${target}"
}

install_for_platform() {
    target_base="$1"
    skills_root="${INSTALL_BASE}/${SKILLS_SUBDIR}"

    if [ ! -d "${skills_root}" ]; then
        warn "No skills found in: ${skills_root}"
        return 0
    fi

    if [ -n "${SPECIFIC_SKILL}" ]; then
        skill_dir="${skills_root}/${SPECIFIC_SKILL}"
        if [ ! -d "${skill_dir}" ]; then
            warn "Skill not found: ${SPECIFIC_SKILL}"
            return 1
        fi
        link_skill "${skill_dir}" "${target_base}"
    else
        # Link all skills
        for skill_dir in "${skills_root}"/*/; do
            [ -d "${skill_dir}" ] || continue
            skill_name="$(basename "${skill_dir}")"
            [ "${skill_name}" = "*" ] && continue
            link_skill "${skill_dir%/}" "${target_base}"
        done
    fi
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

log "AI-OS Bootstrap v1.0"
log "Install base: ${INSTALL_BASE}"
[ "$DRY_RUN" = "1" ] && log "Mode: DRY RUN (no changes)"

if [ "$LIST_ONLY" = "1" ]; then
    list_platforms
    exit 0
fi

ensure_repo

installed=0
skipped=0

while IFS='|' read -r name check_path target_base desc; do
    [ -z "$name" ] && continue

    if [ "$INSTALL_ALL_PLATFORMS" = "0" ] && [ ! -e "${check_path}" ]; then
        continue
    fi

    log "Installing to: ${desc}"
    install_for_platform "${target_base}"
    installed=$((installed + 1))

done <<EOF
$(printf '%s' "${PLATFORMS}" | grep -v '^$')
EOF

printf '\n'
if [ "${installed}" = "0" ] && [ "$INSTALL_ALL_PLATFORMS" = "0" ]; then
    warn "No AI tools detected. Use --all to install everywhere, or --list to see platforms."
    exit 1
fi

if [ "$DRY_RUN" = "0" ]; then
    printf '==========================================\n'
    printf '  AI-OS skills installed!\n'
    printf '  Activate any skill with: /skill-name\n'
    printf '==========================================\n'
else
    printf '[DRY] Would have installed to %d platform(s)\n' "${installed}"
fi
