# FloatTwin 4.0 - Automated Test Suite Runner for Windows PowerShell
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  FloatTwin 4.0: Executing Full Automated Test Suite     " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

.\.venv\Scripts\python.exe -m pytest tests/ -v
if ($LASTEXITCODE -eq 0) {
    Write-Host "`nAll tests passed successfully!" -ForegroundColor Green
} else {
    Write-Host "`nTest failures detected! Please check output above." -ForegroundColor Red
}
exit $LASTEXITCODE
