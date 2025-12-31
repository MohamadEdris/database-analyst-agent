#!/bin/bash
# Web Application Runner
# Starts the Database Analyst Web Interface
# The MCP server must be running first!

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Change to the project directory
cd "$SCRIPT_DIR" || exit 1

echo -e "${BLUE}=======================================================================${NC}"
echo -e "${BLUE}🌐 Database Analyst Agent - Web Application${NC}"
echo -e "${BLUE}=======================================================================${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${RED}❌ Error: Virtual environment not found${NC}"
    echo "Please run setup first: ./setup.sh"
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}⚠️  Warning: .env file not found${NC}"
    echo "Creating from template..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${GREEN}✅ Created .env - please edit and add your OPENAI_API_KEY${NC}"
        echo ""
    fi
fi

# Check if OpenAI API key is configured
if [ -f ".env" ] && grep -q "your-openai-api-key-here" .env; then
    echo -e "${YELLOW}⚠️  WARNING: OpenAI API key not configured in .env${NC}"
    echo "Please edit .env and set your OPENAI_API_KEY"
    echo ""
fi

# Activate virtual environment
echo -e "${GREEN}🔌 Activating virtual environment...${NC}"
source venv/bin/activate

# Check if activation was successful
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${RED}❌ Error: Failed to activate virtual environment${NC}"
    exit 1
fi

# Check if web_app.py exists
if [ ! -f "web_app.py" ]; then
    echo -e "${RED}❌ Error: web_app.py not found${NC}"
    exit 1
fi

# Check if MCP server is running
MCP_PORT=$(grep -oP '^MCP_SERVER_PORT=\K.*' .env 2>/dev/null || echo "9000")
if ! nc -z localhost "$MCP_PORT" 2>/dev/null && ! curl -s http://localhost:"$MCP_PORT"/mcp >/dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Warning: MCP server doesn't appear to be running on port $MCP_PORT${NC}"
    echo "Please start the MCP server first:"
    echo "  ./run_mcp_server.sh --http"
    echo "  # Or in background: nohup python src/mcp_db_server.py > /tmp/mcp_server.log 2>&1 &"
    echo ""
    echo "Proceeding anyway - you can connect later via the web interface..."
    echo ""
fi

echo -e "${GREEN}✅ Virtual environment activated${NC}"
echo ""
echo -e "${BLUE}🚀 Starting Web Application...${NC}"
echo "----------------------------------------"
echo -e "${GREEN}📱 Access the app at:${NC}"
echo "   • http://localhost:5000"
echo "   • http://127.0.0.1:5000"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
echo "----------------------------------------"
echo ""

# Run the web application
python web_app.py

# Deactivate when done (only reached if app stops)
deactivate
echo -e "\n${YELLOW}Web application stopped${NC}"
