#!/bin/bash
# Verify Installation Script
# Checks that everything is set up correctly

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

ERRORS=0
WARNINGS=0

echo -e "${BLUE}=======================================================================${NC}"
echo -e "${BLUE}🔍 Database Analyst Agent - Installation Verification${NC}"
echo -e "${BLUE}=======================================================================${NC}"
echo ""

# Check Python version
echo -e "${BLUE}Checking Python...${NC}"
if command -v python3 &> /dev/null; then
    python_version=$(python3 --version 2>&1 | awk '{print $2}')
    echo -e "${GREEN}✅ Python found: $python_version${NC}"
    
    if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)" 2>/dev/null; then
        echo -e "${RED}❌ Python 3.8+ required, found $python_version${NC}"
        ((ERRORS++))
    fi
else
    echo -e "${RED}❌ Python 3 not found${NC}"
    ((ERRORS++))
fi
echo ""

# Check virtual environment
echo -e "${BLUE}Checking virtual environment...${NC}"
if [ -d "venv" ]; then
    echo -e "${GREEN}✅ Virtual environment exists${NC}"
    
    # Try to activate and check packages
    source venv/bin/activate
    
    # Check required packages
    packages=("mcp" "httpx" "openai" "flask" "flask_cors")
    for pkg in "${packages[@]}"; do
        if python3 -c "import $pkg" 2>/dev/null; then
            echo -e "${GREEN}  ✅ $pkg installed${NC}"
        else
            echo -e "${RED}  ❌ $pkg missing${NC}"
            ((ERRORS++))
        fi
    done
    
    deactivate
else
    echo -e "${RED}❌ Virtual environment not found${NC}"
    echo -e "${YELLOW}   Run: ./setup.sh${NC}"
    ((ERRORS++))
fi
echo ""

# Check .env file
echo -e "${BLUE}Checking configuration...${NC}"
if [ -f ".env" ]; then
    echo -e "${GREEN}✅ .env file exists${NC}"
    
    if grep -q "your-openai-api-key-here" .env 2>/dev/null; then
        echo -e "${YELLOW}  ⚠️  OpenAI API key not configured${NC}"
        ((WARNINGS++))
    else
        echo -e "${GREEN}  ✅ OpenAI API key configured${NC}"
    fi
else
    echo -e "${RED}❌ .env file not found${NC}"
    echo -e "${YELLOW}   Run: cp .env.example .env${NC}"
    ((ERRORS++))
fi
echo ""

# Check database
echo -e "${BLUE}Checking database...${NC}"
if [ -f "data/shop.db" ]; then
    echo -e "${GREEN}✅ Database file exists${NC}"
    
    # Check if database has tables
    table_count=$(sqlite3 data/shop.db "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';" 2>/dev/null || echo "0")
    if [ "$table_count" -gt 0 ]; then
        echo -e "${GREEN}  ✅ Database has $table_count table(s)${NC}"
    else
        echo -e "${RED}  ❌ Database is empty${NC}"
        ((ERRORS++))
    fi
else
    echo -e "${RED}❌ Database not found${NC}"
    echo -e "${YELLOW}   Run: ./setup.sh${NC}"
    ((ERRORS++))
fi
echo ""

# Check source files
echo -e "${BLUE}Checking source files...${NC}"
files=("web_app.py" "src/agent_client.py" "src/mcp_db_server.py" "src/sql_guard.py")
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo -e "${GREEN}  ✅ $file${NC}"
    else
        echo -e "${RED}  ❌ $file missing${NC}"
        ((ERRORS++))
    fi
done
echo ""

# Check shell scripts
echo -e "${BLUE}Checking shell scripts...${NC}"
scripts=("setup.sh" "start.sh" "stop.sh" "run_mcp_server.sh" "run_web_app.sh")
for script in "${scripts[@]}"; do
    if [ -f "$script" ]; then
        if [ -x "$script" ]; then
            echo -e "${GREEN}  ✅ $script (executable)${NC}"
        else
            echo -e "${YELLOW}  ⚠️  $script (not executable)${NC}"
            echo -e "${YELLOW}     Run: chmod +x $script${NC}"
            ((WARNINGS++))
        fi
    else
        echo -e "${RED}  ❌ $script missing${NC}"
        ((ERRORS++))
    fi
done
echo ""

# Summary
echo -e "${BLUE}=======================================================================${NC}"
if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}✅ Installation verification passed!${NC}"
    echo -e "${BLUE}=======================================================================${NC}"
    echo ""
    echo "You're ready to run the application:"
    echo "  ./start.sh"
    echo ""
elif [ $ERRORS -eq 0 ]; then
    echo -e "${YELLOW}⚠️  Installation verification completed with $WARNINGS warning(s)${NC}"
    echo -e "${BLUE}=======================================================================${NC}"
    echo ""
    echo "You can run the application, but please review the warnings above."
    echo ""
else
    echo -e "${RED}❌ Installation verification failed with $ERRORS error(s) and $WARNINGS warning(s)${NC}"
    echo -e "${BLUE}=======================================================================${NC}"
    echo ""
    echo "Please fix the errors above and run this script again."
    echo ""
    echo "Quick fix:"
    echo "  ./setup.sh"
    echo ""
    exit 1
fi
