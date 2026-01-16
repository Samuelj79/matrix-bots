#!/bin/bash
set -e

echo "🚀 Jean Matrix Bot Setup"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Create venv
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Upgrade pip
pip install -q --upgrade pip

# Install dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Create directories
mkdir -p data logs

# Create .env if not exists
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "⚠️  Please edit .env and add your Matrix access token!"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔐 NEXT STEPS:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Generate access token:"
echo "   python3 get_token.py"
echo ""
echo "2. Or manually edit .env:"
echo "   nano .env"
echo ""
echo "3. Start the bot:"
echo "   source venv/bin/activate"
echo "   python -m jean.core.bot"
echo ""
echo "4. Or install as daemon:"
echo "   sudo ../install-daemon.sh jean"
echo ""
