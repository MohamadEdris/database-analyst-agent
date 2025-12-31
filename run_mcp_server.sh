#!/bin/bash
# MCP Server Runner
# Starts the Database Analyst MCP Server
# Usage: ./run_mcp_server.sh [--http|--stdio]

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
echo -e "${BLUE}🚀 Database Analyst Agent - MCP Server${NC}"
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
    echo "Using default configuration. Run ./setup.sh to create .env"
fi

# Activate virtual environment
echo -e "${GREEN}🔌 Activating virtual environment...${NC}"
source venv/bin/activate

# Check if activation was successful
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${RED}❌ Error: Failed to activate virtual environment${NC}"
    exit 1
fi

# Check if mcp_db_server.py exists
if [ ! -f "src/mcp_db_server.py" ]; then
    echo -e "${RED}❌ Error: src/mcp_db_server.py not found${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Virtual environment activated${NC}"
echo ""
echo -e "${BLUE}📡 Starting MCP Server...${NC}"
echo "----------------------------------------"

# Parse command line arguments
MODE="${1:---stdio}"  # Default to stdio mode

if [ "$MODE" = "--http" ]; then
    echo -e "${GREEN}Mode: HTTP Server${NC}"
    echo "Endpoint: http://localhost:9000/mcp"
    echo "Press Ctrl+C to stop"
    echo "----------------------------------------"
    python src/mcp_db_server.py
elif [ "$MODE" = "--stdio" ]; then
    echo -e "${GREEN}Mode: STDIO (for CLI agent)${NC}"
    echo "Press Ctrl+C to stop"
    echo "----------------------------------------"
    python src/mcp_db_server.py --stdio
else
    echo -e "${RED}❌ Invalid mode: $MODE${NC}"
    echo "Usage: ./run_mcp_server.sh [--http|--stdio]"
    exit 1
fi

# Deactivate when done (only reached if server stops)
deactivate
echo -e "\n${YELLOW}MCP Server stopped${NC}"
