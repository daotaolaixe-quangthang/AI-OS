# EDIT THIS: Set to the full path of your target .exe
$exe = 'C:\Apps\MyDesktopApp\MyDesktopApp.exe'
$dir = Split-Path $exe

Write-Host "[TEST 1] exe exists : $(Test-Path $exe)"
Write-Host "[TEST 2] WorkingDir : $dir"

Write-Host ""
Write-Host "[TEST 3] Launching via Start-Process (same as 'start /D dir exe' in batch)..."
try {
    $proc = Start-Process -FilePath $exe -WorkingDirectory $dir -PassThru
    Start-Sleep -Seconds 2
    if ($null -ne $proc -and -not $proc.HasExited) {
        Write-Host "[OK] Process is running. PID = $($proc.Id)"
    } elseif ($null -ne $proc -and $proc.HasExited) {
        Write-Host "[FAIL] Process started but exited immediately. ExitCode = $($proc.ExitCode)"
    } else {
        Write-Host "[OK] Start-Process returned (GUI app - no PID tracking)"
    }
} catch {
    Write-Host "[FAIL] Start-Process error: $($_.Exception.Message)"
}

Write-Host ""
Write-Host "If the target app window appeared = start /D mechanism works correctly."
Write-Host "If nothing appeared = the exe has a startup problem unrelated to the script."
