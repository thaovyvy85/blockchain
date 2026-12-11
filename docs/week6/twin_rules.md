# Twin rules: minimal rewrite of Solidity 0.4 Reentrancy units to 0.8 (X4)

Version: v1, 10/12/2026 (Ý). Reviewers: Nhi, Vy. Used by: twin set units 1–16 (Ý) and 17–31 (Trâm Anh),
feasibility check S4 (Trâm Anh), X4 runs (Nhi, Trâm Anh). See `docs/week6/research_questions.md` (RQ-B).

## Purpose

RQ-B asks whether Slither's lower Reentrancy recall in 2026 comes from dropped support for 0.4 syntax or
from a change in detection. X4 answers it by running both tool versions on the same vulnerable function
written twice: the original 0.4 file of SmartBugs-Curated (commit `230e649`) and a 0.8 *twin*.
The twin may differ from the original only where Solidity 0.8 forces a change, and where a forced change
would otherwise remove the vulnerability at run time. Everything else stays as it is, so a difference in a
tool's result between the two files can be attributed to syntax, not to the code under test.

## Scope and layout

- One twin per labelled Reentrancy unit: 31 units in 31 files (`spank_chain_payment.sol` has two labels in
  one function, so one unit). The unit list, order and owner are in `twins/units.csv`.
- The whole file is converted (every contract in it), because the tools analyse files, not functions.
- The original is not copied: the 0.4 side of a pair is `data/smartbugs-curated/dataset/reentrancy/<file>`
  at commit `230e649`. The 0.8 side keeps the same file name:
  - `twins/pilot/<file>`: the 5 pilot twins for S4 (units 1, 6, 23, 26, 30);
  - `twins/sol08/reentrancy/<file>`: the full set of 31 for X4 (pilot twins copied here unchanged on 11/12, so the cross-review covers all files in one folder).
- Ground truth of a twin = ground truth of the original, unchanged (same file name, contract, function and
  line), because of rule R2.

## Rules

Apply only the rules that the compiler or rule R12/R13 requires. Each twin lists the rules it used in
`twins/units.csv` (column `rules`).

| ID | 0.4 form | 0.8 twin | Why |
|---|---|---|---|
| R1 | `pragma solidity ^0.4.x;` | `pragma solidity 0.8.19;` plus, on the same line, `// twin of reentrancy/<file>, twin_rules v1` | SmartBugs compiles with the newest solc that satisfies the pragma; an exact version gives every tool the same compiler. 0.8.19 is the last release whose default EVM target is before Shanghai (0.8.20 emits `PUSH0` by default), which the 2023–2024 tool versions may not decode |
| R2 | any line | same line number | Never add or remove a line. A changed statement stays on its original line; extra statements needed by a rule go on the same line. The `// <yes> <report> REENTRANCY` comment and the labelled line stay where they are, so the ground truth (file, contract, function, line) is reused as is, also for line-level matching (T2-01 rule b) |
| R3 | `a.call.value(v)(d)`, `a.call.value(v)()`, `.gas(g)` | `a.call{value: v}(d)`, `a.call{value: v}("")`, `{gas: g}` | Removed syntax. The call still forwards all remaining gas, as in 0.4 |
| R3a | `if (a.call.value(v)())` | `(bool success, ) = a.call{value: v}(""); if (success)` | In 0.8 `call` returns `(bool, bytes)`; same check, same line |
| R3b | `bool r = a.call.value(v)();` | `(bool r, ) = a.call{value: v}("");` | as R3a |
| R3c | `require(a.call.value(v)());` | `(bool success, ) = a.call{value: v}(""); require(success);` | as R3a |
| R3d | `a.call.value(v)();` (result unused) | `a.call{value: v}("");` | the result stays unused (compiler warning only) |
| R4 | `a.call(sel, x, y)`; `sha3(...)`; `keccak256(x, y)` | `a.call(abi.encodeWithSelector(sel, x, y))`; `keccak256(...)`; `keccak256(abi.encodePacked(x, y))` | 0.4 ABI-encodes the extra arguments of `call` and packs the arguments of `sha3`/`keccak256`; the 0.8 forms produce the same bytes |
| R5 | `function C(...)` in `contract C` | `constructor(...)` | Only when the name matches the contract exactly (case-sensitive), i.e. when 0.4 really treated it as a constructor. Misnamed "constructors" such as `initTokenBank()` stay ordinary public functions: they are often part of the bug |
| R6 | `function() [public] payable { ... }` | `fallback() external payable { ... }` (non-payable: `fallback() external`) | No `receive()` is added: without it the fallback also receives plain Ether, as in 0.4. The compiler warning about a missing `receive` is accepted |
| R7 | function without visibility | `public` | 0.4 default visibility |
| R8 | `now`, `throw`, `constant` (function), `suicide`, `block.blockhash`, `msg.gas`, `this.balance`, `var`, `years` | `block.timestamp`, `revert()`, `view`, `selfdestruct`, `blockhash`, `gasleft()`, `address(this).balance`, explicit type, `365 days` | Removed aliases with the same meaning |
| R9 | `x.transfer(v)`, `x.send(v)`, `selfdestruct(x)` | `payable(x).transfer(v)`, `payable(x).send(v)`, `selfdestruct(payable(x))` | 0.8 requires `address payable`; `call` needs no conversion |
| R10 | reference-type parameter, return value or local without data location | parameter/return: `memory`; local struct/array without location: `storage` | 0.4 made such locals *storage pointers*; writing `storage` keeps that behaviour (writing `memory` would change it) |
| R11 | `Event(...)` | `emit Event(...)` | Required since 0.5 |
| R12 | arithmetic in the labelled function | wrapped in `unchecked { ... }` on the same line | 0.4 wraps on overflow, 0.8 reverts. In the classic pattern the update after the external call (`balance -= amount`) underflows when the attacker re-enters, so checked arithmetic would revert the whole attack and remove the vulnerability under test. Arithmetic in other functions stays checked |
| R13 | external call through a `view` or `pure` declaration on the vulnerable path | remove `view`/`pure` from that declaration | Since 0.5 such a call compiles to `STATICCALL`, which forbids state changes in the callee and therefore blocks re-entry (`modifier_reentrancy.sol`: `Bank.supportsToken`). The compiler warning "can be restricted to pure" is accepted |
| R14 | state variable redeclared in a derived contract | rename the derived declaration to `<name>_<Contract>` and update its uses in that contract and its children | 0.6+ forbids shadowing. Each use keeps pointing to the same variable (and slot) as in 0.4, e.g. `Token.owner` → `owner_Token` while `Ownable.onlyOwner` still reads `Ownable.owner` |
| R15 | function without body; override | `virtual` on the declaration, `override` on the implementation; `abstract contract` if needed | Required since 0.6 |
| R16 | address literal with a wrong checksum; `address(uint)`, `uint(address)` | checksummed literal; `address(uint160(x))`, `uint160(x)` | Same value, stricter type rules |
| R17 | another compiler error | the smallest fix, then add a rule `R17.n` to this table and name it in `twins/units.csv` | Keeps the list complete |
| R17.1 | `msg.value` read in a public function that is not `payable` (`etherbank.sol`: `addToBalance`) | add `payable` | 0.8 forbids `msg.value` in non-payable public functions. **Changes behaviour**: in 0.4 the function rejected Ether, so `msg.value` was always 0 there and the balance could never grow; the twin accepts deposits as the benchmark intends. Added 11/12/2026 (Trâm Anh), reviewers decide |
| R17.2 | NatSpec `/// @return <text>` on a function with a named return value | `/// @return <name> <text>` | 0.8 requires the `@return` tag to start with the name of the return value. Only the comment changes |
| R17.3 | `byte(x)` | `bytes1(uint8(x))` | Alias `byte` removed in 0.8; a `uint256` must pass through `uint8` to become `bytes1`. Same value |
| R17.4 | `bytes1` compared with an integer literal; `uint(bytes1)`; `this` passed as an `address`; literal `0x0` used as `address` or `bytes32` | `uint8(b) >= 48`; `uint(uint8(b))`; `address(this)`; `address(0x0)`, `bytes32(0x00)` | Stricter implicit conversions since 0.5–0.8; same values (`spank_chain_payment.sol`, libraries and `LedgerChannel`) |

