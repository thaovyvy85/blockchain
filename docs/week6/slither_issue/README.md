# Slither crashes on Solidity 0.4.x (minimal reproductions, issue drafts)

Found in T1 (RQ2/RQ3): Slither 0.11.6 fails on 3 of 143 SmartBugs-Curated files in all three runs; 0.9.3
analyses them. Reproduced on 12/12/2026 with `slither-analyzer` 0.11.6 from PyPI (newest release, 28/07/2026)
and with the image `smartbugs/slither:0.11.6`, using the official solc 0.4.26 static binary
(from the `ethereum/solc:0.4.26` image). Each version was installed in its own venv (Python 3.13).

| Crash | Minimal file | Dataset files | Works in | First broken | Upstream |
|---|---|---|---|---|---|
| `AssertionError` in `expression_to_slithir._post_assignement_operation` (`assert isinstance(right, TupleVariable)`) | `tuple_call.sol` | `reentrancy/reentrancy_bonus.sol`, `reentrancy/reentrancy_cross_function.sol` | 0.9.3, 0.9.5, 0.9.6, 0.10.0, 0.10.1 | 0.10.2 | same crash reported as crytic/slither#2489 (closed as completed 18/07/2024), still present in 0.11.6 |
| `NotConstant` in `constants_folding._post_binary_operation` while parsing an array length | `array_len_expr.sol` | `unchecked_low_level_calls/0x89c1b3807d4c67df034fffb62f3509561218d30b.sol` (`Request[2**64]`) | 0.9.3 | 0.9.5 (0.9.4 does not install on Python 3.13) | no matching issue found (search 12/12/2026) |

The array crash needs solc 0.4.x: the same file with `pragma solidity 0.8.26` and solc 0.8.26 is analysed.
Every binary expression as array length fails (`2 * 2`, `64*2`, `2**8`, `2**64`), a literal (`128`) does not.

Logs: `tuple_call_0.11.6.log`, `array_len_expr_0.11.6.log`.

---

## Draft 1: comment on crytic/slither#2489 (or new issue if comments are closed)

**Title (if new issue):** `[Bug]: AssertionError isinstance(right, TupleVariable) on Solidity 0.4 "(bool ok, ) = a.call.value(x)("")" still present in 0.11.6 (#2489)`

**Describe the issue:**
#2489 was closed as completed, but the crash is still present in slither-analyzer 0.11.6 (PyPI, latest).
It is a regression: 0.10.1 analyses the file, 0.10.2 and later fail. In Solidity 0.4.x `address.call` returns
a single `bool`, and solc 0.4.26 accepts the 2-component left-hand side with a warning
("Different number of components on the left hand side (2) than on the right hand side (1)").

**Code example to reproduce the issue:**
```solidity
pragma solidity 0.4.26;

contract C {
    function f(address a) public {
        (bool ok, ) = a.call.value(1)("");
        require(ok);
    }
}
```
`slither tuple_call.sol --solc <solc 0.4.26>`

**Version:** 0.11.6 (also 0.10.2, 0.10.3, 0.10.4, 0.11.0, 0.11.3); works in 0.9.3–0.10.1. solc 0.4.26.

**Relevant log output:** (last lines of `tuple_call_0.11.6.log`)
```
  File ".../slither/visitors/slithir/expression_to_slithir.py", line 213, in _post_assignement_operation
    assert isinstance(right, TupleVariable)
AssertionError
```

---

## Draft 2: new issue

**Title:** `[Bug]: NotConstant when a fixed-size array length is a binary expression (solc 0.4.x)`

**Describe the issue:**
With solc 0.4.x, any binary expression used as the length of a fixed-size array (e.g. `uint[2 * 2]`,
`Request[2**64]`) makes Slither crash while parsing the state variable's type. A literal length works, and
the same code compiled with solc 0.8.26 works. 0.9.3 analyses the file; 0.9.5 and later (up to 0.11.6) fail.
Found on a SmartBugs-Curated contract (`0x89c1b3807d4c67df034fffb62f3509561218d30b.sol`, `Request[2**64] public requests;`).

**Code example to reproduce the issue:**
```solidity
pragma solidity 0.4.26;

contract C {
    uint[2 * 2] public xs;
}
```
`slither array_len_expr.sol --solc <solc 0.4.26>`

**Version:** 0.11.6 (also 0.9.5, 0.9.6, 0.10.x, 0.11.0, 0.11.3); works in 0.9.3. solc 0.4.26.

**Relevant log output:** (last lines of `array_len_expr_0.11.6.log`)
```
  File ".../slither/solc_parsing/solidity_types/type_parsing.py", line 444, in parse_type
    return ArrayType(array_type, length)
  File ".../slither/core/solidity_types/array_type.py", line 32, in __init__
  File ".../slither/visitors/expression/constants_folding.py", line 215, in _post_binary_operation
    raise NotConstant
slither.visitors.expression.constants_folding.NotConstant
```

---

After posting, add the links to `results/DEVIATIONS.md` (row "Slither 0.11.6 crashes").
