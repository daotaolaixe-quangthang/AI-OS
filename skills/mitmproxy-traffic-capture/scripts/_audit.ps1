# Audits start_capture.bat located alongside this script (scripts/ folder)
$file = Join-Path $PSScriptRoot 'start_capture.bat'
$lines = Get-Content $file
Write-Host ("Total lines: " + $lines.Count + " | Bytes: " + (Get-Item $file).Length)
Write-Host ""

# ── 1. Label existence ──────────────────────────────────────────────
Write-Host "=== 1. Label existence ===" -ForegroundColor Cyan
$labels = @(
    ':mode_mitmdump', ':mitmdump_no_addon',
    ':mode_mitmproxy', ':mode_mitmweb',
    ':ask_mode', ':ask_target_app', ':choose_mode',
    ':check_cert', ':check_cert_trusted', ':cert_file_ok',
    ':install_mitmproxy', ':launch_app_and_wait',
    ':skip_app_launch', ':show_wait_prompt',
    ':cleanup', ':enable_proxy', ':notify_wininet'
)
foreach ($lbl in $labels) {
    $found = $lines | Where-Object { $_.Trim() -eq $lbl }
    if ($found) { Write-Host "  [OK]      $lbl" -ForegroundColor Green }
    else        { Write-Host "  [MISSING] $lbl" -ForegroundColor Red   }
}

# ── 2. Unescaped >> in echo ─────────────────────────────────────────
Write-Host ""
Write-Host "=== 2. Unescaped >> in echo lines ===" -ForegroundColor Cyan
$badLines = @()
for ($i = 0; $i -lt $lines.Count; $i++) {
    $l = $lines[$i]
    if ($l -match '^\s*echo' -and $l -match '>>' -and $l -notmatch '\^>') {
        $badLines += "  Line $($i+1): $l"
    }
}
if ($badLines.Count -gt 0) {
    Write-Host "  [WARN] Found unescaped >>:" -ForegroundColor Yellow
    $badLines | ForEach-Object { Write-Host $_ }
} else {
    Write-Host "  [OK] No unescaped >> in echo lines" -ForegroundColor Green
}

# ── 3. Goto targets ─────────────────────────────────────────────────
Write-Host ""
Write-Host "=== 3. All goto targets exist ===" -ForegroundColor Cyan
$missingTargets = @()
for ($i = 0; $i -lt $lines.Count; $i++) {
    $l = $lines[$i]
    if ($l -match 'goto\s+(:[\w_]+)') {
        $target = $matches[1]
        $found  = $lines | Where-Object { $_.Trim() -eq $target }
        if (-not $found) { $missingTargets += "  Line $($i+1): goto $target [NOT FOUND]" }
    }
}
if ($missingTargets.Count -gt 0) {
    $missingTargets | ForEach-Object { Write-Host $_ -ForegroundColor Red }
} else {
    Write-Host "  [OK] All goto targets found" -ForegroundColor Green
}

# ── 4. Per-mode flow check ──────────────────────────────────────────
Write-Host ""
Write-Host "=== 4. Per-mode flow (proxy + start + goto_launch) ===" -ForegroundColor Cyan
foreach ($mode in @('mode_mitmdump', 'mode_mitmproxy', 'mode_mitmweb')) {
    $inSection  = $false
    $hasProxy   = $false
    $hasStart   = $false
    $hasGoto    = $false
    foreach ($l in $lines) {
        $t = $l.Trim()
        if ($t -eq ":$mode")               { $inSection = $true  }
        if ($inSection) {
            if ($t -match '^:mode_' -and $t -ne ":$mode") { $inSection = $false }
            if ($l -match 'call :enable_proxy')            { $hasProxy = $true  }
            if ($l -match 'start.*MitmProxy')              { $hasStart = $true  }
            if ($l -match 'goto :launch_app_and_wait')     { $hasGoto  = $true  }
        }
    }
    $ok = $hasProxy -and $hasStart -and $hasGoto
    $status = if ($ok) { 'OK  ' } else { 'FAIL' }
    $color  = if ($ok) { 'Green' } else { 'Red' }
    Write-Host ("  [$status] $mode | enable_proxy=$hasProxy | start=$hasStart | goto_launch=$hasGoto") -ForegroundColor $color
}

# ── 5. cmd /k remnant check ─────────────────────────────────────────
Write-Host ""
Write-Host "=== 5. No broken 'cmd /k """" pattern remaining ===" -ForegroundColor Cyan
$cmdK = $lines | Where-Object { $_ -match 'cmd /k ""' -and $_ -match 'start' }
if ($cmdK) {
    Write-Host "  [WARN] Broken cmd /k found:" -ForegroundColor Yellow
    $cmdK | ForEach-Object { Write-Host "    $_" }
} else {
    Write-Host "  [OK] No broken cmd /k pattern" -ForegroundColor Green
}

# ── 6. start /D pattern check ───────────────────────────────────────
Write-Host ""
Write-Host "=== 6. start /D for target app ===" -ForegroundColor Cyan
$startD = $lines | Where-Object { $_ -match 'start.*Traffic Capture.*\/D' }
if ($startD) {
    Write-Host "  [OK] Found start /D pattern:" -ForegroundColor Green
    $startD | ForEach-Object { Write-Host "    $_" }
} else {
    Write-Host "  [FAIL] start /D pattern not found" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== AUDIT COMPLETE ===" -ForegroundColor Cyan
