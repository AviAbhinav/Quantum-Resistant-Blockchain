# ==========================================
# IMPORTS & SETUP
# ==========================================
# base64: Used to convert binary cryptographic data (keys, signatures, ciphertexts) into readable text strings for the database and JSON.
# hashlib: Provides the SHA3-512 hashing algorithm used for Proof-of-Work and block linking.
# Crypto (PyCryptodome): Provides the AES-256-GCM symmetric encryption used to hide transaction details.
import base64
import hashlib
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

# Import the CRYSTALS-Dilithium post-quantum signature algorithm.
# Dilithium5 corresponds to NIST's highest security level (Level 5) for ML-DSA.
from dilithium_py.dilithium import Dilithium5

# Initialize the Dilithium instance to be used globally in this file
_dilithium = Dilithium5


# ==========================================
# POST-QUANTUM KEY GENERATION
# ==========================================
# This function generates a mathematically linked Public and Private key pair using Dilithium5.
# It is called when a new user signs up. The keys are natively generated as raw bytes, 
# so we encode them into Base64 strings to easily store them in the SQLite database.
def generate_keys():
    public_key, private_key = _dilithium.keygen()
    return (
        base64.b64encode(public_key).decode("ascii"),
        base64.b64encode(private_key).decode("ascii"),
    )


# ==========================================
# TRANSACTION SIGNING (DIGITAL SIGNATURE)
# ==========================================
# This function proves that a transaction was created by the true owner of the wallet.
# It takes the transaction data (sender, receiver, amount) and the sender's Private Key.
# It generates a Dilithium5 signature that guarantees the data has not been tampered with.
def sign_data(data: str, private_key_b64: str) -> str:
    # Decode the Base64 private key back into raw bytes
    sk = base64.b64decode(private_key_b64)
    # Sign the UTF-8 encoded transaction data
    signature = _dilithium.sign(sk, data.encode("utf-8"))
    # Return the signature as a Base64 string so it can be saved in the database
    return base64.b64encode(signature).decode("ascii")


# ==========================================
# SIGNATURE VERIFICATION
# ==========================================
# This function is used by the blockchain to ensure a transaction is legitimate before mining it.
# It takes the transaction data, the signature, and the sender's Public Key.
# If the math checks out, it returns True (Valid). If someone altered the data or forged the signature, it returns False.
def verify_signature(data: str, signature_b64: str, public_key_b64: str) -> bool:
    try:
        pk = base64.b64decode(public_key_b64)
        sig = base64.b64decode(signature_b64)
        return _dilithium.verify(pk, data.encode("utf-8"), sig)
    except Exception:
        return False


# ==========================================
# SYMMETRIC ENCRYPTION (AES-256-GCM)
# ==========================================
# This function encrypts the transaction payload before it is written to the blockchain.
# It uses AES-256 (by generating a 32-byte / 256-bit random key).
# It uses GCM (Galois/Counter Mode), which encrypts the data AND creates an authentication tag 
# to ensure the ciphertext isn't secretly modified.
def aes_encrypt(data: str) -> dict:
    # Generate a random 256-bit key
    key = get_random_bytes(32)

    # Initialize the AES cipher in GCM mode
    cipher = AES.new(key, AES.MODE_GCM)
    # Encrypt the data and generate the anti-tamper tag
    ciphertext, tag = cipher.encrypt_and_digest(data.encode("utf-8"))

    # Return all necessary decryption components as Base64 strings
    return {
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "nonce": base64.b64encode(cipher.nonce).decode("ascii"),
        "tag": base64.b64encode(tag).decode("ascii"),
        "key": base64.b64encode(key).decode("ascii"),
    }


# ==========================================
# SYMMETRIC DECRYPTION (AES-256-GCM)
# ==========================================
# This function reverses the AES encryption so the Blockchain Explorer and Wallet can read the block data.
# It requires the exact ciphertext, nonce, authentication tag, and key that were generated during encryption.
def aes_decrypt(enc_data: dict) -> str:
    # Decode all components from Base64 back into raw bytes
    ciphertext = base64.b64decode(enc_data["ciphertext"])
    nonce = base64.b64decode(enc_data["nonce"])
    tag = base64.b64decode(enc_data["tag"])
    key = base64.b64decode(enc_data["key"])

    # Rebuild the cipher using the original key and nonce
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    
    # Decrypt the data and simultaneously verify the authentication tag
    # If the tag fails (meaning the data was tampered with), this will throw a ValueError!
    decrypted = cipher.decrypt_and_verify(ciphertext, tag)
    
    # Return the original readable JSON string
    return decrypted.decode("utf-8")


# ==========================================
# BLOCKCHAIN HASHING (SHA3-512)
# ==========================================
# This function is the core of the blockchain's immutability and Proof-of-Work mining.
# It takes the block's data (index, previous hash, encrypted payload, nonce, timestamp) 
# and mathematically crushes it into a 128-character hexadecimal fingerprint.
# SHA3 is highly resistant to both classical and quantum cryptographic attacks.
def sha3_hash(data: str) -> str:
    return hashlib.sha3_512(data.encode("utf-8")).hexdigest()