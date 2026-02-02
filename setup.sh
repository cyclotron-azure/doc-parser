#!/bin/bash
# Setup script for Operations Intake & Triage Agent
# This script sets up the project using uv

set -e

echo "🚀 Setting up Operations Intake & Triage Agent..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "📦 uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

echo "✓ uv is available"

# Sync dependencies
echo "🔄 Installing dependencies with uv..."
uv sync

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env from .env.example..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Edit .env with your Azure credentials:"
    echo "   - AZURE_PROJECT_ENDPOINT"
    echo "   - AZURE_OPENAI_ENDPOINT"
    echo "   - AZURE_OPENAI_API_KEY"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📖 Next steps:"
echo "  1. Edit .env with your Azure credentials"
echo "  2. Run: uv run python examples/01_basic_triage.py"
echo "  3. Read QUICKSTART.md for more examples"
