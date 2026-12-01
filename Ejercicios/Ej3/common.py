"""Shared helpers for the Ej3 scripts: connection, Ej2 artifacts, users, tx sending, event listening, CLI."""
import argparse
import inspect
import json
import os
import sys
import time
from pathlib import Path

import requests
from web3 import Web3
from web3.exceptions import ContractLogicError

RPC = os.environ.get("RPC_URL", "http://127.0.0.1:8545")
EJ2 = Path(__file__).resolve().parent.parent / "Ej2"

w3 = Web3(Web3.HTTPProvider(RPC))

# Anvil's well-known test accounts, same mapping as Ej2/tui.py: Bob is account 0 (the
# deployer and owner of Counter, PersonalWallet, Voting; Escrow buyer), Alice is the
# Escrow seller and Carol the arbiter.
USERS = {
    "alice": ("0x70997970C51812dc3A010C7d01b50e0d17dc79C8", "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"),
    "bob": ("0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"),
    "carol": ("0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC", "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a"),
}


def resolve(who):
    """User name (alice/bob/carol) or hex address -> checksum address."""
    if who.lower() in USERS:
        return Web3.to_checksum_address(USERS[who.lower()][0])
    if not Web3.is_address(who):
        raise ValueError(f"'{who}' is neither a user name nor an address")
    return Web3.to_checksum_address(who)


def contract(name):
    """Contract bound to its Ej2 ABI and the address of the latest Ej2 deployment on this chain."""
    if not w3.is_connected():
        sys.exit(f"Cannot connect to {RPC}. Start anvil (or run tui.py) first.")
    hint = "Deploy Ej2 first (see docs/README.md) or run tui.py."
    artifact = EJ2 / f"out/{name}.sol/{name}.json"
    broadcast = EJ2 / f"broadcast/Deploy.s.sol/{w3.eth.chain_id}/run-latest.json"
    if not artifact.exists() or not broadcast.exists():
        sys.exit(f"Missing Ej2 build/deploy artifacts for {name}. {hint}")
    txs = json.loads(broadcast.read_text())["transactions"]
    address = next((t["contractAddress"] for t in txs if t.get("contractName") == name), None)
    # A restarted anvil keeps the old broadcast file but has no code at those addresses.
    if not address or w3.eth.get_code(Web3.to_checksum_address(address)) == b"":
        sys.exit(f"{name} is not deployed on {RPC}. {hint}")
    return w3.eth.contract(address=Web3.to_checksum_address(address), abi=json.loads(artifact.read_text())["abi"])


def reason(e):
    """Revert reason of a ContractLogicError."""
    return e.args[0].removeprefix("execution reverted: ")


def call(fn, user):
    """Read-only call with msg.sender = user (needed by the per-user views)."""
    return fn.call({"from": resolve(user)})


def send(fn, user, value=0):
    """Signs and sends a transaction from `user`, prints OK/REVERTED + tx hash, returns the receipt (or None)."""
    sender = resolve(user)
    try:
        tx = fn.build_transaction({"from": sender, "value": value, "nonce": w3.eth.get_transaction_count(sender)})
    except ContractLogicError as e:  # gas estimation reverts before anything is sent
        print("REVERTED:", reason(e))
        return None
    signed = w3.eth.account.sign_transaction(tx, USERS[user.lower()][1])
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    print(("OK" if receipt.status == 1 else "REVERTED") + ", tx " + tx_hash.hex())
    return receipt


def rows(fields, items):
    """Struct tuples returned by web3 -> list of dicts."""
    return [dict(zip(fields, item)) for item in items]


def print_event(name, ev):
    args = ", ".join(f"{k}={v}" for k, v in ev.args.items())
    print(f"[block {ev.blockNumber}] {name}.{ev.event}({args})", flush=True)


def listen(names, past=False):
    """Prints the events of the given contracts as they are mined; Ctrl-C stops. past=True starts from block 0."""
    contracts = {n: contract(n) for n in names}
    try:
        start = 0 if past else w3.eth.block_number + 1
    except requests.ConnectionError as e:
        sys.exit(f"ERROR: cannot reach {RPC}: {e}")
    print(f"Listening to {', '.join(names)} on {RPC} (Ctrl-C to stop)...", flush=True)
    try:
        while True:
            head = w3.eth.block_number
            if head >= start:
                found = []
                for n, c in contracts.items():
                    for abi in c.abi:
                        if abi["type"] == "event":
                            found += [(n, ev) for ev in c.events[abi["name"]].get_logs(from_block=start, to_block=head)]
                for n, ev in sorted(found, key=lambda x: (x[1].blockNumber, x[1].logIndex)):
                    print_event(n, ev)
                start = head + 1
            time.sleep(1)
    except KeyboardInterrupt:
        print()
    except requests.ConnectionError as e:  # node went away while listening
        sys.exit(f"ERROR: lost connection to {RPC}: {e}")


def run_cli(description, contract_names, funcs):
    """argparse CLI: one subcommand per function (first parameter is the acting user) plus `listen`."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--user", default="alice", choices=USERS, help="acting user (default: alice)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for f in funcs:
        p = sub.add_parser(f.__name__.replace("_", "-"), help=f.__doc__)
        p.set_defaults(func=f)
        for param in list(inspect.signature(f).parameters.values())[1:]:
            kind = param.annotation if param.annotation is not param.empty else str
            if param.default is param.empty:
                p.add_argument(param.name, type=kind)
            else:
                p.add_argument(param.name, type=kind, nargs="?", default=param.default)
    p = sub.add_parser("listen", help="print contract events until Ctrl-C")
    p.add_argument("--past", action="store_true", help="also print the events already emitted (from block 0)")
    args = parser.parse_args()
    if args.cmd == "listen":
        return listen(contract_names, args.past)
    kwargs = {k: v for k, v in vars(args).items() if k not in ("user", "cmd", "func")}
    try:
        result = args.func(args.user, **kwargs)
    except ContractLogicError as e:  # a reverting read
        sys.exit("REVERTED: " + reason(e))
    except ArithmeticError:  # decimal.InvalidOperation on a non-numeric amount
        sys.exit("ERROR: invalid number")
    except ValueError as e:  # bad address/status
        sys.exit(f"ERROR: {e}")
    if result is not None:
        print(result if isinstance(result, str) else json.dumps(result, indent=2, default=str))
