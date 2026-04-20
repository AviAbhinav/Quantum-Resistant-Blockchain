# 🔐 Quantum-Resistant Blockchain (Python Implementation)

A **post-quantum secure blockchain system** built using Python, implementing:

- 🔏 CRYSTALS-Dilithium5 (Post-Quantum Digital Signatures)
- 🔐 AES-256-GCM Encryption
- 🔗 SHA3-512 Hashing
- ⛏️ Proof-of-Work Mining
- 🌐 Flask Web Application

---

## 🚀 Features

### 🔐 Post-Quantum Cryptography
- **Dilithium5 Signatures** (NIST PQC standard)
- **SHA3-512 Hashing**
- **AES-256-GCM Encryption**

### ⛓️ Blockchain Features
- Proof-of-Work (Mining with difficulty)
- Encrypted transaction storage
- Digital signature verification
- Chain validation (tamper detection)
- Replay attack prevention using unique transaction IDs

### 🌐 Web Application
- User Authentication (bcrypt)
- Wallet system with balances
- Transaction creation & verification
- Mining interface
- Blockchain explorer

---

## 🏗️ Project Structure

```
├── app.py              # Flask web application
├── blockchain.py       # Core blockchain logic
├── crypto_utils.py     # Cryptographic functions
├── users.db            # SQLite database (auto-created)
├── chain.json          # Blockchain storage (auto-created)
├── templates/          # HTML frontend
```

---

## ⚙️ Installation

### 1️⃣ Clone Repository
```bash
git clone https://github.com/yourusername/quantum-blockchain.git
cd quantum-blockchain
```

### 2️⃣ Install Requirements
```bash
pip install -r requirements.txt
```

### 3️⃣ Run Application
```bash
python app.py
```

### 4️⃣ Open in Browser
```
http://127.0.0.1:5000/
```

---

## 📦 Requirements

```
flask
flask-cors
bcrypt
pycryptodome
dilithium-py
```

---

## 🔄 How It Works

### 🧾 Transaction Flow
1. User creates transaction  
2. Transaction is signed using **Dilithium5**  
3. Stored in pending pool  
4. Balance deducted immediately  

### ⛏️ Mining Process
1. Miner collects pending transactions  
2. Adds reward transaction (10 coins)  
3. Encrypts transactions using AES  
4. Mines block using Proof-of-Work  
5. Adds block to chain  

### 🔍 Validation
Each block is verified for:
- Hash integrity  
- Previous hash linkage  
- Proof-of-Work  
- Signature verification  
- AES decryption integrity  

---

## 🔐 Security Features

- Post-Quantum Cryptography (Dilithium5)  
- AES-256-GCM Encryption  
- SHA3-512 Hashing  
- Password Hashing (bcrypt)  
- Replay Attack Prevention  
- Full Chain Validation  

---

## 🧪 Example Usage

- Register user  
- Login  
- Create transaction  
- Mine block  
- View blockchain  
- Validate chain  

---

## ⚠️ Important Notes

- This project is for **educational purposes**  
- Not production-ready  
- Private keys are stored in database (not secure for real-world use)  

---

## 📚 Technologies Used

- Python  
- Flask  
- SQLite  
- PyCryptodome  
- Dilithium (Post-Quantum Crypto)  

---

## 👨‍💻 Author

**Abhinav Kumar**

- GitHub: https://github.com/AviAbhinav  

---

## 📜 License

MIT License


