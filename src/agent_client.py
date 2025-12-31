from __future__ import annotations

import argparse
import asyncio
import json
import re
from contextlib import AsyncExitStack
from typing import Any, Optional

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client
from openai import AsyncOpenAI


SYSTEM_PROMPT = """You are a Database Analyst Agent for a SQLite database.
You can answer questions in Hebrew and English.

Database Schema:
- products: id, name, category, price
- orders: id, product_id, quantity, order_date

Your task:
1. Understand the user's question (Hebrew or English)
2. Generate a read-only SQL query to answer it
3. Return ONLY the SQL query, nothing else

Rules:
- Use ONLY SELECT statements
- Never use INSERT, UPDATE, DELETE, DROP, CREATE, ALTER
- Use JOIN when needed to combine tables
- For date filtering use: WHERE order_date LIKE '2024-05%' (for May)
- Return ONLY the SQL query - no explanations, no markdown, no code blocks
- Hebrew "אלקטרוניקה" = Electronics category
- Hebrew "ספרים" = Books category

Examples:
Question: "מה המוצר הכי נמכר במאי?"
Response: SELECT p.name, SUM(o.quantity) as total FROM orders o JOIN products p ON o.product_id = p.id WHERE o.order_date LIKE '2024-05%' GROUP BY p.id, p.name ORDER BY total DESC LIMIT 1

Question: "תראה לי את כל מוצרי האלקטרוניקה"
Response: SELECT * FROM products WHERE category='Electronics'

Question: "Show me all Electronics products"
Response: SELECT * FROM products WHERE category='Electronics'

Question: "What are the total sales by category?"
Response: SELECT p.category, COUNT(*) as orders, SUM(o.quantity) as units FROM orders o JOIN products p ON o.product_id = p.id GROUP BY p.category
"""


