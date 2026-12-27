#!/usr/bin/env python3
"""DeepPascal-Uncensored - API Key Management & Payment Server
Created by Konstantinos Konstantinou - Limassol, Cyprus

Usage:
  cp .env.example .env   # Fill in your Stripe/PayPal keys
  python3 api_server.py  # Start the payment server

Endpoints:
  GET  /pricing          - Pricing info
  POST /create-checkout  - Create Stripe checkout session
  POST /confirm-payment  - Confirm payment and get API key
  POST /proxy            - Proxy to inference (X-API-Key header)
"""
import json, secrets, time, sqlite3, os
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request

# Load from .env file
def load_env():
    env = {}
    try:
        for line in open(".env"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    except FileNotFoundError:
        pass
    # Override with OS env vars
    for k in ["STRIPE_SECRET_KEY", "STRIPE_PUBLISHABLE_KEY", "PAYPAL_CLIENT_ID",
              "PAYPAL_SECRET", "INFERENCE_URL", "PRICE_PER_1M_TOKENS", "PORT"]:
        if k in os.environ:
            env[k] = os.environ[k]
    return env

env = load_env()
STRIPE_SECRET_KEY = env.get("STRIPE_SECRET_KEY", "")
STRIPE_PUBLISHABLE_KEY = env.get("STRIPE_PUBLISHABLE_KEY", "")
PAYPAL_CLIENT_ID = env.get("PAYPAL_CLIENT_ID", "")
PAYPAL_SECRET = env.get("PAYPAL_SECRET", "")
INFERENCE_URL = env.get("INFERENCE_URL", "http://127.0.0.1:8081/v1/chat/completions")
PRICE_PER_1M_TOKENS = float(env.get("PRICE_PER_1M_TOKENS", "0.50"))
PORT = int(env.get("PORT", "8082"))
DB_PATH = "api_keys.db"

try:
    import stripe
    stripe.api_key = STRIPE_SECRET_KEY
    HAS_STRIPE = bool(STRIPE_SECRET_KEY)
except ImportError:
    HAS_STRIPE = False

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS api_keys
        (key TEXT PRIMARY KEY, email TEXT, tokens_bought INTEGER DEFAULT 0,
         tokens_used INTEGER DEFAULT 0, created REAL, stripe_pi TEXT)""")
    conn.commit()
    conn.close()

def generate_api_key():
    return "dp-" + secrets.token_hex(24)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps({
            "name": "DeepPascal-Uncensored API Server",
            "creator": "Konstantinos Konstantinou",
            "location": "Limassol, Cyprus",
            "price_per_1M_tokens": PRICE_PER_1M_TOKENS,
            "stripe_configured": HAS_STRIPE,
            "endpoints": {
                "/pricing": "GET",
                "/create-checkout": "POST",
                "/confirm-payment": "POST",
                "/proxy": "POST (X-API-Key)"
            }
        }).encode())
    
    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(content_len))
        
        if self.path == "/create-checkout" and HAS_STRIPE:
            email = body.get("email", "")
            tokens = int(body.get("tokens", 1000000))
            amount_cents = max(int((tokens / 1_000_000) * PRICE_PER_1M_TOKENS * 100), 50)
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[{"price_data": {"currency": "usd",
                    "product_data": {"name": f"{tokens:,} tokens - DeepPascal-Uncensored"},
                    "unit_amount": amount_cents}, "quantity": 1}],
                mode="payment",
                success_url=f"http://localhost:{PORT}/success?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"http://localhost:{PORT}/",
                customer_email=email, metadata={"tokens": str(tokens)})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"checkout_url": session.url}).encode())
        
        elif self.path == "/confirm-payment" and HAS_STRIPE:
            session_id = body.get("session_id", "")
            session = stripe.checkout.Session.retrieve(session_id)
            if session.payment_status == "paid":
                api_key = generate_api_key()
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute("INSERT INTO api_keys (key, email, tokens_bought, created, stripe_pi) VALUES (?,?,?,?,?)",
                         (api_key, session.customer_email or "unknown", int(session.metadata.tokens), time.time(), session.payment_intent))
                conn.commit()
                conn.close()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"api_key": api_key, "tokens": int(session.metadata.tokens)}).encode())
            else:
                self.send_response(402)
                self.end_headers()
                self.wfile.write(b'{"error": "Payment not completed"}')
        
        elif self.path == "/proxy":
            api_key = self.headers.get("X-API-Key", "")
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT tokens_bought, tokens_used FROM api_keys WHERE key=?", (api_key,))
            row = c.fetchone()
            conn.close()
            if not row:
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b'{"error": "Invalid API key"}')
                return
            if row[1] >= row[0]:
                self.send_response(402)
                self.end_headers()
                self.wfile.write(b'{"error": "API key exhausted"}')
                return
            req = urllib.request.Request(INFERENCE_URL,
                data=json.dumps(body).encode(),
                headers={"Content-Type": "application/json"}, method="POST")
            resp = urllib.request.urlopen(req, timeout=300)
            result = resp.read()
            usage = json.loads(result).get("usage", {})
            tokens_used = usage.get("total_tokens", 0)
            if tokens_used:
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute("UPDATE api_keys SET tokens_used = tokens_used + ? WHERE key=?", (tokens_used, api_key))
                conn.commit()
                conn.close()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(result)
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Invalid endpoint"}).encode())

if __name__ == "__main__":
    init_db()
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"🚀 DeepPascal-Uncensored Payment Server")
    print(f"   Port: {PORT}")
    print(f"   Price: ${PRICE_PER_1M_TOKENS}/1M tokens")
    print(f"   Stripe: {'✅' if HAS_STRIPE else '❌'} (set STRIPE_SECRET_KEY in .env)")
    print(f"   API Keys DB: {DB_PATH}")
    print(f"   Created by Konstantinos Konstantinou - Limassol, Cyprus 🇨🇾")
    server.serve_forever()
