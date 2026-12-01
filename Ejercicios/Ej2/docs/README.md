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

### From the terminal (Foundry)

[`../script/Deploy.s.sol`](../script/Deploy.s.sol) deploys all eight contracts in one run. From `Ejercicios/Ej2/`:

```bash
# Terminal 1: local node with 10 funded accounts
anvil

# Terminal 2: deploy with anvil's account 0 (its well-known test key)
forge script script/Deploy.s.sol --rpc-url http://127.0.0.1:8545 --broadcast \
  --private-key 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80
```

The deployer becomes owner of `Counter`, `PersonalWallet` and `Voting` (candidates `Alice`, `Bob`, `Carol`) and buyer of `Escrow`. `Escrow`'s seller and arbiter default to anvil accounts 1 and 2; override them with the `SELLER` and `ARBITER` env vars (required on a public testnet). Deployed addresses are printed at the end and saved in `broadcast/Deploy.s.sol/<chainId>/run-latest.json`; ABIs are in `out/<Contract>.sol/<Contract>.json`.

#### Interactive TUI

[`../tui.py`](../tui.py) (Python stdlib + Foundry) gives a menu for every contract function. Run `python3 tui.py` in one terminal per user. If anvil is not running it offers to start it in the background (stop it with the "Stop anvil" option in the user menu), and it deploys the contracts when they are missing. Then pick a user:

| User | anvil account | Role |
|------|---------------|------|
| Alice | 1 | Escrow seller |
| Bob | 0 (deployer) | Owner of Counter, PersonalWallet and Voting; Escrow buyer |
| Carol | 2 | Escrow arbiter |

Address prompts also accept a user name (`alice`). Contract addresses are read from `broadcast/Deploy.s.sol/31337/run-latest.json`; set `RPC_URL` if anvil is not on `http://127.0.0.1:8545`.

For Sepolia, change `--rpc-url` to a Sepolia RPC endpoint and use your own key (better `--account <name>` from `cast wallet import` than a raw key in the shell history).

### With Remix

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
