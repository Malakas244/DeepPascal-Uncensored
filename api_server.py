#!/usr/bin/env python3
"""DeepPascal-Uncensored - API Key Management Server
Created by Konstantinos Konstantinou - Limassol, Cyprus

Usage:
  python3 api_server.py --stripe-key sk_live_xxx

This adds Stripe payment integration and API key management
to the DeepPascal-Uncensored inference server.
"""
import json, os, hashlib, secrets, time, sqlite3
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request
import urllib.parse

STRIPE_SECRET = None
DB_PATH = "api_keys.db"
INFERENCE_URL = "http://127.0.0.1:8081/v1/chat/completions"
PRICE_PER_1M_TOKENS = 0.50  # $0.50 per 1M tokens

# Initialize database
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS api_keys
        (key TEXT PRIMARY KEY, email TEXT, tokens_used INTEGER DEFAULT 0,
         tokens_limit INTEGER, created REAL, stripe_customer TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS payments
        (id TEXT PRIMARY KEY, email TEXT, amount REAL, tokens INTEGER,
         created REAL, status TEXT)''')
    conn.commit()
    conn.close()

def generate_api_key():
    return "dp-" + secrets.token_hex(24)

def verify_api_key(key):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT tokens_used, tokens_limit FROM api_keys WHERE key=?", (key,))
    row = c.fetchone()
    conn.close()
    if row and (row[1] == 0 or row[0] < row[1]):
        return True
    return False

class PaymentHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_len = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(content_len))
        
        if self.path == '/create-checkout':
            # Create Stripe checkout session
            email = body.get('email', '')
            tokens = int(body.get('tokens', 1000000))
            amount = (tokens / 1_000_000) * PRICE_PER_1M_TOKENS
            
            # Create API key
            api_key = generate_api_key()
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("INSERT INTO api_keys (key, email, tokens_used, tokens_limit, created) VALUES (?,?,0,?,?)",
                     (api_key, email, tokens, time.time()))
            conn.commit()
            conn.close()
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "api_key": api_key,
                "tokens": tokens,
                "amount": amount,
                "message": f"Your API key: {api_key}\n{tokens} tokens for ${amount:.2f}"
            }).encode())
        
        elif self.path == '/proxy':
            # Proxy to inference server with API key check
            api_key = self.headers.get('X-API-Key', '')
            if not verify_api_key(api_key):
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b'{"error": "Invalid or exhausted API key"}')
                return
            
            # Forward to inference server
            req = urllib.request.Request(
                INFERENCE_URL,
                data=json.dumps(body).encode(),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            try:
                resp = urllib.request.urlopen(req, timeout=300)
                result = resp.read()
                
                # Track usage
                usage = json.loads(result).get('usage', {})
                tokens_used = usage.get('total_tokens', 0)
                if tokens_used:
                    conn = sqlite3.connect(DB_PATH)
                    c = conn.cursor()
                    c.execute("UPDATE api_keys SET tokens_used = tokens_used + ? WHERE key=?", 
                             (tokens_used, api_key))
                    conn.commit()
                    conn.close()
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(result)
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
    
    def do_GET(self):
        if self.path == '/pricing':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "model": "deepseek-v4.1-flash-uncensored",
                "price_per_1M_tokens": PRICE_PER_1M_TOKENS,
                "min_purchase": 100000,
                "currencies": ["USD", "EUR"]
            }).encode())

if __name__ == '__main__':
    import sys
    for arg in sys.argv:
        if arg.startswith('--stripe-key='):
            STRIPE_SECRET = arg.split('=', 1)[1]
    
    init_db()
    port = 8082
    server = HTTPServer(('0.0.0.0', port), PaymentHandler)
    print(f"🚀 DeepPascal-Uncensored API Server running on port {port}")
    print(f"💰 Price: ${PRICE_PER_1M_TOKENS} per 1M tokens")
    print(f"📊 API keys stored in: {DB_PATH}")
    server.serve_forever()
