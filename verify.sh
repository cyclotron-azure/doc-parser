#!/bin/bash
# Verification script for uv setup

echo "🔍 Verifying Operations Intake & Triage Agent Setup..."
echo ""

errors=0

# Check uv
echo -n "Checking uv installation... "
if command -v uv &> /dev/null; then
    version=$(uv --version)
    echo "✅ $version"
else
    echo "❌ uv not found"
    echo "  Install: curl -LsSf https://astral.sh/uv/install.sh | sh"
    ((errors++))
fi

# Check Python
echo -n "Checking Python... "
if command -v python3 &> /dev/null; then
    version=$(python3 --version)
    echo "✅ $version"
else
    echo "❌ Python3 not found"
    ((errors++))
fi

# Check .env
echo -n "Checking .env configuration... "
if [ -f .env ]; then
    echo "✅ .env exists"
    if grep -q "AZURE_OPENAI_API_KEY" .env; then
        if grep "AZURE_OPENAI_API_KEY=\$" .env || grep "AZURE_OPENAI_API_KEY=$" .env > /dev/null 2>&1; then
            echo "  ⚠️  Warning: AZURE_OPENAI_API_KEY not configured"
            ((errors++))
        else
            echo "  ✅ AZURE_OPENAI_API_KEY is set"
        fi
    fi
else
    echo "❌ .env not found"
    echo "  Create: cp .env.example .env"
    ((errors++))
fi

# Check venv
echo -n "Checking virtual environment... "
if [ -d .venv ]; then
    echo "✅ .venv directory exists"
else
    echo "⚠️  .venv not found (will be created with 'uv sync')"
fi

# Check project files
echo ""
echo "Checking project files..."
files=("pyproject.toml" "src/models.py" "src/agent.py" "examples/01_basic_triage.py")
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✅ $file"
    else
        echo "  ❌ $file"
        ((errors++))
    fi
done

# Summary
echo ""
if [ $errors -eq 0 ]; then
    echo "✅ All checks passed!"
    echo ""
    echo "Next steps:"
    echo "  1. uv sync                              # Install dependencies"
    echo "  2. Edit .env with Azure credentials"
    echo "  3. uv run python examples/01_basic_triage.py  # Run first example"
else
    echo "❌ $errors check(s) failed"
    echo ""
    echo "Please fix the issues above and run this script again."
fi
