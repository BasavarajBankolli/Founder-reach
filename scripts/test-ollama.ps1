# Run BEFORE starting the app. Verifies qwen2.5:3b works on your machine and measures speed.
# PowerShell:  .\scripts\test-ollama.ps1
$ErrorActionPreference = "Stop"
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  Write-Host "Ollama not installed. Download: https://ollama.com/download/windows" -ForegroundColor Yellow; exit 1 }
Write-Host "Pulling qwen2.5:3b (about 1.9 GB, one time)..."
ollama pull qwen2.5:3b
$body = @{
  model = "qwen2.5:3b"; stream = $false; format = "json"
  options = @{ num_ctx = 2048; temperature = 0.4; num_predict = 200 }
  messages = @(
    @{ role = "system"; content = "Reply with JSON only." },
    @{ role = "user"; content = 'Extract JSON {"skills":[],"languages":[]} from: "Built APIs in Go and Python with PostgreSQL and Docker."' }
  )
} | ConvertTo-Json -Depth 6
$sw = [Diagnostics.Stopwatch]::StartNew()
$r = Invoke-RestMethod -Uri http://localhost:11434/api/chat -Method Post -Body $body -ContentType "application/json"
$sw.Stop()
Write-Host "`nResponse:" $r.message.content
Write-Host ("Seconds: {0:N1}" -f $sw.Elapsed.TotalSeconds)
try { $null = $r.message.content | ConvertFrom-Json; Write-Host "Valid JSON: YES" -ForegroundColor Green }
catch { Write-Host "Valid JSON: NO" -ForegroundColor Red }