class DatabaseAgent:
    def __init__(self, model: str, ollama_base_url: str = None, openai_api_key: str = None, provider: str = "openai"):
        self.model = model
        self.provider = provider  # "openai" or "ollama"
        self.ollama_base_url = ollama_base_url.rstrip("/") if ollama_base_url else "http://localhost:11434"
        self.openai_client = AsyncOpenAI(api_key=openai_api_key) if openai_api_key else None
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def connect_mcp_server(self, server_script_path: str) -> None:
        """Connect via stdio (for local script path)"""
        server_params = StdioServerParameters(command="python", args=[server_script_path], env=None)
        stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        stdio, write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(ClientSession(stdio, write))
        await self.session.initialize()
    
    async def connect_http_server(self, url: str, transport: str = "streamable-http", max_retries: int = 3) -> None:
        """Connect via HTTP (SSE or Streamable HTTP) with retry logic
        
        Args:
            url: HTTP endpoint URL (e.g., http://localhost:9000/mcp)
            transport: Either 'sse' or 'streamable-http'
            max_retries: Maximum number of connection attempts
        """
        last_error = None
        
        for attempt in range(max_retries):
            try:
                if transport == "sse":
                    sse_transport = await self.exit_stack.enter_async_context(sse_client(url))
                    read, write = sse_transport
                else:  # streamable-http
                    http_transport = await self.exit_stack.enter_async_context(streamable_http_client(url))
                    # streamable_http_client returns (read, write, get_session_id_callback)
                    read, write, _ = http_transport
                
                self.session = await self.exit_stack.enter_async_context(ClientSession(read, write))
                await self.session.initialize()
                
                # Connection successful
                if attempt > 0:
                    print(f"✓ Connected to MCP server after {attempt + 1} attempts")
                return
                
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2  # Exponential backoff: 2s, 4s, 6s
                    print(f"Connection attempt {attempt + 1} failed, retrying in {wait_time}s... ({e})")
                    await asyncio.sleep(wait_time)
                else:
                    print(f"Failed to connect after {max_retries} attempts")
                    
        # All retries failed, raise the last error
        raise last_error if last_error else Exception("Failed to connect to MCP server")

    async def close(self) -> None:
        await self.exit_stack.aclose()

    async def _generate_sql(self, prompt: str) -> str:
        """Generate SQL using either OpenAI or Ollama"""
        if self.provider == "openai" and self.openai_client:
            # Use OpenAI
            response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=150
            )
            return response.choices[0].message.content.strip()
        else:
            # Use Ollama
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "system": SYSTEM_PROMPT,
                "options": {
                    "num_predict": 150,
                    "temperature": 0.3
                }
            }
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(f"{self.ollama_base_url}/api/generate", json=payload)
                r.raise_for_status()
                result = r.json()
                return result.get("response", "").strip()
    
    def _extract_sql(self, text: str) -> str:
        """Extract SQL from model response"""
        # Remove markdown code blocks if present
        text = re.sub(r'```sql\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # Clean up
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Find the SELECT statement
        for i, line in enumerate(lines):
            if line.upper().startswith('SELECT') or line.upper().startswith('WITH'):
                return ' '.join(lines[i:])
        
        # If no SELECT found, return the whole thing
        return ' '.join(lines)
    
    def _create_correction_prompt(self, original_question: str, failed_query: str, error: str, is_hebrew: bool) -> str:
        """Create a detailed prompt for SQL correction based on error analysis"""
        
        # Analyze common SQL errors and provide specific guidance
        error_lower = error.lower()
        correction_hints = []
        
        if "no such table" in error_lower or "no such column" in error_lower:
            correction_hints.append("The table or column name might be incorrect. Check the schema.")
        
        if "ambiguous" in error_lower:
            correction_hints.append("Add table aliases to column names (e.g., p.name instead of name).")
        
        if "syntax error" in error_lower:
            correction_hints.append("Check SQL syntax - missing commas, parentheses, or keywords.")
        
        if "group by" in error_lower:
            correction_hints.append("All non-aggregated columns must be in GROUP BY clause.")
        
        if "datatype" in error_lower or "type" in error_lower:
            correction_hints.append("Check data types - use CAST() if needed.")
        
        hints_text = " ".join(correction_hints) if correction_hints else "Review the error carefully."
        
        if is_hebrew:
            return f"""השאילתה הקודמת נכשלה. תקן אותה.

שאלה מקורית: {original_question}

שאילתה שנכשלה: 
{failed_query}

שגיאה:
{error}

הנחיות לתיקון:
{hints_text}

סכמת מסד הנתונים:
- products: id, name, category, price
- orders: id, product_id, quantity, order_date

צור שאילתת SQL מתוקנת שעונה על השאלה המקורית. החזר רק את שאילתת ה-SQL."""
        else:
            return f"""The previous query failed. Please correct it.

Original question: {original_question}

Failed query: 
{failed_query}

Error:
{error}

Correction guidelines:
{hints_text}

Database schema:
- products: id, name, category, price
- orders: id, product_id, quantity, order_date

Generate a corrected SQL query that answers the original question. Return ONLY the SQL query."""
    
    async def _format_results_human(self, user_question: str, data: dict, is_hebrew: bool) -> str:
        """Format query results as natural, human-like language using LLM"""
        if not data.get("ok"):
            error_msg = data.get('error', 'Unknown error')
            return f"❌ שגיאה: {error_msg}" if is_hebrew else f"❌ Error: {error_msg}"
        
        rows = data.get("rows", [])
        if not rows:
            return "לא נמצאו תוצאות." if is_hebrew else "No results found."
        
        # Prepare data summary for LLM
        data_summary = json.dumps(rows, ensure_ascii=False, indent=2)
        
        # Create prompt for natural language formatting
        if is_hebrew:
            prompt = f"""אתה עוזר מועיל שעונה על שאלות על מסד נתונים.

שאלת המשתמש: {user_question}

נתונים מהמסד נתונים:
{data_summary}

תן תשובה טבעית, קצרה וידידותית בעברית. השתמש באמוג'י רלוונטי. אל תציין שזה מסד נתונים או SQL.
אם יש רשימה של פריטים - הצג אותם בצורה מסודרת עם מספרים.
אם זה מספר או תוצאה אחת - ענה במשפט טבעי."""
        else:
            prompt = f"""You are a helpful assistant answering questions about a database.

User's question: {user_question}

Data from database:
{data_summary}

Give a natural, concise, and friendly answer in English. Use relevant emoji. Don't mention it's a database or SQL.
If there's a list of items - display them in an organized way with numbers.
If it's a single number or result - answer in a natural sentence."""
        
        # Use LLM to generate natural response
        if self.provider == "openai" and self.openai_client:
            response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a friendly database assistant that converts data into natural, conversational responses."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            return response.choices[0].message.content.strip()
        else:
            # Fallback to simple formatting if not using OpenAI
            return self._format_results_simple(rows, is_hebrew)
    
    def _format_results_simple(self, rows: list, is_hebrew: bool) -> str:
        """Simple fallback formatting"""
        if len(rows) == 1 and len(rows[0]) <= 3:
            row = rows[0]
            result = []
            for key, value in row.items():
                result.append(f"{key}: {value}")
            return "\n".join(result)
        else:
            if len(rows) <= 10:
                result = []
                for i, row in enumerate(rows, 1):
                    values = [f"{k}={v}" for k, v in row.items()]
                    result.append(f"{i}. {', '.join(values)}")
                return "\n".join(result)
            else:
                prefix = f"נמצאו {len(rows)} תוצאות (מציג 10 ראשונים):" if is_hebrew else f"Found {len(rows)} results (showing first 10):"
                result = [prefix]
                for i, row in enumerate(rows[:10], 1):
                    values = [f"{k}={v}" for k, v in row.items()]
                    result.append(f"{i}. {', '.join(values)}")
                return "\n".join(result)

    async def ask(self, user_text: str, db_path: str, max_retries: int = 2) -> str:
        if not self.session:
            raise RuntimeError("MCP session is not initialized")
        
        # Detect if Hebrew
        is_hebrew = any('\u0590' <= c <= '\u05FF' for c in user_text)
        
        # Handle greetings and general questions (not database queries)
        user_lower = user_text.lower().strip()
        
        # Greetings
        if user_lower in ['hi', 'hello', 'hey', 'שלום', 'היי', 'הי', 'בוקר טוב', 'ערב טוב']:
            if is_hebrew:
                return "שלום! 👋\nאני Database Analyst Agent.\nאני יכול לעזור לך עם שאלות על מסד הנתונים של המוצרים וההזמנות.\n\nלדוגמה, תוכל לשאול:\n• מה המוצר הכי נמכר במאי?\n• כמה מוצרים יש בכל קטגוריה?\n• תראה לי את כל מוצרי האלקטרוניקה"
            else:
                return "Hello! 👋\nI'm the Database Analyst Agent.\nI can help you with questions about the products and orders database.\n\nFor example, you can ask:\n• What was the best selling product in May?\n• How many products are in each category?\n• Show me all Electronics products"
        
        # List available tools from MCP server
        if any(word in user_lower for word in ['tools', 'list tools', 'what tools', 'which tools', 'available tools', 'כלים', 'רשימת כלים']):
            try:
                tools_result = await self.session.list_tools()
                if tools_result.tools:
                    tools_info = "🔧 **Available MCP Tools:**\n\n"
                    for tool in tools_result.tools:
                        tools_info += f"**{tool.name}**\n"
                        if tool.description:
                            tools_info += f"  {tool.description}\n"
                        if hasattr(tool, 'inputSchema') and tool.inputSchema:
                            schema = tool.inputSchema
                            if 'properties' in schema:
                                tools_info += f"  Parameters: {', '.join(schema['properties'].keys())}\n"
                        tools_info += "\n"
                    return tools_info
                else:
                    return "No tools available from MCP server."
            except Exception as e:
                print(f"Error listing tools: {e}")
                return f"Error retrieving tools: {e}"
        
        # What can you do / capabilities
        if any(word in user_lower for word in ['what can you', 'what do you do', 'capabilities', 'help', 'מה אתה', 'מה את', 'עזרה', 'יכולות']):
            if is_hebrew:
                return "🎯 אני Database Analyst Agent - סוכן ניתוח מסדי נתונים.\n\nאני יכול לענות על שאלות בשפה טבעית על מסד הנתונים:\n\n📊 **הטבלאות שלנו:**\n• products (מוצרים): id, name, category, price\n• orders (הזמנות): id, product_id, quantity, order_date\n\n💡 **דוגמאות לשאלות:**\n• מה המוצר הכי נמכר במאי?\n• כמה הזמנות היו ביוני?\n• תראה לי את המוצרים לפי קטגוריה\n• מה המחיר הממוצע של מוצרי אלקטרוניקה?\n• כמה יחידות נמכרו מכל מוצר?\n\nפשוט שאל אותי כל שאלה על המוצרים או ההזמנות! 😊"
            else:
                return "🎯 I'm the Database Analyst Agent - a database analysis assistant.\n\nI can answer natural language questions about the database:\n\n📊 **Our Tables:**\n• products: id, name, category, price\n• orders: id, product_id, quantity, order_date\n\n💡 **Example Questions:**\n• What was the best selling product in May?\n• How many orders were there in June?\n• Show me products by category\n• What's the average price of Electronics products?\n• How many units were sold of each product?\n\nJust ask me any question about products or orders! 😊"
        
        # Check if question is database-related
        db_keywords = [
            'product', 'products', 'order', 'orders', 'sale', 'sales', 'sold', 'selling',
            'price', 'cost', 'quantity', 'category', 'electronics', 'books', 'name',
            'total', 'count', 'how many', 'show', 'list', 'get', 'find', 'search',
            'best', 'top', 'most', 'least', 'average', 'sum', 'total',
            'may', 'june', 'july', 'date', 'when', 'table', 'tables',
            # Hebrew keywords - expanded
            'מוצר', 'מוצרים', 'הזמנ', 'הזמנה', 'הזמנות', 'מכיר', 'מכירה', 'מכירות',
            'מחיר', 'כמה', 'מה', 'תראה', 'הראה', 'הצג', 'תן', 'רשימה',
            'קטגוריה', 'קטגוריות', 'אלקטרוניקה', 'ספרים', 'סה"כ', 'ממוצע',
            'כל', 'את', 'של', 'מוצרי', 'מוצרים', 'איזה', 'איפה',
            'כמות', 'יחידות', 'נמכר', 'נמכרו', 'מאי', 'יוני', 'יולי'
        ]
        
        is_db_question = any(keyword in user_lower for keyword in db_keywords)
        
        if not is_db_question:
            if is_hebrew:
                return "😊 סליחה, אני יכול לעזור רק בשאלות הקשורות למסד הנתונים.\n\nאני מתמחה בניתוח נתוני המוצרים וההזמנות.\n\n💡 **נסה לשאול:**\n• מה המוצר הכי נמכר?\n• כמה הזמנות היו בחודש מאי?\n• תראה לי את כל המוצרים\n• מה המחיר הממוצע?"
            else:
                return "😊 Sorry, I can only help with questions related to the database.\n\nI specialize in analyzing products and orders data.\n\n💡 **Try asking:**\n• What was the best selling product?\n• How many orders were there in May?\n• Show me all products\n• What's the average price?"
        
        # Database question - proceed with SQL generation
        for attempt in range(max_retries):
            try:
                # Generate SQL using configured provider
                print(f"🤔 Generating SQL query (attempt {attempt + 1})...")
                sql_response = await self._generate_sql(user_text)
                sql_query = self._extract_sql(sql_response)
                
                print(f"📝 SQL: {sql_query[:100]}...")
                
                # Execute query using MCP server
                print(f"📡 Calling MCP server tool 'run_sql_query'...")
                try:
                    result = await asyncio.wait_for(
                        self.session.call_tool("run_sql_query", {
                            "db_path": db_path,
                            "query": sql_query
                        }),
                        timeout=30.0  # 30 second timeout
                    )
                    print(f"📥 MCP response received: {type(result)}")
                except asyncio.TimeoutError:
                    print(f"⏱️ MCP tool call timed out after 30 seconds")
                    raise Exception("MCP server timeout")
                
                # Extract data from MCP response
                if result.content and len(result.content) > 0:
                    print(f"📋 Response content length: {len(result.content)}")
                    data = json.loads(result.content[0].text)
                else:
                    print("⚠️ No content in MCP response")
                    data = {"ok": False, "error": "No response from MCP server"}
                
                if data.get("ok"):
                    print(f"✅ Query successful: {data.get('row_count', 0)} rows")
                    # Use natural language formatting with LLM
                    return await self._format_results_human(user_text, data, is_hebrew)
                else:
                    error = data.get("error", "Unknown error")
                    print(f"❌ Query failed: {error}")
                    
                    if attempt < max_retries - 1:
                        # 🔧 Self-Correction: Analyze error and generate corrected query
                        print(f"🔄 Attempting self-correction (attempt {attempt + 2}/{max_retries})...")
                        
                        # Create detailed correction prompt
                        correction_prompt = self._create_correction_prompt(
                            user_text, sql_query, error, is_hebrew
                        )
                        user_text = correction_prompt
                    else:
                        if is_hebrew:
                            return f"❌ לא הצלחתי ליצור שאילתה תקינה.\n\n🔍 **שגיאה:** {error}\n\n💡 **הצעה:** נסה לנסח את השאלה בצורה אחרת או בדוק שהנתונים קיימים במסד הנתונים."
                        else:
                            return f"❌ Could not generate a working SQL query.\n\n🔍 **Error:** {error}\n\n💡 **Suggestion:** Try rephrasing your question or check if the data exists in the database."
                        
            except Exception as e:
                print(f"❌ Error type: {type(e).__name__}")
                print(f"❌ Error message: {str(e)}")
                print(f"❌ Error repr: {repr(e)}")
                if attempt < max_retries - 1:
                    print(f"🔄 Retrying after exception (attempt {attempt + 2}/{max_retries})...")
                    continue
                else:
                    if is_hebrew:
                        return f"❌ שגיאה טכנית: {type(e).__name__}\n\n📝 {str(e)}\n\n💡 אנא נסה שוב או פנה לתמיכה."
                    else:
                        return f"❌ Technical error: {type(e).__name__}\n\n📝 {str(e)}\n\n💡 Please try again or contact support."
        
        return "❌ Failed to answer the question."


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", required=True, help="Path to MCP server script, e.g. src/mcp_db_server.py")
    parser.add_argument("--db", required=True, help="Path to SQLite db file, e.g. data/shop.db")
    parser.add_argument("--model", default="qwen2.5:3b", help="Ollama model name (e.g. qwen2.5:3b, qwen2.5:7b, llama3)")
    parser.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama base URL")
    args = parser.parse_args()

    agent = DatabaseAgent(model=args.model, ollama_base_url=args.ollama_url)
    try:
        await agent.connect_mcp_server(args.server)
        print("✅ Agent is ready. Type 'quit' to exit.")
        while True:
            q = input("\nYou: ").strip()
            if q.lower() in ("quit", "exit"):
                break
            answer = await agent.ask(q, db_path=args.db)
            print(f"\nAgent: {answer}")
    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
