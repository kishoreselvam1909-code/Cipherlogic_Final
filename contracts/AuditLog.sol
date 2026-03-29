// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/**
 * @title CipherLogicAudit
 * @dev Stores SHA-256 batch hashes of the SQLite Vault Logs to prove absolute mathematical immutability on a public blockchain.
 */
contract CipherLogicAudit {
    
    address public owner;
    
    struct LogEntry {
        string logHash;      // The cryptographic SHA-256 Merkle Root of the recent logs
        uint256 timestamp;   // Exact block time of record
    }
    
    // Array of all permanently archived hash roots
    LogEntry[] public auditTrail;
    
    // Triggered whenever a new batch hash is secured
    event LogSecured(string logHash, uint256 timestamp);
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only the Vault Admin can secure logs.");
        _;
    }

    constructor() {
        owner = msg.sender;
    }
    
    /**
     * @dev Submits a new cryptographic hash to the public ledger.
     * @param _logHash The hex string of the SHA-256 log digest from Python.
     */
    function recordLog(string memory _logHash) public onlyOwner {
        auditTrail.push(LogEntry({
            logHash: _logHash,
            timestamp: block.timestamp
        }));
        
        emit LogSecured(_logHash, block.timestamp);
    }
    
    /**
     * @dev Retrieves the latest secured log hash for integrity diffing.
     */
    function getLatestLog() public view returns (string memory, uint256) {
        require(auditTrail.length > 0, "No audit logs secured yet.");
        LogEntry memory latest = auditTrail[auditTrail.length - 1];
        return (latest.logHash, latest.timestamp);
    }
    
    /**
     * @dev Returns the total number of secured audit hashes.
     */
    function getAuditCount() public view returns (uint256) {
        return auditTrail.length;
    }
}
