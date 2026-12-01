# @version 0.4.3
"""
@title ResultRegistryLite
@notice Variant B of ResultRegistry (lecturer's feedback of 20/11/2026, point 2).
        label and uri are only EMITTED in the event, they are not stored. Storage keeps
        submitter and timestamp, so verify() and get_record() work as before and anyone can
        still read label and uri from the ResultRegistered log of the transaction.
        Append-only: each file_hash is written once and never updated or deleted.

        Expected effect (estimate written before measuring, see docs/week5/feedback-fixes.md):
        about 82k-86k gas per register instead of 166k-258k, because each stored string costs
        one length slot plus one slot per 32 characters at 22,100 gas per new slot.
"""

struct Record:
    submitter: address
    timestamp: uint256

event ResultRegistered:
    file_hash: indexed(bytes32)
    submitter: indexed(address)
    label: String[64]
    uri: String[128]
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

    self.records[file_hash] = Record(submitter=msg.sender, timestamp=block.timestamp)
    self.count += 1

    log ResultRegistered(file_hash=file_hash, submitter=msg.sender, label=label, uri=uri, timestamp=block.timestamp)


@view
@external
def verify(file_hash: bytes32) -> bool:
    return self.records[file_hash].timestamp != 0


@view
@external
def get_record(file_hash: bytes32) -> Record:
    return self.records[file_hash]
