from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import sqlite3
import secrets
import bcrypt
import json
import uuid
import time

from blockchain import Blockchain
from crypto_utils import aes_decrypt, sign_data, generate_keys

app = Flask(__name__)
CORS(app)

app.secret_key = "quantum_secure_app_key_2026"
quantum_chain = Blockchain()
INITIAL_BALANCE = 100

def get_conn():
    return sqlite3.connect("users.db", timeout=10)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT,
                wallet TEXT,
                public_key TEXT,
                private_key TEXT,
                balance INTEGER NOT NULL DEFAULT 100
            )
            """
        )
        cols = {row[1] for row in c.execute("PRAGMA table_info(users)")}
        if "balance" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN balance INTEGER NOT NULL DEFAULT 100")

        c.execute(
            """
            CREATE TABLE IF NOT EXISTS pending_transactions (
                id TEXT PRIMARY KEY,
                sender TEXT NOT NULL,
                receiver TEXT NOT NULL,
                amount INTEGER NOT NULL,
                detail TEXT,
                signature TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    except Exception as e:
        print(f"DB Init Error: {e}")
    finally:
        conn.close()

init_db()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/signup")
def signup():
    return render_template("signup.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/signup_blockchain", methods=["POST"])
def signup_blockchain():
    try:
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            return jsonify({"status": "error", "message": "Missing fields"})

        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        wallet = "WALLET_" + secrets.token_hex(8)
        public_key, private_key = generate_keys()

        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute(
                """
                INSERT INTO users (username, password, wallet, public_key, private_key, balance)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (username, hashed_password, wallet, public_key, private_key, INITIAL_BALANCE),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({"status": "error", "message": "Username exists"})
        finally:
            conn.close()

        return jsonify({
            "status": "success",
            "username": username,
            "wallet": wallet,
            "public_key": public_key,
            "initial_balance": INITIAL_BALANCE,
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/auth", methods=["POST"])
def authenticate():
    try:
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username=?", (username,))
        row = c.fetchone()
        conn.close()

        if not row:
            return jsonify({"status": "error", "message": "Invalid credentials"})

        if bcrypt.checkpw(password.encode("utf-8"), row[0]):
            session["username"] = username
            return jsonify({"status": "success"})

        return jsonify({"status": "error", "message": "Invalid credentials"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return render_template("login.html")

    username = session["username"]
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT wallet, balance FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()

    if not row:
        session.clear()
        return render_template("login.html")

    return render_template(
        "dashboard.html",
        username=username,
        wallet=row[0],
        balance=row[1],
        blocks=len(quantum_chain.chain),
    )

@app.route("/wallet")
def wallet():
    if "username" not in session:
        return redirect(url_for("login"))

    username = session["username"]
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT balance, public_key FROM users WHERE username=?", (username,))
    row = c.fetchone()
    
    # Grab Pending Transactions to display immediately!
    c.execute("SELECT receiver, amount, timestamp FROM pending_transactions WHERE sender=?", (username,))
    pending_sent = c.fetchall()
    
    c.execute("SELECT sender, amount, timestamp FROM pending_transactions WHERE receiver=?", (username,))
    pending_recv = c.fetchall()
    
    conn.close()

    if not row:
        session.clear()
        return redirect(url_for("login"))

    history = []
    
    # 1. Add Pending transactions to the history first
    for p in pending_sent:
        history.append({
            "type": "Sending to (Pending)",
            "other_party": p[0],
            "amount": p[1],
            "block_index": "Mempool",
            "timestamp": p[2],
            "is_receiver": False
        })
        
    for p in pending_recv:
        history.append({
            "type": "Receiving from (Pending)",
            "other_party": p[0],
            "amount": p[1],
            "block_index": "Mempool",
            "timestamp": p[2],
            "is_receiver": True
        })

    # 2. Add Mined transactions to the history
    for block in reversed(quantum_chain.chain):
        if block.index == 0:
            continue
        try:
            raw = aes_decrypt(block.encrypted_data)
            data = json.loads(raw)
            
            txs = data.get("transactions", []) if isinstance(data, dict) and "transactions" in data else ([data] if isinstance(data, list) else [data])
            
            for tx in txs:
                if tx.get("receiver") == username or tx.get("sender") == username:
                    if tx.get("sender") == "COINBASE":
                        history.append({
                            "type": "Mining Reward",
                            "other_party": "Network",
                            "amount": tx.get("amount"),
                            "block_index": block.index,
                            "timestamp": tx.get("timestamp", getattr(block, 'timestamp', '')),
                            "is_receiver": True
                        })
                        continue
                        
                    is_receiver = (tx.get("receiver") == username)
                    history.append({
                        "type": "Received from" if is_receiver else "Sent to",
                        "other_party": tx.get("sender") if is_receiver else tx.get("receiver"),
                        "amount": tx.get("amount"),
                        "block_index": block.index,
                        "timestamp": tx.get("timestamp", getattr(block, 'timestamp', '')),
                        "is_receiver": is_receiver
                    })
        except Exception:
            pass

    return render_template("wallet.html", username=username, balance=row[0], public_key=row[1], history=history)

@app.route("/create_transaction", methods=["GET"])
def transaction_page():
    if "username" not in session:
        return render_template("login.html")

    me = session["username"]
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT username FROM users")
    users = [row[0] for row in c.fetchall() if row[0] != me]
    c.execute("SELECT public_key, balance FROM users WHERE username=?", (me,))
    row = c.fetchone()
    conn.close()

    if not row:
        session.clear()
        return render_template("login.html")

    return render_template("sender.html", users=users, sender_public_key=row[0], sender_balance=row[1])

@app.route("/create_transaction", methods=["POST"])
def create_transaction():
    if "username" not in session:
        return jsonify({"status": "error", "message": "Login required"})

    sender = session["username"]
    receiver = request.form.get("receiver", "").strip()
    amount_raw = request.form.get("amount", "").strip()
    detail = request.form.get("detail", "").strip()

    try:
        amount = int(amount_raw)
    except ValueError:
        return jsonify({"status": "error", "message": "Amount must be a whole number"})

    if amount <= 0 or not receiver or receiver == sender:
        return jsonify({"status": "error", "message": "Invalid transaction parameters"})

    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT balance, public_key, private_key FROM users WHERE username=?", (sender,))
        sender_row = c.fetchone()
        if not sender_row:
            return jsonify({"status": "error", "message": "Sender not found"})
            
        sender_balance, sender_public_key, private_key = sender_row
        
        # IMMEDIATELY prevent sending if funds are too low
        if sender_balance < amount:
            return jsonify({"status": "error", "message": "Insufficient balance"})

        c.execute("SELECT public_key FROM users WHERE username=?", (receiver,))
        recv_row = c.fetchone()
        if not recv_row:
            return jsonify({"status": "error", "message": "Receiver does not exist"})

        tx_id = str(uuid.uuid4())
        payload = {
            "id": tx_id, "sender": sender, "receiver": receiver,
            "amount": amount, "detail": detail,
            "sender_public_key": sender_public_key, "receiver_public_key": recv_row[0],
        }
        
        tx_str = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        signature = sign_data(tx_str, private_key)
        
        tx_timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        c.execute(
            "INSERT INTO pending_transactions (id, sender, receiver, amount, detail, signature, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tx_id, sender, receiver, amount, detail, signature, tx_timestamp)
        )
        
        # IMMEDIATELY deduct from sender's balance upon creation
        c.execute("UPDATE users SET balance = balance - ? WHERE username = ?", (amount, sender))
        
        conn.commit()
        
        return jsonify({
            "status": "success", "block_index": "Pending", "hash": "Awaiting Mining...",
            "signature": signature, "sender": sender, "receiver": receiver, "amount": amount
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

@app.route("/mine")
def mine_page():
    if "username" not in session:
        return redirect(url_for("login"))

    username = session["username"]
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE username=?", (username,))
    row = c.fetchone()
    balance = row[0] if row else 0
    
    c.execute("SELECT COUNT(*) FROM pending_transactions")
    pending_count = c.fetchone()[0]
    conn.close()

    return render_template("mine.html", username=username, balance=balance, pending_count=pending_count)

@app.route("/api/mine_block", methods=["POST"])
def api_mine_block():
    if "username" not in session:
        return jsonify({"status": "error", "message": "Unauthorized"})

    miner = session["username"]
    conn = get_conn()
    c = conn.cursor()

    c.execute("SELECT id, sender, receiver, amount, detail, signature, timestamp FROM pending_transactions")
    pending_rows = c.fetchall()

    if not pending_rows:
        conn.close()
        return jsonify({"status": "error", "message": "Mempool is empty. No transactions to process."})

    c.execute("SELECT public_key, private_key FROM users WHERE username=?", (miner,))
    row = c.fetchone()
    if not row:
        conn.close()
        return jsonify({"status": "error", "message": "Miner keys not found."})
        
    miner_pk, miner_sk = row[0], row[1]
    transactions_to_mine = []

    try:
        c.execute("BEGIN IMMEDIATE")

        # 1. ADD COINBASE TRANSACTION
        coinbase_tx = {
            "id": f"COINBASE-{str(uuid.uuid4())[:8]}",
            "sender": "COINBASE",
            "receiver": miner,
            "amount": 10,
            "detail": "Block Mining Reward",
            "sender_public_key": "NETWORK",
            "receiver_public_key": miner_pk,
            "signature": "SYSTEM_SIG",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        transactions_to_mine.append(coinbase_tx)

        # 2. Add pending transactions
        for pr in pending_rows:
            c.execute("SELECT public_key FROM users WHERE username=?", (pr[1],))
            sender_pk_row = c.fetchone()
            sender_pk = sender_pk_row[0] if sender_pk_row else "UNKNOWN"
            
            c.execute("SELECT public_key FROM users WHERE username=?", (pr[2],))
            recv_pk_row = c.fetchone()
            recv_pk = recv_pk_row[0] if recv_pk_row else "UNKNOWN"

            transactions_to_mine.append({
                "id": pr[0], "sender": pr[1], "receiver": pr[2], "amount": pr[3], "detail": pr[4],
                "sender_public_key": sender_pk, "receiver_public_key": recv_pk,
                "signature": pr[5], "timestamp": pr[6]
            })

            # ONLY ADD TO RECEIVER (Sender was already deducted during create_transaction)
            c.execute("UPDATE users SET balance = balance + ? WHERE username = ?", (pr[3], pr[2]))
        
        # Reward Miner
        c.execute("UPDATE users SET balance = balance + 10 WHERE username=?", (miner,))
        
        # Clear Mempool
        c.execute("DELETE FROM pending_transactions")
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"})

    try:
        payload = {"transactions": transactions_to_mine, "sender_public_key": miner_pk}
        block = quantum_chain.create_block(payload, miner_sk)
        conn.close()
        return jsonify({"status": "success", "block_index": block.index})
    except Exception as e:
        conn.close()
        return jsonify({"status": "error", "message": f"Block creation failed: {str(e)}"})

@app.route("/verify_chain")
def verify_chain():
    if "username" not in session:
        return jsonify({"status": "error", "message": "Login required"})
    return jsonify({"status": "success", "valid": quantum_chain.is_valid(), "blocks": len(quantum_chain.chain)})

@app.route("/view_chain")
def view_chain():
    if "username" not in session:
        return redirect(url_for("login"))

    username = session["username"]
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE username=?", (username,))
    row = c.fetchone()
    conn.close()

    chain_data = []
    for block in reversed(quantum_chain.chain):
        parsed_txs = []
        if block.index != 0:
            try:
                raw = aes_decrypt(block.encrypted_data)
                data = json.loads(raw)
                
                if isinstance(data, dict) and "transactions" in data:
                    parsed_txs = data["transactions"]
                elif isinstance(data, list):
                    parsed_txs = data
                else:
                    parsed_txs = [data]
            except Exception:
                pass

        chain_data.append({
            "index": block.index,
            "timestamp": getattr(block, 'timestamp', ''),
            "hash": block.hash, "prev_hash": block.prev_hash,
            "nonce": getattr(block, 'nonce', 0),
            "tx_id": getattr(block, 'tx_id', block.hash),
            "signature": block.signature, "txs": parsed_txs
        })

    return render_template("chain.html", username=username, balance=row[0] if row else 0, chain=chain_data)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)