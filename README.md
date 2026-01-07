# Database Analyst Agent 🤖💾

![Database Analyst Agent](image.png)

**An intelligent database analysis system powered by OpenAI and Model Context Protocol (MCP)**

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![MCP](https://img.shields.io/badge/MCP-Compatible-green.svg)](https://modelcontextprotocol.io)

Natural language database queries in English and Hebrew (עברית) with automatic SQL generation, self-correction, and a beautiful web interface.

---

## ✨ Features

- 🗣️ **Bilingual Support** - Ask questions in English or Hebrew
- 🤖 **OpenAI Powered** - Uses GPT-4o-mini for fast, accurate responses
- 🔒 **Read-Only Safety** - Multi-layer protection against data modification
- 🔄 **Self-Correction** - Automatically fixes SQL errors and retries
- 🌐 **Web Interface** - Beautiful chat UI with real-time connection status
- 📊 **Natural Language Results** - Responses formatted as conversational text
- 🛡️ **Secure** - Environment-based configuration with .env support

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- **OpenAI API key** - Generate one at: **https://platform.openai.com/api-keys**
  - Click "Create new secret key"
  - Copy the key immediately (it won't be shown again)
  - Format: `sk-proj-...` or `sk-...`
- Git (for cloning the repository)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/database-analyst-agent.git
cd database-analyst-agent

# Run the setup script (Linux/macOS/WSL only)
./setup.sh

# Edit .env and add your OpenAI API key
nano .env  # or use your preferred editor
# Set: OPENAI_API_KEY=sk-your-actual-key-here
# IMPORTANT: Remove any comments after the key!
```

### Running the Application

**Option 1: Quick Start with Scripts (Linux/macOS/WSL)**
```bash
./start.sh
# Opens web interface at http://localhost:5000
```

**Option 2: Manual Start with Scripts**
```bash
# Terminal 1 - Start MCP Server
./run_mcp_server.sh --http

# Terminal 2 - Start Web App
./run_web_app.sh
# Open http://localhost:5000 in your browser
```

**Option 3: Manual Start (Windows/All Platforms)**

**Step 1: Setup (First Time Only)**

**For Windows PowerShell:**
```powershell
cd database-analyst-agent

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Create data directory if it doesn't exist
New-Item -ItemType Directory -Path data -Force

# Create database
python -c "import sqlite3; sql = open('data/schema_and_data.sql', 'r').read(); con = sqlite3.connect('data/shop.db'); con.executescript(sql); con.commit(); con.close(); print('Database created successfully')"

# Copy .env.example to .env
Copy-Item .env.example .env

# Edit .env and add your OpenAI API key
notepad .env
```

**For Windows CMD (Command Prompt):**
```cmd
cd database-analyst-agent

rem Create virtual environment
python -m venv venv

rem Activate virtual environment
venv\Scripts\activate.bat

rem Upgrade pip
python -m pip install --upgrade pip

rem Install dependencies
pip install -r requirements.txt

rem Create data directory if it doesn't exist
if not exist data mkdir data

rem Create database
python -c "import sqlite3; sql = open('data/schema_and_data.sql', 'r').read(); con = sqlite3.connect('data/shop.db'); con.executescript(sql); con.commit(); con.close(); print('Database created successfully')"

rem Copy .env.example to .env
copy .env.example .env

rem Edit .env and add your OpenAI API key
notepad .env
```

**For Linux/macOS:**
```bash
cd database-analyst-agent

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Create data directory
mkdir -p data

# Create database
python3 -c "import sqlite3; sql = open('data/schema_and_data.sql', 'r').read(); con = sqlite3.connect('data/shop.db'); con.executescript(sql); con.commit(); con.close(); print('Database created successfully')"

# Copy .env.example to .env
cp .env.example .env

# Edit .env and add your OpenAI API key
nano .env
```

**🔑 How to Set Your OpenAI API Key:**

1. **Get your API key:**
   - Visit: https://platform.openai.com/api-keys
   - Click "Create new secret key"
   - Give it a name (e.g., "Database Analyst Agent")
   - Copy the key immediately (it won't be shown again!)

2. **Add the key to .env file:**
   - Open `.env` file in a text editor (notepad, nano, vim, etc.)
   - Find the line: `OPENAI_API_KEY=your-openai-api-key-here`
   - Replace `your-openai-api-key-here` with your actual key
   - **IMPORTANT:** Remove any comments (text starting with #) after the key!
   
   ✅ **Correct format:**
   ```
   OPENAI_API_KEY=sk-proj-abc123xyz...
   ```
   
   ❌ **Wrong format (will cause errors):**
   ```
   OPENAI_API_KEY=sk-proj-abc123xyz... #add your openai api key here
   ```

3. **Save the file** and close the editor

**Step 2: Start Services**

Open **two separate terminal windows**:

**Terminal 1 - MCP Server:**

*Windows PowerShell:*
```powershell
cd database-analyst-agent
.\venv\Scripts\Activate.ps1
python src/mcp_db_server.py
```

*Windows CMD:*
```cmd
cd database-analyst-agent
venv\Scripts\activate.bat
python src/mcp_db_server.py
```

*Linux/macOS:*
```bash
cd database-analyst-agent
source venv/bin/activate
python src/mcp_db_server.py
```

**Terminal 2 - Web Application:**

*Windows PowerShell:*
```powershell
cd database-analyst-agent
.\venv\Scripts\Activate.ps1
python web_app.py
```

*Windows CMD:*
```cmd
cd database-analyst-agent
venv\Scripts\activate.bat
python web_app.py
```

*Linux/macOS:*
```bash
cd database-analyst-agent
source venv/bin/activate
python web_app.py
```

**Step 3: Access the Application**
Open your browser and navigate to: **http://localhost:5000**

You should see:
- ✅ MCP Connected (green indicator)
- Ready to answer database questions in English or Hebrew

**Stop Services**
Press `Ctrl+C` in each terminal window to stop the services.

**Alternative stop methods:**

*Linux/macOS/WSL (using script):*
```bash
./stop.sh
```

*Windows PowerShell:*
```powershell
Get-Process python | Stop-Process -Force
```

*Windows CMD:*
```cmd
taskkill /F /IM python.exe
```

**Restart Services**
If you need to restart (e.g., after updating .env file):
1. Stop both services (Ctrl+C in both terminals)
2. Start them again following Step 2 above
3. Refresh your browser

---

## 📖 Usage Examples

### Web Interface

Ask questions in natural language:

**English:**
- "What was the best selling product in May?"
- "Show me all Electronics products"
- "How many orders were there in June?"

**Hebrew:**
- "מה המוצר הכי נמכר במאי?"
- "תראה לי את כל מוצרי האלקטרוניקה"
- "כמה הזמנות היו ביוני?"

### Command Line Interface

```bash
source venv/bin/activate
python src/agent_client.py --server src/mcp_db_server.py --db data/shop.db
```

---

## 🏗️ Architecture

```
┌─────────────────┐
│   Web Browser   │
│  (localhost:5000)│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Flask Web App │
│  (web_app.py)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│ Database Agent  │─────▶│   OpenAI     │
│ (agent_client.py)│      │  GPT-4o-mini │
└────────┬────────┘      └──────────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│   MCP Server    │─────▶│   SQLite DB  │
│(mcp_db_server.py)│      │  (shop.db)   │
└─────────────────┘      └──────────────┘
```

---

## 🗂️ Project Structure

```
database-analyst-agent/
├── setup.sh              # Setup script
├── start.sh              # Quick start (all services)
├── stop.sh               # Stop all services
├── run_mcp_server.sh     # Run MCP server
├── run_web_app.sh        # Run web interface
├── requirements.txt      # Python dependencies
├── .env.example          # Environment template
├── web_app.py            # Flask web application
├── src/
│   ├── agent_client.py   # Database agent (main AI)
│   ├── mcp_db_server.py  # MCP server
│   └── sql_guard.py      # SQL safety layer
├── data/
│   ├── schema_and_data.sql
│   └── shop.db           # Sample database
├── templates/
│   └── index.html        # Web UI
└── static/
    ├── style.css
    └── script.js
```

---
- ✅ תשובות ברורות ומנומקות בשפה טבעית

## 📦 התקנה | Installation

### דרישות מקדימות | Prerequisites
- Python 3.12+
- OpenAI API Key (או Ollama למודלים מקומיים)

### שלבי ההתקנה | Setup Steps

```bash
# 1. יצירת סביבה וירטואלית | Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. התקנת תלויות | Install dependencies
pip install -r requirements.txt

# 3. יצירת מסד הנתונים | Create the database
python3 -c "
import sqlite3
with open('data/schema_and_data.sql', 'r') as f:
    sql = f.read()
con = sqlite3.connect('data/shop.db')
con.executescript(sql)
con.commit()
con.close()
print('✅ Database created successfully')
"

# 4. הגדרת API Key | Set API Key
export OPENAI_API_KEY="your-api-key-here"
```

## 🚀 שימוש | Usage

### הרצת הסוכן | Running the Agent

```bash
# עם OpenAI (מומלץ) | With OpenAI (Recommended)
python src/agent_client.py \
  --server src/mcp_db_server.py \
  --db data/shop.db \
  --model gpt-4o-mini

# או עם API Key ישירות | Or with direct API key
python src/agent_client.py \
  --server src/mcp_db_server.py \
  --db data/shop.db \
  --model gpt-4o-mini \
  --api-key "your-key"
```

### דוגמאות לשאלות | Example Questions

```
You: מה המוצר הכי נמכר במאי?
Agent: המוצר הכי נמכר במאי הוא USB-C Charger עם 17 יחידות שנמכרו...

You: What are the total sales for each category?
Agent: Based on the data, here are the total sales by category...

You: תן לי רשימה של כל ההזמנות מיוני
Agent: הנה רשימת ההזמנות מחודש יוני...
```

## 🏗️ מבנה הפרויקט | Project Structure

```
Database_Analyst_Agent/
├── data/
│   ├── schema_and_data.sql    # SQL schema and sample data
│   └── shop.db                # SQLite database (created during setup)
├── src/
│   ├── mcp_db_server.py       # MCP Server - provides DB access
│   ├── agent_client.py        # AI Agent - natural language interface
│   └── sql_guard.py           # SQL Guard - read-only protection
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## 🛡️ אבטחה | Security

### מנגנון Read-Only רב-שכבתי | Multi-Layer Read-Only Protection

1. **SQL Guard** (`sql_guard.py`):
   - בדיקת regex לחסימת פעולות כתיבה
   - רשימה שחורה של פקודות אסורות (INSERT, UPDATE, DELETE, DROP, etc.)
   - התרה רק של SELECT, WITH, ו-PRAGMA בטוחים

2. **SQLite URI Mode**:
   ```python
   con = sqlite3.connect("file:path?mode=ro", uri=True)
   ```

3. **PRAGMA query_only**:
   ```python
   con.execute("PRAGMA query_only = ON;")
   ```

## 🧠 System Prompt

הסוכן משתמש ב-System Prompt מתקדם הכולל:

```python
SYSTEM_PROMPT = """You are The Database Analyst Agent.
You can converse in Hebrew and English...

Rules:
- The database is READ-ONLY
- First understand schema before answering
- If a SQL query fails, self-correct:
  - Diagnose the error
  - Query schema again if needed
  - Try an improved SQL
...
"""
```

## 🔧 Self-Correction Mechanism

הסוכן כולל מנגנון תיקון עצמי חכם:

1. **Schema Discovery**: בדיקת הסכמה לפני הרצת שאילתות
2. **Error Detection**: זיהוי שגיאות SQL אוטומטי
3. **Diagnosis**: ניתוח הסיבה לשגיאה (עמודה לא קיימת, תחביר שגוי, וכו')
4. **Retry with Fix**: ניסיון חוזר עם שאילתה מתוקנת
5. **Max Iterations**: עד 8 ניסיונות למניעת לולאות אינסופיות

## 📊 מסד הנתונים | Database Schema

```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT,
    price REAL NOT NULL
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

### נתוני דוגמה | Sample Data
- 5 מוצרים (Products)
- 12 הזמנות (Orders) מאפריל-יוני 2024
- קטגוריות: Electronics, Accessories

## 🧪 בדיקות | Testing

### בדיקת MCP Server

```bash
# ניתן לבדוק שהשרת עובד על ידי הרצתו ישירות
python src/mcp_db_server.py --stdio
```

### בדיקת SQL Guard

```python
from src.sql_guard import ensure_read_only

# ✅ Should pass
ensure_read_only("SELECT * FROM products")
ensure_read_only("WITH cte AS (...) SELECT ...")

# ❌ Should raise ValueError
ensure_read_only("DELETE FROM products")
ensure_read_only("UPDATE products SET price = 100")
ensure_read_only("DROP TABLE orders")
```

## 🎓 טיפים לשימוש | Usage Tips

1. **שאלות ברורות**: נסחו שאלות ברורות וספציפיות
2. **תמיכה רב-לשונית**: ניתן לשאול בעברית או באנגלית
3. **שאלות מורכבות**: הסוכן יכול לטפל בשאילתות מורכבות עם JOIN, GROUP BY, וכו'
4. **הבהרות**: אם השאלה לא ברורה, הסוכן ישאל שאלת הבהרה

## ⚙️ פרמטרים | Parameters

### agent_client.py

```
--server PATH       Path to MCP server script (required)
--db PATH          Path to SQLite database file (required)
--model NAME       OpenAI model name (default: gpt-4o-mini)
--api-key KEY      OpenAI API key (or use OPENAI_API_KEY env var)
```

## 🐛 פתרון בעיות | Troubleshooting

### שגיאת API Quota
אם אתם מקבלים שגיאת `insufficient_quota`:
- בדקו שיש לכם קרדיט ב-OpenAI account
- ודאו שה-API key תקף
- שקלו להשתמש במודל זול יותר (gpt-4o-mini)

### בעיות חיבור ל-MCP Server
- ודאו שהשרת רץ כראוי
- בדקו שנתיב השרת נכון
- הריצו את השרת ידנית לבדיקה

### שגיאות SQL
- הסוכן אמור לתקן אוטומטית
- אם לא, נסו לנסח את השאלה אחרת
- בדקו שהטבלאות והעמודות קיימות

## 📝 רישיון | License

MIT License - חופשי לשימוש ושינוי

## 🤝 תרומה | Contributing

נשמח לקבל Pull Requests ו-Issues!

---

**נוצר על ידי**: Database Analyst Agent Team  
**גרסה**: 1.0.0  
**תאריך**: דצמבר 2025
