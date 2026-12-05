$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path '.\.venv\Scripts\python.exe')) {
    py -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar ambiente Python.' }
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependencias.' }
}
if (-not $env:MEDTECH_API_KEY) {
    $secret = Read-Host 'Cole a chave Gemini (Enter sem chave = modo local)' -AsSecureString
    if ($secret.Length -gt 0) {
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
        try { $env:MEDTECH_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim() }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    }
}
$env:MEDTECH_MODEL = 'gemini-3.5-flash-lite'
$env:MEDTECH_API_BASE = 'https://generativelanguage.googleapis.com/v1beta/openai/'
if (-not $env:MEDTECH_DECISION) { $env:MEDTECH_DECISION = '1' }
Write-Host 'MedTech v0.4. Abra http://127.0.0.1:8000. Use apenas dados inventados.'
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000