### Never change

- The logic, the order of statements and the external call itself; no added checks, no reordering
  (checks-effects-interactions), no reentrancy guard, no `view`/`pure` added to functions that were not.
- Names of contracts, functions, modifiers and variables (except R14), comments, whitespace outside the edit.
- Compiler warnings are not fixed (unused return value, shadowed builtin, missing `receive`, mutability hints).

## Checks for every twin (author, then cross-reviewer)

| ID | Check | How |
|---|---|---|
| C1 | Compiles with solc 0.8.19 without errors (warnings allowed) | `python3 scripts/check_twins.py` |
| C2 | Same number of lines as the original; the lines with `<yes> <report>` are unchanged and at the same line numbers | `scripts/check_twins.py` |
| C3 | The labelled (contract, function) exists in the twin and contains every labelled line | `scripts/check_twins.py` (solc AST) |
| C4 | Every changed line is explained by a rule in the table | reviewer reads `diff <original> <twin>` |
| C5 | The vulnerability is still exploitable at run time: external call before the state update, nothing reverts on re-entry (R12, R13) | reviewer reasons on the diff; agreement rate recorded (sheet: "Kiểm duyệt chéo song sinh") |

Run the checks (solc paths are examples; `py-solc-x` or `solc-select` can install the binaries):

```
python3 scripts/check_twins.py --twins twins/pilot --solc ~/.solcx/solc-v0.8.19 --solc04 ~/.solcx/solc-v0.4.26
```

The script prints one row per twin and exits with code 1 if any of C1–C3 fails. `--solc04` also tries to
compile the original with solc 0.4.26 (for information only; it is not a check of the twin).

## Pilot (S4)

Five units chosen to cover the patterns of the 31: the honeypot-wallet family `if (call)` + post-call
subtraction (unit 1; units 1–20 except 6 are 19 near-identical files), inheritance with a shadowed `owner` and `sha3` (unit 6), a
modifier calling an external contract (unit 23), cross-function reentrancy (unit 26) and the classic
SimpleDAO (unit 30). Results of the pilot are in `twins/units.csv` (status `pilot, checked C1–C3`).

## Open points for the reviewers

1. R12 wraps only the labelled function. Alternative: wrap all arithmetic of the file, which is closer to
   0.4 semantics but a larger diff. Decide before units 1–31 are written.
2. The split 1–16 / 17–31 in the sheet is uneven: units 1–20 except 6 are near-identical honeypot wallets, units
   21–31 include `spank_chain_payment.sol` (896 lines, unit 31). Proposal: keep the split, but unit 31 is
   shared (Ý converts the libraries, Trâm Anh the `LedgerChannel` contract).
3. Original 0.4 files that do not compile with solc 0.4.26 (see `--solc04`) stay in the pair as they are:
   SmartBugs reports the tool result for them, and the twin is still built from the source.
