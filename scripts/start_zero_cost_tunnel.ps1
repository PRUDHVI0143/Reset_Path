# Reset Path 2.0 — Phase 5 Zero-Cost Local Backend + Cloudflare Tunnel Helper
# Preserves full BGE, pgvector, LangGraph, Gemini + Groq, and Supabase integration at $0/month without a credit card.

param(
    [int]$Port = 8000,
    [string]$TunnelToken = ""
)

$ErrorActionPreference = "Stop"

Write-Host "Starting Reset Path 2.0 FastAPI backend on http://127.0.0.1:$Port ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$Port", "--workers", "1" -PassThru -NoNewWindow

Start-Sleep -Seconds 3

if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    Write-Host "cloudflared not found. Install via: winget install Cloudflare.cloudflared" -ForegroundColor Yellow
    Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
    exit 1
}

try {
    if ($TunnelToken) {
        Write-Host "Starting named Cloudflare Tunnel..." -ForegroundColor Green
        cloudflared tunnel run --token $TunnelToken
    } else {
        Write-Host "Starting temporary Quick Tunnel (copy the https://*.trycloudflare.com URL to Vercel NEXT_PUBLIC_API_URL)..." -ForegroundColor Green
        cloudflared tunnel --url "http://127.0.0.1:$Port"
    }
} finally {
    if ($backendProc -and -not $backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
