# Optional local secret setup. Never sends or prints the key.
$ErrorActionPreference = 'Stop'
Write-Host 'TALAP AI: local Meta API key setup' -ForegroundColor Cyan
Write-Host 'Type or paste the NEW key. It will not be echoed to the console.'
$secure = Read-Host -AsSecureString 'META_API_KEY'
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    if ([string]::IsNullOrWhiteSpace($key) -or $key.Contains("`r") -or $key.Contains("`n")) {
        Write-Host 'Invalid or empty key.' -ForegroundColor Red
        exit 1
    }
    $target = Join-Path $PSScriptRoot '.env'
    $lines = @()
    if (Test-Path -LiteralPath $target) {
        $lines = @(Get-Content -LiteralPath $target -Encoding UTF8 | Where-Object { $_ -notmatch '^\s*META_API_KEY\s*=' })
    }
    $lines += 'META_API_KEY=' + $key
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllLines($target, [string[]]$lines, $utf8)
    Write-Host 'Saved locally to .env. Restart START_HERE.bat.' -ForegroundColor Green
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    Remove-Variable key -ErrorAction SilentlyContinue
}
