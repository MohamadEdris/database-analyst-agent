# Installation Guide

## Quick Installation (Recommended)

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/database-analyst-agent.git
cd database-analyst-agent

# 2. Run setup
./setup.sh

# 3. Configure your API key
nano .env  # Edit OPENAI_API_KEY=sk-...

# 4. Start the application
./start.sh
```

That's it! Open http://localhost:5000 in your browser.

---

## Manual Installation

### 1. System Requirements

- **Operating System**: Linux, macOS, or Windows (WSL)
- **Python**: 3.8 or higher
- **Git**: For cloning the repository
- **OpenAI API Key**: [Get one here](https://platform.openai.com/api-keys)

### 2. Install Python Dependencies

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Setup Database

```bash
# Create data directory
mkdir -p data

# Initialize database
python3 << EOF
import sqlite3
with open('data/schema_and_data.sql', 'r') as f:
    sql = f.read()
con = sqlite3.connect('data/shop.db')
con.executescript(sql)
con.commit()
con.close()
