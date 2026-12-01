# Ej3: Web3.py scripts

One script per assignment point, all talking to the contracts deployed in Ej2 (no Ej2 changes were needed: every event and function the statement asks for already exists). Each script reads, writes and listens to events. Shared code (connection, ABI/address loading, signing, listener, CLI) is in [`scripts/common.py`](../scripts/common.py).

| Script | Assignment point | Ej2 contract(s) | Commands |
|--------|------------------|-----------------|----------|
| `scripts/contact_book.py` | 1 | `ContactBook` | `get-contact`, `list-contacts`, `add-contact`, `update-contact`, `remove-contact`, `listen` |
| `scripts/counter.py` | 2 | `Counter` | `get-count`, `increment`, `decrement`, `is-whitelisted`, `add-to-whitelist`, `remove-from-whitelist`, `get-owner`, `listen` |
| `scripts/personal_wallet.py` | 3 | `PersonalWallet` | `get-balance`, `deposit`, `withdraw`, `get-owner`, `listen` |
| `scripts/todo_list.py` | 4 | `TodoList` | `list-tasks`, `list-tasks-by-priority`, `list-tasks-by-status`, `add-task`, `update-task`, `delete-task`, `listen` |
| `scripts/voting.py` | 5 | `Voting` | `get-candidates`, `vote-candidate`, `has-voted`, `is-ended`, `declare-winner`, `listen` |
| `scripts/user_registry_wall.py` | 6 | `UserRegistry` + `MessageWall` | `register-user`, `is-registered`, `get-username`, `post-message`, `get-messages`, `listen` |
| `scripts/escrow.py` | 7 | `Escrow` | `get-state`, `get-parties`, `deposit`, `release`, `refund`, `listen` |

Every command is also a plain Python function named after the action (`get_contact()`, `vote_candidate()`, ...) whose first parameter is the acting user.

## Setup

From the repository root (the `.venv` is shared with Ej1):

```bash
python3 -m venv .venv
.venv/bin/pip install -r Ejercicios/Ej3/requirements.txt
```

If your global pip config points to a private index, add `--index-url https://pypi.org/simple`.

## Deploy the Ej2 contracts

The scripts load the ABI from `Ej2/out/<Contract>.sol/<Contract>.json` and the address from `Ej2/broadcast/Deploy.s.sol/<chainId>/run-latest.json`, so Ej2 must be built and deployed first. From `Ejercicios/Ej2/`:

```bash
anvil                                   # terminal 1
forge script script/Deploy.s.sol --rpc-url http://127.0.0.1:8545 --broadcast \
  --private-key 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80   # terminal 2
```

A script exits with an explanatory message if the artifacts are missing or there is no code at the saved address (for example after restarting anvil). Set `RPC_URL` to use another node (default `http://127.0.0.1:8545`).

## Run

From `Ejercicios/Ej3/scripts/`; `--user` is `alice` (default), `bob` or `carol` and goes before the command. Address arguments also accept a user name.

```bash
PY=../../../.venv/bin/python
$PY contact_book.py --user alice add-contact carol "Carol" 555-1234 carol@example.com
$PY contact_book.py --user alice list-contacts
$PY counter.py --user bob increment
$PY personal_wallet.py --user alice deposit 1.5           # amounts are in ETH
$PY personal_wallet.py --user bob withdraw 0.5            # only the owner (Bob)
$PY todo_list.py --user alice add-task "Write report" 3
$PY todo_list.py --user alice list-tasks-by-status InProgress 0 10
$PY todo_list.py --user alice list-tasks 10 5             # offset 10, limit 5
$PY voting.py --user alice vote-candidate 1
$PY user_registry_wall.py --user alice register-user alice1
$PY user_registry_wall.py --user alice post-message "hello"
$PY escrow.py --user bob deposit 2
$PY escrow.py --user carol release
```

Reads run with `from` set to the acting user (needed by the per-user views of `ContactBook`, `TodoList` and `Counter.getCount`). Writes are signed locally with the user's anvil key, wait for the receipt and print `OK, tx <hash>` or `REVERTED: <reason>`.

## Listening to events

```bash
$PY todo_list.py listen          # new events only, until Ctrl-C
$PY todo_list.py listen --past   # also print everything already emitted (from block 0)
```

The listener polls once a second, reads the logs of every event in the contract's ABI for the new blocks and prints them decoded, e.g. `[block 12] Counter.CounterChanged(by=0xf39F..., newValue=1)`. Run it in a separate terminal while another one sends transactions. Events per point:

1. `ContactAdded`, `ContactUpdated`, `ContactRemoved`
2. `CounterChanged` (sender and new value)
3. `Deposited`, `Withdrawn`
4. `TaskAdded`, `TaskUpdated`, `TaskDeleted`, `TaskStatusChanged`
5. `VoteCast`, `WinnerDeclared` (final result)
6. `UserRegistered`, `MessagePosted` (one listener for both contracts)
7. `Funded`, `Released`, `Refunded`

## Interactive TUI

[`../tui.py`](../tui.py) (Python stdlib only) runs the scripts from menus. Run `python3 tui.py` in one terminal per user, plus one more for "Listen to events". It offers to create the `.venv` and install `requirements.txt` when `web3` is missing, to start anvil in the background if it is not running, and it deploys the Ej2 contracts (`forge script` in `Ej2/`) when they are missing. Then pick a user, a contract and an action. Each contract menu ends with "Listen to events" and "Print past events, then listen" (Ctrl-C returns to the menu). "Stop anvil" in the user menu kills the anvil process serving the `RPC_URL` port by exact PID.

| User | anvil account | Role |
|------|---------------|------|
| Alice | 1 | Escrow seller |
| Bob | 0 (deployer) | Owner of Counter, PersonalWallet and Voting; Escrow buyer |
| Carol | 2 | Escrow arbiter |

This is the same mapping as Ej2's TUI, so Bob (not Alice) is the one who can withdraw from the wallet, declare the winner and fund the escrow.

## Notes

- **Pagination and filters** are done on-chain by `TodoList` (`getTasks`, `getTasksByPriority`, `getTasksByStatus`, all with `offset` and `limit`); `offset`/`limit` apply after filtering. Defaults: `offset 0`, `limit 10`.
- **Counter**: `get-count` reverts for non-whitelisted users; ask the owner (Bob) to run `add-to-whitelist`.
- **TodoList**: task ids start at 1 and are per user.
- **PersonalWallet**: `deposit` goes through the same internal path as the contract's `receive()` (a plain ETH transfer), so both emit `Deposited`.
- **Voting**: candidate ids are 0-based (`get-candidates` prints them).
- **Anvil keys are public**, they are hardcoded in `scripts/common.py` for local use only. For a public testnet use your own key and never commit it.
