# @version 0.4.3
"""
@title ResultRegistry
@notice On-chain SHA-256 hash registry for IS355 project result files.
        Append-only: each file_hash is written exactly once and is never
        updated or deleted afterwards (no lifecycle / state machine).
"""

struct Record:
    submitter: address
    timestamp: uint256
    label: String[64]
    uri: String[128]

event ResultRegistered:
    file_hash: indexed(bytes32)
    submitter: indexed(address)
    label: String[64]
    timestamp: uint256

owner: public(address)
records: HashMap[bytes32, Record]
count: public(uint256)


@deploy
def __init__():
    self.owner = msg.sender


@external
def register(file_hash: bytes32, label: String[64], uri: String[128]):
    assert msg.sender == self.owner, "not owner"
    assert file_hash != empty(bytes32), "empty hash"
    assert self.records[file_hash].timestamp == 0, "already registered"

    record: Record = empty(Record)
    record.submitter = msg.sender
    record.timestamp = block.timestamp
    record.label = label
    record.uri = uri
    self.records[file_hash] = record
    self.count += 1

    log ResultRegistered(file_hash=file_hash, submitter=msg.sender, label=label, timestamp=block.timestamp)


@view
@external
def verify(file_hash: bytes32) -> bool:
    return self.records[file_hash].timestamp != 0


@view
@external
def get_record(file_hash: bytes32) -> Record:
    return self.records[file_hash]
