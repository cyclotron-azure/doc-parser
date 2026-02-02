# Setup script for Operations Intake & Triage Agent
# This script sets up the project using uv (Windows PowerShell version)

Write-Host "🚀 Setting up Operations Intake & Triage Agent..." -ForegroundColor Green
Write-Host ""

# Check if uv is installed
try {
    uv --version | Out-Null
    Write-Host "✓ uv is available" -ForegroundColor Green
}
catch {
    Write-Host "📦 uv not found. Installing uv..." -ForegroundColor Yellow
    
    # Try to install via PowerShell
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -Uri https://astral.sh/uv/install.ps1 -OutFile $env:TEMP\uv-install.ps1
    & $env:TEMP\uv-install.ps1
    
    Write-Host "✓ uv installed successfully" -ForegroundColor Green
}

Write-Host ""
Write-Host "🔄 Installing dependencies with uv..." -ForegroundColor Cyan
uv sync

# Create .env if it doesn't exist
if (-Not (Test-Path .env)) {
    Write-Host "📝 Creating .env from .env.example..." -ForegroundColor Yellow
    Copy-Item .env.example .env
    Write-Host ""
    Write-Host "⚠️  IMPORTANT: Edit .env with your Azure credentials:" -ForegroundColor Yellow
    Write-Host "   - AZURE_PROJECT_ENDPOINT"
    Write-Host "   - AZURE_OPENAI_ENDPOINT"
    Write-Host "   - AZURE_OPENAI_API_KEY"
}

Write-Host ""
Write-Host "✅ Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📖 Next steps:" -ForegroundColor Cyan
Write-Host "  1. Edit .env with your Azure credentials"
Write-Host "  2. Run: uv run python examples/01_basic_triage.py"
Write-Host "  3. Read QUICKSTART.md for more examples"
