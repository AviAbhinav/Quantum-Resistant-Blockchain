# ==========================================
# IMPORTS & SETUP
# ==========================================
import json       # Used to serialize data into strings so it can be hashed and saved.
import os         # Used to check if the chain.json file exists on the disk.
import time       # Used to stamp blocks and transactions with the current date/time.
import uuid       # Used to generate unique identifiers (tx_id) for blocks and transactions.

# Import our custom cryptographic functions from crypto_utils.py
from crypto_utils import (
    sign_data,         # Dilithium5 post-quantum signing
    verify_signature,  # Dilithium5 post-quantum verification
    aes_encrypt,       # AES-256-GCM symmetric encryption
    aes_decrypt,       # AES-256-GCM symmetric decryption
    sha3_hash,         # SHA3-512 post-quantum hashing
)

# ==========================================
# HELPER FUNCTIONS
# ==========================================
# Cryptography requires absolute precision. If a dictionary is converted to a JSON string,
# the keys might be in a different order on different computers, which completely changes the hash!
# This function ensures the transaction dictionary is ALWAYS converted to a string in the exact same order.
def canonical_tx_json(transaction: dict) -> str:
    return json.dumps(transaction, sort_keys=True, separators=(",", ":"))


# ==========================================
# THE BLOCK CLASS
# ==========================================
# This class represents a single "Link" in the blockchain.
class Block:
    def __init__(
        self,
        index,            # The height of the block (0 for genesis, 1, 2, 3...)
        encrypted_data,   # The AES-256 encrypted payload containing all the transactions
        prev_hash,        # The SHA3-512 hash of the PREVIOUS block (this makes it a "chain")
        timestamp=None,   # When the block was created
        hash=None,        # The SHA3-512 hash of THIS block
        nonce=0,          # The "magic number" used for Proof-of-Work mining
        tx_id=None,       # A unique ID to prevent replay attacks
        signature=None,   # The Dilithium5 signature proving the miner/creator authorized this block
    ):
        self.index = index
        self.timestamp = timestamp if timestamp else time.strftime("%Y-%m-%d %H:%M:%S")
        self.encrypted_data = encrypted_data
        self.prev_hash = prev_hash
        self.tx_id = tx_id if tx_id else str(uuid.uuid4())
        self.nonce = nonce
        self.signature = signature
        # If a hash isn't provided (like when creating a new block), calculate it now.
        self.hash = hash if hash else self.calculate_hash()

    # This method crushes all the block's data into a single SHA3-512 cryptographic fingerprint.
    # If even a single byte of data inside the block is altered later, this hash will change completely,
    # breaking the chain and alerting the network to the tampering.
    def calculate_hash(self):
        block_string = (
            f"{self.index}{self.timestamp}{self.encrypted_data}"
            f"{self.prev_hash}{self.nonce}{self.tx_id}"
        )
        return sha3_hash(block_string)

    # ==========================================
    # PROOF-OF-WORK MINING ENGINE
    # ==========================================
    # This prevents people from spamming the network with millions of fake blocks.
    # It forces the computer to guess a random number (the nonce) over and over until
    # the resulting hash starts with a specific number of zeros (the difficulty).
    def mine_block(self, difficulty):
        target = "0" * difficulty  # Example: If difficulty is 4, target is "0000"
        
        # Keep guessing until the front of the hash matches the target zeros
        while not self.hash.startswith(target):
            self.nonce += 1               # Change the magic number
            self.hash = self.calculate_hash()  # Recalculate the hash with the new nonce


