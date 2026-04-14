# bootstrap.ps1 -- AI-OS Universal Quick Installer (Windows PowerShell)
#
# One-liner install (run in PowerShell as Administrator or normal user):
#   irm https://raw.githubusercontent.com/YOUR_ORG/AI-OS/main/scripts/bootstrap.ps1 | iex
#
# Or clone and run locally:
#   .\scripts\bootstrap.ps1
#   .\scripts\bootstrap.ps1 -Skill mitmproxy-traffic-capture
#   .\scripts\bootstrap.ps1 -List
#   .\scripts\bootstrap.ps1 -DryRun
#   .\scripts\bootstrap.ps1 -All
#
# What it does:
#   1. Clone AI-OS repo into ~/.agents/skills/ai-os  (or pull if exists)
#   2. Detect AI tools present on this system (14 platforms)
#   3. Symlink/copy each skill into detected tool config dirs
#   4. Print activation instructions

[CmdletBinding()]
param(
    [string]  $Skill    = "",        # Install only a specific skill
    [switch]  $All,                  # Install for ALL 14 platforms
    [switch]  $List,                 # List detected platforms (no install)
    [switch]  $DryRun,               # Preview actions (no changes)
    [switch]  $Help
)

Set-StrictMode -Off
$ErrorActionPreference = "Stop"

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

$REPO_URL     = "https://github.com/YOUR_ORG/AI-OS.git"
$INSTALL_BASE = Join-Path $HOME ".agents\skills\ai-os"
$SKILLS_SUB   = "skills"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

function Write-Log   { Write-Host "[INFO]  $args" }
function Write-Ok    { Write-Host "[OK]    $args" }
function Write-Warn  { Write-Host "[WARN]  $args" }
function Write-Dry   { Write-Host "[DRY]   $args" }
function Write-Skip  { Write-Host "[SKIP]  $args" }
function Write-Err   { Write-Host "[ERROR] $args" -ForegroundColor Red; exit 1 }

# ---------------------------------------------------------------------------
# Platform definitions
# Format: name, check_path, target_base, description
# ---------------------------------------------------------------------------

$H = $HOME  # usually C:\Users\<name>

$Platforms = @(
    @{ Name="claude";        Check="$H\.claude";               Target="$H\.claude\skills";                   Desc="Claude Code (Anthropic)" },
    @{ Name="cursor_project";Check=".cursor";                  Target=".cursor\rules\skills";                Desc="Cursor IDE (project-level)" },
    @{ Name="cursor_user";   Check="$H\.cursor";               Target="$H\.cursor\skills";                   Desc="Cursor IDE (user-level)" },
    @{ Name="copilot";       Check=".github";                  Target=".github\instructions";                Desc="GitHub Copilot" },
    @{ Name="windsurf";      Check="$H\.codeium";              Target="$H\.codeium\windsurf\skills";         Desc="Windsurf (Codeium)" },
    @{ Name="cline";         Check=".clinerules";              Target=".clinerules\skills";                  Desc="Cline" },
    @{ Name="gemini";        Check="$H\.gemini";               Target="$H\.gemini\skills";                   Desc="Gemini CLI" },
    @{ Name="kiro";          Check=".kiro";                    Target=".kiro\skills";                        Desc="Kiro (Amazon)" },
    @{ Name="trae";          Check=".trae";                    Target=".trae\skills";                        Desc="Trae IDE" },
    @{ Name="roo";           Check=".roo";                     Target=".roo\skills";                         Desc="Roo Code" },
    @{ Name="goose";         Check="$H\.config\goose";         Target="$H\.config\goose\skills";             Desc="Goose (Block)" },
    @{ Name="opencode";      Check="$H\.config\opencode";      Target="$H\.config\opencode\skills";          Desc="OpenCode" },
    @{ Name="universal";     Check="$H\.agents";               Target="$H\.agents\skills";                   Desc="Universal (~/.agents/skills/)" },
    @{ Name="antigravity";   Check="$H\.gemini\antigravity";   Target="$H\.gemini\antigravity\skills";       Desc="Google Antigravity" }
)

# ---------------------------------------------------------------------------

if ($Help) {
    Write-Host @"
bootstrap.ps1 -- AI-OS Universal Quick Installer (Windows)

Usage:
  .\scripts\bootstrap.ps1 [OPTIONS]

Options:
  -Skill NAME    Install only a specific skill
  -All           Symlink/copy into ALL 14 platforms
  -List          List detected platforms (no install)
  -DryRun        Preview actions (no changes)
  -Help          Show this help

One-liner (PowerShell):
  irm https://raw.githubusercontent.com/YOUR_ORG/AI-OS/main/scripts/bootstrap.ps1 | iex
"@
    exit 0
}

# ---------------------------------------------------------------------------
# Step 1: Ensure repo is cloned / updated
# ---------------------------------------------------------------------------

