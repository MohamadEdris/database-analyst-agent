#!/usr/bin/env python3
"""
Web Application for Database Analyst Agent
Beautiful chat interface to interact with MCP-powered AI agent
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

# Load environment variables
load_dotenv()

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))
from agent_client import DatabaseAgent

app = Flask(__name__)
CORS(app)

# Global event loop for async operations
main_loop = None

# Global agent instance and configuration
agent = None
agent_config = {
    "server": os.getenv("MCP_SERVER_URL", "http://localhost:9000/mcp"),
    "db": os.getenv("DATABASE_PATH", "data/shop.db"),
    "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    "provider": os.getenv("LLM_PROVIDER", "openai"),
    "openai_api_key": os.getenv("OPENAI_API_KEY"),
    "ollama_url": os.getenv("OLLAMA_URL", "http://localhost:11434"),
    "connected": False,
    "transport": os.getenv("MCP_TRANSPORT", "streamable-http")
}

# Store recent API calls for debugging
recent_calls = []

# Track if a query is currently being processed
query_in_progress = False


def get_or_create_loop():
    """Get or create the global event loop"""
    global main_loop
    if main_loop is None or main_loop.is_closed():
        main_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(main_loop)
    return main_loop


async def init_agent():
    """Initialize the MCP agent"""
    global agent
    if agent is None:
        try:
            agent = DatabaseAgent(
                model=agent_config["model"],
                ollama_base_url=agent_config.get("ollama_url"),
                openai_api_key=agent_config.get("openai_api_key"),
                provider=agent_config.get("provider", "openai")
            )
            # Connect via HTTP if URL starts with http, otherwise use stdio
            if agent_config["server"].startswith("http"):
                print(f"Connecting to MCP server via HTTP: {agent_config['server']}")
                await agent.connect_http_server(
                    agent_config["server"],
                    transport=agent_config.get("transport", "streamable-http")
                )
            else:
                print(f"Connecting to MCP server via stdio: {agent_config['server']}")
                await agent.connect_mcp_server(agent_config["server"])
            agent_config["connected"] = True
            print("✓ Successfully connected to MCP server")
        except Exception as e:
            print(f"✗ Failed to connect to MCP server: {e}")
            import traceback
            traceback.print_exc()
            agent = None
            agent_config["connected"] = False
            raise
    return agent


async def reconnect_agent(new_config):
    """Reconnect agent with new configuration"""
    global agent, agent_config
    
    # Close existing agent if any
    if agent is not None:
        try:
            print("Closing existing agent connection...")
            await agent.close()
        except Exception as e:
            print(f"Error closing agent: {e}")
        agent = None
    
    # Update configuration
    agent_config.update(new_config)
    agent_config["connected"] = False
    print(f"Updated config: {agent_config}")
    
    # Initialize new agent
    return await init_agent()


@app.route('/')
def index():
    """Serve the main chat interface"""
    return render_template('index.html')


async def check_connection():
    """Check if MCP connection is healthy"""
    global agent
    if agent is None:
        return False
    try:
        # Simple check - just verify session exists and is initialized
        if agent.session is None:
            return False
        return True
    except Exception as e:
        print(f"Connection check failed: {e}")
        return False


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages"""
    global recent_calls, query_in_progress
    try:
        data = request.json
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Mark query as in progress
        query_in_progress = True
        
        # Use persistent event loop
        loop = get_or_create_loop()
        
        # Check connection health and reconnect if needed
        is_connected = loop.run_until_complete(check_connection())
        if not is_connected:
            print("Connection lost, attempting to reconnect...")
            agent_instance = loop.run_until_complete(reconnect_agent(agent_config))
        else:
            # Initialize agent if needed
            agent_instance = loop.run_until_complete(init_agent())
        
        # Get response
        import time
        start_time = time.time()
        response = loop.run_until_complete(
            agent_instance.ask(user_message, db_path=agent_config["db"])
        )
        elapsed = time.time() - start_time
        
        # Log the call
        call_info = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'message': user_message,
            'response': response[:100] + '...' if len(response) > 100 else response,
            'elapsed': f"{elapsed:.2f}s"
        }
        recent_calls.insert(0, call_info)
        if len(recent_calls) > 20:  # Keep last 20 calls
            recent_calls.pop()
        
        # Mark query as complete
        query_in_progress = False
        
        return jsonify({
            'response': response,
            'success': True
        })
            
    except Exception as e:
        print(f"Error: {e}")
        query_in_progress = False  # Make sure to reset on error
        return jsonify({
            'error': str(e),
            'success': False
        }), 500


