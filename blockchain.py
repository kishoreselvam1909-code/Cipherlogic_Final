import hashlib
import json
from time import time
import sqlite3
import os

class Blockchain:
    """
    A foundational cryptographic ledger that chains SQLite log entries together
    using SHA-256 hashes to guarantee mathematical immutability.
    """
    def __init__(self, db_path='instance/vault.db'):
        self.db_path = db_path
        self.chain_path = os.path.join(os.path.dirname(db_path), 'chain.json')
        self.chain = []
        
        if os.path.exists(self.chain_path):
            self.load_chain()
        else:
            # Create the Genesis block
            self.create_block(proof=100, previous_hash='0', log_data="Genesis Block - Vault Initialized")
            self.save_chain()

    def create_block(self, proof, previous_hash, log_data):
        """
        Creates a new Block in the Chain
        """
        block = {
            'index': len(self.chain) + 1,
            'timestamp': time(),
            'log_data': log_data,
            'proof': proof,
            'previous_hash': previous_hash or (self.hash(self.chain[-1]) if self.chain else '0'),
        }
        self.chain.append(block)
        return block

    def save_chain(self):
        with open(self.chain_path, 'w') as f:
            json.dump(self.chain, f, indent=4)

    def load_chain(self):
        try:
            with open(self.chain_path, 'r') as f:
                self.chain = json.load(f)
        except Exception as e:
            print(f"Error loading chain: {e}")
            self.chain = []
            self.create_block(proof=100, previous_hash='0', log_data="Genesis Block - Vault Initialized")

    def get_last_block(self):
        return self.chain[-1]

    @staticmethod
    def hash(block):
        """
        Hashes a Block using SHA-256
        """
        # Ensure the dictionary is ordered, otherwise hashes will be inconsistent
        block_string = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def proof_of_work(self, previous_proof):
        """
        Simple Proof of Work Algorithm to simulate mining delay.
        """
        new_proof = 1
        check_proof = False
        while not check_proof:
            # Simplified hash puzzle: finding a number that hashes with 4 leading zeroes
            hash_operation = hashlib.sha256(str(new_proof**2 - previous_proof**2).encode()).hexdigest()
            if hash_operation[:4] == '0000':
                check_proof = True
            else:
                new_proof += 1
        return new_proof

    def mine_log(self, user_id, action, timestamp, log_id):
        """
        Packages an SQLite log entry into an immutable Blockchain block.
        """
        last_block = self.get_last_block()
        previous_proof = last_block['proof']
        proof = self.proof_of_work(previous_proof)
        previous_hash = self.hash(last_block)
        
        # Serialize the exact SQLite log state into the chain
        log_packet = f"LOG_ID:{log_id}|USER:{user_id}|ACTION:{action}|TIME:{timestamp}"
        block = self.create_block(proof, previous_hash, log_packet)
        self.save_chain()
        return block

    def is_chain_valid(self, chain):
        """
        Mathematically verifies the integrity of the Blockchain.
        """
        if not chain: return True
        previous_block = chain[0]
        block_index = 1
        while block_index < len(chain):
            block = chain[block_index]
            # Check if the block's backward link is broken
            if block['previous_hash'] != self.hash(previous_block):
                return False
            # Check if the Proof of Work is valid
            previous_proof = previous_block['proof']
            proof = block['proof']
            hash_operation = hashlib.sha256(str(proof**2 - previous_proof**2).encode()).hexdigest()
            if hash_operation[:4] != '0000':
                return False
            previous_block = block
            block_index += 1
        return True

    def sync_with_sqlite(self):
        """
        Reads existing Logs from SQLite and adds missing entries to the blockchain.
        """
        if not os.path.exists(self.db_path):
            return
            
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            
            # Find the highest LOG_ID already in our chain
            last_synced_id = 0
            for block in self.chain:
                data = block.get('log_data', '')
                if data.startswith("LOG_ID:"):
                    try:
                        log_id = int(data.split('|')[0].split(':')[1])
                        if log_id > last_synced_id: last_synced_id = log_id
                    except: pass
            
            c.execute("SELECT id, user_id, action, timestamp FROM log WHERE id > ? ORDER BY id ASC", (last_synced_id,))
            logs = c.fetchall()
            for row in logs:
                self.mine_log(user_id=row[1], action=row[2], timestamp=row[3], log_id=row[0])
            conn.close()
        except Exception as e:
            print(f"Blockchain Sync Error: {e}")
