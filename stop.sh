#!/bin/bash
# Stop Script
# Stops all running Database Analyst Agent services

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=======================================================================${NC}"
echo -e "${BLUE}🛑 Database Analyst Agent - Stop Services${NC}"
echo -e "${BLUE}=======================================================================${NC}"
echo ""

# Function to stop a process
stop_process() {
    local name=$1
    local pattern=$2
    
    pids=$(pgrep -f "$pattern" 2>/dev/null || true)
    if [ -n "$pids" ]; then
        echo -e "${YELLOW}Stopping $name...${NC}"
        pkill -f "$pattern"
        sleep 1
        
        # Check if still running
        if pgrep -f "$pattern" >/dev/null 2>&1; then
            echo -e "${YELLOW}  Force killing $name...${NC}"
            pkill -9 -f "$pattern"
            sleep 1
        fi
        
        if ! pgrep -f "$pattern" >/dev/null 2>&1; then
            echo -e "${GREEN}✅ $name stopped${NC}"
        else
            echo -e "${RED}❌ Failed to stop $name${NC}"
        fi
    else
        echo -e "${BLUE}  $name is not running${NC}"
    fi
}

# Stop services
stop_process "Web App" "python.*web_app.py"
stop_process "MCP Server" "python.*mcp_db_server.py"

echo ""
echo -e "${GREEN}✅ All services stopped${NC}"
echo ""
