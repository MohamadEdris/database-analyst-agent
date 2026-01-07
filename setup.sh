#!/bin/bash

# Setup script for Database Analyst Agent
# This script sets up the entire environment
# Compatible with Linux, macOS, and WSL

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "======================================================================="
echo "🚀 Database Analyst Agent - Setup Script"
echo "======================================================================="
echo ""

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR" || exit 1

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Error: Python 3 is not installed${NC}"
    echo "Please install Python 3.8 or higher from https://www.python.org/downloads/"
    exit 1
fi

# Check Python version
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo -e "   ${GREEN}Found: Python $python_version${NC}"

# Check if Python version is 3.8 or higher
required_version="3.8"
if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)" 2>/dev/null; then
    echo -e "${RED}❌ Error: Python 3.8 or higher is required${NC}"
    echo "   Current version: $python_version"
    exit 1
fi

# Check if pip is installed
if ! python3 -m pip --version &> /dev/null; then
    echo -e "${RED}❌ Error: pip is not installed${NC}"
    echo "Please install pip: python3 -m ensurepip --upgrade"
    exit 1
fi

# Check if we're in the right directory
if [ ! -f "requirements.txt" ]; then
    echo "❌ Error: requirements.txt not found. Please run this script from the project root."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "   ✅ Virtual environment created"
else
    echo ""
    echo "📦 Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "📥 Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "   ✅ Dependencies installed"

# Create data directory if it doesn't exist
echo ""
echo "📁 Checking data directory..."
mkdir -p data

# Create database
echo ""
echo "🗄️ Creating SQLite database..."
if [ -f "data/shop.db" ]; then
    echo -e "   ${YELLOW}Database already exists. Recreating...${NC}"
    rm -f data/shop.db
fi

if [ ! -f "data/schema_and_data.sql" ]; then
    echo -e "${RED}❌ Error: data/schema_and_data.sql not found${NC}"
    exit 1
fi

python3 << EOF
import sqlite3
try:
    with open('data/schema_and_data.sql', 'r') as f:
        sql = f.read()
    con = sqlite3.connect('data/shop.db')
    con.executescript(sql)
    con.commit()
    con.close()
    print('   ✅ Database created successfully')
except Exception as e:
    print(f'   ❌ Error creating database: {e}')
    exit(1)
EOF

# Create .env file from example if it doesn't exist
echo ""
echo "⚙️ Setting up environment configuration..."
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "   ${GREEN}✅ Created .env file from .env.example${NC}"
        echo -e "   ${YELLOW}⚠️  IMPORTANT: Edit .env and add your OPENAI_API_KEY${NC}"
    else
        echo -e "${RED}❌ Error: .env.example not found${NC}"
        exit 1
    fi
else
    echo -e "   ${BLUE}.env file already exists${NC}"
    # Check if API key is set
    if grep -q "your-openai-api-key-here" .env; then
        echo -e "   ${YELLOW}⚠️  WARNING: Please update your OPENAI_API_KEY in .env${NC}"
    fi
fi

# Run tests
echo ""
echo "🧪 Running tests..."
python test_system.py
test_result=$?

echo ""
echo "======================================================================="
if [ $test_result -eq 0 ]; then
    echo -e "${GREEN}✅ Setup Complete!${NC}"
    echo "======================================================================="
    echo ""
    echo -e "${BLUE}📝 Next Steps:${NC}"
    echo ""
    echo "  1. ${YELLOW}Edit .env and add your OpenAI API key:${NC}"
    echo "     nano .env  # or use your preferred editor"
    echo "     Set: OPENAI_API_KEY=sk-..."
    echo ""
    echo "  2. ${YELLOW}Start the MCP Server (in terminal 1):${NC}"
    echo "     ./run_mcp_server.sh"
    echo "     # Or run in background:"
    echo "     nohup python src/mcp_db_server.py > /tmp/mcp_server.log 2>&1 &"
    echo ""
    echo "  3. ${YELLOW}Start the Web App (in terminal 2):${NC}"
    echo "     ./run_web_app.sh"
    echo "     # Then open: http://localhost:5000"
    echo ""
    echo "  4. ${YELLOW}Or run the CLI agent:${NC}"
    echo "     source venv/bin/activate"
    echo "     python src/agent_client.py --server src/mcp_db_server.py \\"
    echo "       --db data/shop.db --model gpt-4o-mini"
    echo ""
    echo -e "${BLUE}📚 Documentation:${NC}"
    echo "     README.md - Project overview"
    echo "     QUICKSTART.md - Quick start guide"
    echo "     WEB_APP_GUIDE.md - Web interface guide"
    echo ""
    echo -e "${GREEN}🎉 Happy analyzing!${NC}"
else
    echo -e "${RED}❌ Setup completed with test failures${NC}"
    echo "======================================================================="
    echo "Please review the errors above and try again."
    echo ""
    echo "Common issues:"
    echo "  - Missing Python dependencies: pip install -r requirements.txt"
    echo "  - Python version < 3.8: Please upgrade Python"
    echo ""
    exit 1
fi