@app.route('/api/info', methods=['GET'])
def info():
    """Get information about the connected MCP"""
    return jsonify({
        'agent_name': 'Database Analyst Agent',
        'mcp_server': agent_config['server'],
        'database': agent_config['db'],
        'model': agent_config['model'],
        'capabilities': [
            'Query products and orders database',
            'Answer in Hebrew and English',
            'Generate SQL queries automatically',
            'Self-correction on errors',
            'Read-only database access'
        ],
        'example_questions': [
            'What was the best selling product in May?',
            'How many products are in each category?',
            'Show me all Electronics products',
            'מה המוצר הכי נמכר במאי?',
            'כמה הזמנות היו ביוני?'
        ]
    })


@app.route('/api/status', methods=['GET'])
def status():
    """Check if agent is ready"""
    global query_in_progress
    
    # If a query is in progress, return the current connected state without checking
    # This prevents status checks from interfering with ongoing queries
    if query_in_progress:
        return jsonify({
            'status': 'ready' if agent_config.get('connected', False) else 'disconnected',
            'mcp_connected': agent_config.get('connected', False),
            'server': agent_config.get('server', ''),
            'database': agent_config.get('db', ''),
            'model': agent_config.get('model', ''),
            'query_in_progress': True
        })
    
    # Quick check without creating new event loop if agent is None
    if agent is None:
        return jsonify({
            'status': 'disconnected',
            'mcp_connected': False,
            'server': agent_config.get('server', ''),
            'database': agent_config.get('db', ''),
            'model': agent_config.get('model', ''),
            'query_in_progress': False
        })
    
    loop = get_or_create_loop()
    
    try:
        # Set overall timeout for the entire status check
        is_healthy = loop.run_until_complete(
            asyncio.wait_for(check_connection(), timeout=2.0)
        )
        
        # Update connected status based on health check
        if agent and not is_healthy:
            agent_config['connected'] = False
        else:
            agent_config['connected'] = is_healthy
        
        return jsonify({
            'status': 'ready' if is_healthy else 'disconnected',
            'mcp_connected': is_healthy,
            'server': agent_config.get('server', ''),
            'database': agent_config.get('db', ''),
            'model': agent_config.get('model', ''),
            'query_in_progress': False
        })
    except asyncio.TimeoutError:
        print("Status check timed out")
        # Don't change connected status on timeout if agent exists
        return jsonify({
            'status': 'ready' if agent_config.get('connected', False) else 'error',
            'mcp_connected': agent_config.get('connected', False),
            'server': agent_config.get('server', ''),
            'database': agent_config.get('db', ''),
            'model': agent_config.get('model', ''),
            'query_in_progress': False
        })
    except Exception as e:
        print(f"Status check error: {e}")
        # Don't change connected status on exception if agent exists
        return jsonify({
            'status': 'error',
            'mcp_connected': agent_config.get('connected', False),
            'server': agent_config.get('server', ''),
            'database': agent_config.get('db', ''),
            'model': agent_config.get('model', ''),
            'query_in_progress': False,
            'error': str(e)
        })


@app.route('/api/calls', methods=['GET'])
def get_recent_calls():
    """Get recent MCP API calls"""
    return jsonify({
        'calls': recent_calls,
        'total': len(recent_calls)
    })


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get current MCP configuration"""
    return jsonify({
        'server': agent_config['server'],
        'db': agent_config['db'],
        'model': agent_config['model'],
        'ollama_url': agent_config['ollama_url'],
        'transport': agent_config.get('transport', 'streamable-http'),
        'connected': agent_config.get('connected', False)
    })


@app.route('/api/config', methods=['POST'])
def update_config():
    """Update MCP configuration and reconnect"""
    try:
        data = request.json
        
        new_config = {
            'server': data.get('server', agent_config['server']),
            'db': data.get('db', agent_config['db']),
            'model': data.get('model', agent_config['model']),
            'ollama_url': data.get('ollama_url', agent_config['ollama_url']),
            'transport': data.get('transport', agent_config.get('transport', 'streamable-http'))
        }
        
        # Reconnect with new configuration
        loop = get_or_create_loop()
        
        loop.run_until_complete(reconnect_agent(new_config))
        return jsonify({
            'success': True,
            'message': 'Successfully connected to MCP server',
            'config': new_config
        })
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    print("🚀 Starting Database Analyst Agent Web App...")
    print("📊 MCP Server:", agent_config['server'])
    print("🗄️  Database:", agent_config['db'])
    print("🤖 Model:", agent_config['model'])
    print("🔑 API Key:", "***" + agent_config['openai_api_key'][-4:] if agent_config.get('openai_api_key') else "Not set")
    
    host = os.getenv("WEB_APP_HOST", "0.0.0.0")
    port = int(os.getenv("WEB_APP_PORT", "5000"))
    debug = os.getenv("WEB_APP_DEBUG", "True").lower() == "true"
    
    print(f"\n🌐 Open your browser to: http://localhost:{port}")
    print("=" * 60)
    
    app.run(host=host, port=port, debug=debug)