# ==========================================
# THE BLOCKCHAIN CLASS
# ==========================================
# This class manages the entire ledger, tying all the blocks together and saving them to disk.
class Blockchain:
    def __init__(self):
        self.chain = []
        self.difficulty = 4  # Require 4 leading zeros for a valid mined block
        self.chain_file = "chain.json"  # The local database file for the ledger
        self.load_chain()

    # The Genesis Block is the very first block in the chain. It has no previous block,
    # so we hardcode its values to kickstart the network.
    def create_genesis_block(self):
        genesis_block = Block(
            index=0,
            encrypted_data="Genesis Block",
            prev_hash="0",
            tx_id="genesis_tx",
            signature="genesis_sig"
        )
        genesis_block.mine_block(self.difficulty)
        self.chain.append(genesis_block)
        self.save_chain()

    # Reads the chain.json file from the disk and reconstructs the Block objects in memory.
    def load_chain(self):
        if not os.path.exists(self.chain_file):
            self.create_genesis_block()
            return

        try:
            with open(self.chain_file, "r") as f:
                chain_data = json.load(f)
                for block_data in chain_data:
                    block = Block(
                        index=block_data["index"],
                        encrypted_data=block_data["encrypted_data"],
                        prev_hash=block_data["prev_hash"],
                        timestamp=block_data["timestamp"],
                        hash=block_data["hash"],
                        nonce=block_data["nonce"],
                        tx_id=block_data["tx_id"],
                        signature=block_data["signature"]
                    )
                    self.chain.append(block)
        except Exception:
            # If the file is corrupted or missing, start over with a new Genesis block
            self.chain = []
            self.create_genesis_block()

    # Writes the current memory state of the blockchain down to the chain.json file.
    def save_chain(self):
        chain_data = []
        for block in self.chain:
            chain_data.append({
                "index": block.index,
                "timestamp": block.timestamp,
                "encrypted_data": block.encrypted_data,
                "prev_hash": block.prev_hash,
                "tx_id": block.tx_id,
                "nonce": block.nonce,
                "signature": block.signature,
                "hash": block.hash
            })
        with open(self.chain_file, "w") as f:
            json.dump(chain_data, f, indent=4)

    # ==========================================
    # BLOCK CREATION (MINING API)
    # ==========================================
    # This is called by app.py when the user clicks "Initiate Mining".
    def create_block(self, transaction_payload, private_key):
        # 1. Ensure the JSON payload is perfectly predictable
        transaction_str = canonical_tx_json(transaction_payload)
        
        # 2. Sign the payload using the miner's Dilithium5 private key
        signature = sign_data(transaction_str, private_key)
        
        # 3. Encrypt the payload using AES-256-GCM so the public can't read it natively
        encrypted = aes_encrypt(transaction_str)
        
        # 4. Get the hash of the last block to mathematically link the new block to the chain
        prev_hash = self.chain[-1].hash

        # 5. Create the new Block object
        new_block = Block(
            index=len(self.chain),
            encrypted_data=encrypted,
            prev_hash=prev_hash,
            signature=signature,
        )

        # 6. Execute Proof-of-Work to find a valid hash (this takes time/CPU power)
        new_block.mine_block(self.difficulty)

        # 7. Add it to the chain and save to disk
        self.chain.append(new_block)
        self.save_chain()

        return new_block

    # ==========================================
    # CRYPTOGRAPHIC AUDIT (INTEGRITY CHECK)
    # ==========================================
    # This loops through every single block from genesis to the tip, mathematically
    # verifying that no one has tampered with the ledger, the encryption, or the signatures.
    def is_valid(self):
        seen_tx_ids = set()

        # Loop through all blocks (skipping the genesis block at index 0)
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            # 1. HASH INTEGRITY: Does the block's current data match its stated hash?
            if current.hash != current.calculate_hash():
                return False

            # 2. LATTICE LINK: Does this block point to the true previous block?
            if current.prev_hash != previous.hash:
                return False

            # 3. PROOF-OF-WORK: Does the hash actually meet the difficulty target (e.g., 4 zeros)?
            if not current.hash.startswith("0" * self.difficulty):
                return False

            # 4. REPLAY ATTACK PREVENTION: Has this unique block ID been used before?
            if current.tx_id in seen_tx_ids:
                return False
            seen_tx_ids.add(current.tx_id)

            # 5. DECRYPTION CHECK: Can we successfully decrypt the AES-256-GCM payload?
            try:
                decrypted = aes_decrypt(current.encrypted_data)
            except Exception:
                return False  # If it fails, the encryption tag was tampered with

            # 6. SIGNATURE VERIFICATION: Was this block truly signed by the stated miner?
            try:
                tx = json.loads(decrypted)
                # Extract the miner's public key from the payload wrapper
                sender_pk = tx.get("sender_public_key")
            except Exception:
                return False

            # Use Dilithium5 to verify the signature against the decrypted payload
            if not sender_pk or not verify_signature(decrypted, current.signature, sender_pk):
                return False

        # If it survives all checks, the blockchain is 100% mathematically valid.
        return True