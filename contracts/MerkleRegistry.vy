# @version 0.4.3
"""
@title MerkleRegistry
@notice Option (b) of the lecturer's feedback of 20/11/2026, point 1: register ONE Merkle root for all
        task logs (2,574 tasks in the registered T1 run) instead of one hash per file, and let anyone
        verify a single log with a proof of ceil(log2 n) hashes.

        The tree is built by pipeline/merkle.py and this contract recomputes it step by step:
          leaf       = sha256(0x00 || log_hash)           log_hash = SHA-256 of the log file
          node       = sha256(0x01 || left || right)       an odd node at the end of a level is promoted
          commitment = sha256(0x02 || n (8 bytes) || tree_root)    registered on-chain
        Binding n into the commitment stops a proof from being replayed against a tree of another size,
        and the 0x00 / 0x01 prefixes stop an inner node from being presented as a leaf.

        Append-only and single writer (owner), like ResultRegistry: same trust model.
"""

struct Entry:
    submitter: address
    timestamp: uint256
    leaf_count: uint256

event RootRegistered:
    commitment: indexed(bytes32)
    submitter: indexed(address)
    leaf_count: uint256
    label: String[64]
    uri: String[128]
    timestamp: uint256

MAX_DEPTH: constant(uint256) = 32

owner: public(address)
roots: HashMap[bytes32, Entry]
count: public(uint256)


@deploy
def __init__():
    self.owner = msg.sender


@external
def register_root(commitment: bytes32, leaf_count: uint256, label: String[64], uri: String[128]):
    assert msg.sender == self.owner, "not owner"
    assert commitment != empty(bytes32), "empty root"
    assert leaf_count > 0, "no leaves"
    assert self.roots[commitment].timestamp == 0, "already registered"

    self.roots[commitment] = Entry(submitter=msg.sender, timestamp=block.timestamp, leaf_count=leaf_count)
    self.count += 1

    log RootRegistered(commitment=commitment, submitter=msg.sender, leaf_count=leaf_count, label=label, uri=uri, timestamp=block.timestamp)


@view
@external
def is_registered(commitment: bytes32) -> bool:
    return self.roots[commitment].timestamp != 0


@view
@external
def get_entry(commitment: bytes32) -> Entry:
    return self.roots[commitment]


@view
@external
def verify_proof(
    commitment: bytes32,
    log_hash: bytes32,
    index: uint256,
    leaf_count: uint256,
    siblings: DynArray[bytes32, 32],
) -> bool:
    """True iff log_hash is leaf number `index` of the tree registered as `commitment`."""
    if self.roots[commitment].timestamp == 0:
        return False
    if index >= leaf_count:
        return False

    h: bytes32 = sha256(concat(b"\x00", log_hash))
    idx: uint256 = index
    size: uint256 = leaf_count
    used: uint256 = 0
    for _: uint256 in range(MAX_DEPTH):
        if size <= 1:
            break
        if (idx ^ 1) < size:
            if used >= len(siblings):
                return False
            s: bytes32 = siblings[used]
            used += 1
            if idx % 2 == 1:
                h = sha256(concat(b"\x01", s, h))
            else:
                h = sha256(concat(b"\x01", h, s))
        idx = idx // 2
        size = (size + 1) // 2

    if used != len(siblings):
        return False
    n_bytes: Bytes[8] = slice(convert(leaf_count, bytes32), 24, 8)
    return sha256(concat(b"\x02", n_bytes, h)) == commitment
