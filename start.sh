#!/bin/bash
# Quick Start Script
# Starts both MCP Server and Web App in one command
# Perfect for quick demos and development

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR" || exit 1

echo -e "${BLUE}=======================================================================${NC}"
echo -e "${BLUE}🚀 Database Analyst Agent - Quick Start${NC}"
echo -e "${BLUE}=======================================================================${NC}"
echo ""

# Check if setup has been run
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⚠️  Virtual environment not found. Running setup...${NC}"
    echo ""
    ./setup.sh
    echo ""
fi

# Check if .env exists and has API key
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}⚠️  .env file not found. Running setup...${NC}"
    echo ""
    ./setup.sh
    echo ""
fi

if [ -f ".env" ] && grep -q "your-openai-api-key-here" .env; then
    echo -e "${RED}❌ Error: OpenAI API key not configured${NC}"
    echo ""
    echo "Please edit .env and set your OPENAI_API_KEY:"
    echo "  nano .env  # or use your preferred editor"
    echo ""
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

echo -e "${GREEN}✅ Environment ready${NC}"
echo ""
echo -e "${BLUE}📡 Starting MCP Server in background...${NC}"

# Kill any existing instances
pkill -f "python src/mcp_db_server.py" 2>/dev/null || true
pkill -f "python web_app.py" 2>/dev/null || true
sleep 1

# Start MCP server in background
nohup python src/mcp_db_server.py > /tmp/mcp_server.log 2>&1 &
MCP_PID=$!
echo -e "${GREEN}✅ MCP Server started (PID: $MCP_PID)${NC}"
echo "   Logs: /tmp/mcp_server.log"

# Wait for MCP server to be ready
echo ""
echo "⏳ Waiting for MCP server to be ready..."
for i in {1..10}; do
    if curl -s http://localhost:9000/mcp >/dev/null 2>&1; then
        echo -e "${GREEN}✅ MCP Server is ready${NC}"
        break
    fi
    if [ $i -eq 10 ]; then
        echo -e "${RED}❌ MCP Server failed to start${NC}"
        echo "Check logs: tail -f /tmp/mcp_server.log"
        exit 1
    fi
    sleep 1
done

# Start Web App in background
echo ""
echo -e "${BLUE}🌐 Starting Web Application in background...${NC}"
nohup python web_app.py > /tmp/web_app.log 2>&1 &
WEB_PID=$!
echo -e "${GREEN}✅ Web App started (PID: $WEB_PID)${NC}"
echo "   Logs: /tmp/web_app.log"

# Wait for Web App to be ready
echo ""
echo "⏳ Waiting for Web App to be ready..."
for i in {1..10}; do
    if curl -s http://localhost:5000 >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Web App is ready${NC}"
        break
    fi
    if [ $i -eq 10 ]; then
        echo -e "${RED}❌ Web App failed to start${NC}"
        echo "Check logs: tail -f /tmp/web_app.log"
        exit 1
    fi
    sleep 1
done

# Display success message
echo ""
echo -e "${GREEN}=======================================================================${NC}"
echo -e "${GREEN}✅ All services started successfully!${NC}"
echo -e "${GREEN}=======================================================================${NC}"
echo ""
echo -e "${BLUE}📱 Access the Web Interface:${NC}"
echo "   🌐 http://localhost:5000"
echo ""
echo -e "${BLUE}📊 Service Status:${NC}"
echo "   • MCP Server: PID $MCP_PID (http://localhost:9000/mcp)"
echo "   • Web App: PID $WEB_PID (http://localhost:5000)"
echo ""
echo -e "${BLUE}📝 View Logs:${NC}"
echo "   tail -f /tmp/mcp_server.log  # MCP Server logs"
echo "   tail -f /tmp/web_app.log     # Web App logs"
echo ""
echo -e "${BLUE}🛑 Stop Services:${NC}"
echo "   kill $MCP_PID $WEB_PID"
echo "   # Or: pkill -f 'python.*mcp_db_server|python.*web_app'"
echo ""
echo -e "${GREEN}🎉 Happy analyzing!${NC}"
echo ""

# Keep script running and show logs
echo -e "${YELLOW}Following Web App logs (Ctrl+C to exit)...${NC}"
echo "======================================================================="
tail -f /tmp/web_app.log