function Ensure-Repo {
    if (Test-Path (Join-Path $INSTALL_BASE ".git")) {
        Write-Log "Repo already cloned at: $INSTALL_BASE"
        if (-not $DryRun) {
            Write-Log "Pulling latest changes..."
            try {
                & git -C $INSTALL_BASE pull --ff-only --quiet 2>$null
            } catch {
                Write-Warn "git pull failed -- using existing clone"
            }
        } else {
            Write-Dry "Would: git -C $INSTALL_BASE pull"
        }
    } else {
        Write-Log "Cloning AI-OS into: $INSTALL_BASE"
        if ($DryRun) {
            Write-Dry "Would: git clone $REPO_URL $INSTALL_BASE"
        } else {
            $parent = Split-Path $INSTALL_BASE -Parent
            if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Force $parent | Out-Null }
            & git clone --depth=1 $REPO_URL $INSTALL_BASE
            if ($LASTEXITCODE -ne 0) { Write-Err "git clone failed. Check REPO_URL: $REPO_URL" }
        }
    }
}

# ---------------------------------------------------------------------------
# Step 2: List detected platforms
# ---------------------------------------------------------------------------

function Show-Platforms {
    Write-Host "`nDetected AI tools on this system:`n"
    $found = 0
    foreach ($p in $Platforms) {
        $exists = Test-Path $p.Check
        if ($exists) {
            Write-Host ("  [DETECTED] {0,-20} {1}" -f $p.Name, $p.Desc)
            $found++
        } else {
            Write-Host ("  [absent]   {0,-20} {1}" -f $p.Name, $p.Desc)
        }
    }
    Write-Host "`nDetected: $found platform(s)"
}

# ---------------------------------------------------------------------------
# Step 3: Link/copy skill into a platform target
# ---------------------------------------------------------------------------

function Install-Skill {
    param([string]$SkillSrc, [string]$TargetBase)

    $skillName = Split-Path $SkillSrc -Leaf
    $target    = Join-Path $TargetBase $skillName

    if ($DryRun) {
        Write-Dry "Would link: $SkillSrc -> $target"
        return
    }

    if (-not (Test-Path $TargetBase)) {
        New-Item -ItemType Directory -Force $TargetBase | Out-Null
    }

    # Remove existing symlink/dir
    if (Test-Path $target) {
        $item = Get-Item $target -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            Remove-Item $target -Force
        } else {
            Write-Skip "Already exists (not a symlink): $target"
            return
        }
    }

    # Try symlink (requires Admin or Developer Mode on Windows)
    try {
        New-Item -ItemType SymbolicLink -Path $target -Target $SkillSrc | Out-Null
        Write-Ok "Linked: $target"
    } catch {
        # Fallback: robocopy (junction-equivalent copy)
        Write-Warn "Symlink failed (no Admin?). Copying instead: $target"
        & robocopy $SkillSrc $target /MIR /NFL /NDL /NJS /NJH /NC /NS 2>$null | Out-Null
        Write-Ok "Copied: $target"
    }
}

function Install-ForPlatform {
    param([string]$TargetBase)

    $skillsRoot = Join-Path $INSTALL_BASE $SKILLS_SUB

    if (-not (Test-Path $skillsRoot)) {
        Write-Warn "No skills found at: $skillsRoot"
        return
    }

    if ($Skill -ne "") {
        $skillDir = Join-Path $skillsRoot $Skill
        if (-not (Test-Path $skillDir)) { Write-Warn "Skill not found: $Skill"; return }
        Install-Skill -SkillSrc $skillDir -TargetBase $TargetBase
    } else {
        Get-ChildItem $skillsRoot -Directory | ForEach-Object {
            Install-Skill -SkillSrc $_.FullName -TargetBase $TargetBase
        }
    }
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

Write-Log "AI-OS Bootstrap v1.0 (PowerShell)"
Write-Log "Install base: $INSTALL_BASE"
if ($DryRun) { Write-Log "Mode: DRY RUN (no changes)" }

if ($List) {
    Show-Platforms
    exit 0
}

Ensure-Repo

$installed = 0

foreach ($p in $Platforms) {
    $detected = Test-Path $p.Check
    if (-not $All -and -not $detected) { continue }

    Write-Log "Installing to: $($p.Desc)"
    Install-ForPlatform -TargetBase $p.Target
    $installed++
}

if ($installed -eq 0 -and -not $All) {
    Write-Warn "No AI tools detected. Use -All to install everywhere, or -List to see platforms."
    exit 1
}

Write-Host ""
if (-not $DryRun) {
    Write-Host "=========================================="
    Write-Host "  AI-OS skills installed!"
    Write-Host "  Activate any skill with: /skill-name"
    Write-Host "=========================================="
} else {
    Write-Dry "Would have installed to $installed platform(s)"
}
