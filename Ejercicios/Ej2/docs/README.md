# Ej2: Solidity smart contracts

Seven independent contracts in [`../contracts/`](../contracts/) (UserRegistry and MessageWall work together). Solidity `^0.8.20`, no dependencies. See [FLOWS.md](FLOWS.md) for each contract's lifecycle and flows.

| Contract | Assignment point | What it does |
|----------|------------------|--------------|
| `ContactBook.sol` | 1 | Per-user contact book: add (no duplicate wallets), get, update, remove, list |
| `Counter.sol` | 2 | Counter restricted to a whitelist managed by the owner; emits `CounterChanged` |
| `PersonalWallet.sol` | 3 | Anyone can deposit ether, only the owner can withdraw |
| `TodoList.sol` | 4 | Per-user task list with priority (1-5) and status, filters and offset/limit pagination |
| `Voting.sol` | 5 | One vote per address among constructor-registered candidates; owner declares the winner |
| `UserRegistry.sol` + `MessageWall.sol` | 6 | Username registry, and a public wall where only registered users can post |
| `Escrow.sol` | 7 | Buyer / seller / arbiter escrow with `Created -> Funded -> Released/Refunded` |

## Deploy

With [Remix](https://remix.ethereum.org):

1. Paste each file from `contracts/` into the workspace (keep `UserRegistry.sol` next to `MessageWall.sol`, which imports it).
2. Compile with Solidity 0.8.20 or newer.
3. Deploy from the "Deploy & Run" tab.

Constructor arguments:

- `Voting`: a string array, e.g. `["Alice","Bob"]` (at least 2).
- `MessageWall`: the address of a deployed `UserRegistry`, so deploy that one first.
- `Escrow`: `seller` and `arbiter` addresses. The deployer is the buyer, and the three addresses must be different.

## Notes

- **Counter owner is auto-whitelisted** in the constructor.
- **Counter read restriction** only applies to `getCount()`. Contract storage is public on-chain anyway.
- **Voting**: candidates are registered in the constructor. A tie goes to the lowest candidate index.
- **TodoList**: ids are per user, start at 1 and are never reused. Deleting a task uses swap-and-pop, so the list order changes.
- **Per-user views** (`ContactBook`, `TodoList`, `Counter.getCount`) use `msg.sender`, so Web3.py calls must set `from`.
- **Usernames are unique** too, not only addresses.
- **EVM version.** solc 0.8.20+ targets Shanghai (`PUSH0` opcode) by default. Sepolia supports it, but local nodes like older Ganache or `eth-tester` don't: compile with EVM version `paris` for those (Remix: "Advanced Configurations").
