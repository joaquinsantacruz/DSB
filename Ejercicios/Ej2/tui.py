#!/usr/bin/env python3
"""Minimal terminal UI for the Ej2 contracts on a local anvil node.

Usage: python3 tui.py   (one terminal per user)
Offers to start anvil in the background if it is not running, deploys
script/Deploy.s.sol if the contracts are missing, then asks which user to act as.
Requires Foundry (anvil, forge, cast).
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

RPC = os.environ.get("RPC_URL", "http://127.0.0.1:8545")
HERE = Path(__file__).parent
BROADCAST = HERE / "broadcast/Deploy.s.sol/31337/run-latest.json"


def foundry(tool):
    return shutil.which(tool) or str(Path.home() / ".foundry/bin" / tool)


# Anvil's well-known test accounts 0-2: (address, private key, role). Bob is account 0,
# the deployer; Deploy.s.sol defaults Escrow's seller and arbiter to accounts 1 and 2.
USERS = {
    "alice": ("0x70997970C51812dc3A010C7d01b50e0d17dc79C8", "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d", "Escrow seller"),
    "bob": ("0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80", "owner of Counter, PersonalWallet and Voting; Escrow buyer"),
    "carol": ("0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC", "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a", "Escrow arbiter"),
}

TASK = "(uint256,string,uint8,uint8,uint256)[]"  # id, title, priority, status (0 Pending, 1 InProgress, 2 Completed), createdAt

# contract -> [(label, kind, signature, arg prompts)]. kind: "call" (read),
# "send" (tx) or "pay" (tx with ETH value). Return types are part of call signatures.
ACTIONS = {
    "ContactBook": [
        ("List my contacts", "call", "listContacts()((string,address,string,string)[])", []),
        ("Get contact", "call", "getContact(address)((string,address,string,string))", ["wallet"]),
        ("Add contact", "send", "addContact(address,string,string,string)", ["wallet", "name", "phone", "email"]),
        ("Update contact", "send", "updateContact(address,string,string,string)", ["wallet", "name", "phone", "email"]),
        ("Remove contact", "send", "removeContact(address)", ["wallet"]),
    ],
    "Counter": [
        ("Get count", "call", "getCount()(uint256)", []),
        ("Increment", "send", "increment()", []),
        ("Decrement", "send", "decrement()", []),
        ("Is whitelisted?", "call", "whitelisted(address)(bool)", ["account"]),
        ("Add to whitelist (owner)", "send", "addToWhitelist(address)", ["account"]),
        ("Remove from whitelist (owner)", "send", "removeFromWhitelist(address)", ["account"]),
    ],
    "PersonalWallet": [
        ("Get balance", "call", "getBalance()(uint256)", []),
        ("Deposit", "pay", "deposit()", []),
        ("Withdraw (owner)", "send", "withdraw(uint256)", ["amount in wei"]),
    ],
    "TodoList": [
        ("List my tasks", "call", f"getTasks(uint256,uint256)({TASK})", ["offset", "limit"]),
        ("Filter by priority", "call", f"getTasksByPriority(uint8,uint256,uint256)({TASK})", ["priority 1-5", "offset", "limit"]),
        ("Filter by status", "call", f"getTasksByStatus(uint8,uint256,uint256)({TASK})", ["status 0/1/2", "offset", "limit"]),
        ("Add task", "send", "addTask(string,uint8)", ["title", "priority 1-5"]),
        ("Update task", "send", "updateTask(uint256,string,uint8,uint8)", ["id", "title", "priority 1-5", "status 0/1/2"]),
        ("Delete task", "send", "deleteTask(uint256)", ["id"]),
    ],
    "Voting": [
        ("Candidates (name, votes)", "call", "getCandidates()((string,uint256)[])", []),
        ("Vote", "send", "vote(uint256)", ["candidate id (0-based)"]),
        ("Has voted?", "call", "hasVoted(address)(bool)", ["voter"]),
        ("Ended?", "call", "ended()(bool)", []),
        ("Declare winner (owner)", "send", "declareWinner()", []),
    ],
    "UserRegistry": [
        ("Register", "send", "register(string)", ["username"]),
        ("Is registered?", "call", "isRegistered(address)(bool)", ["user"]),
        ("Get username", "call", "getUsername(address)(string)", ["user"]),
    ],
    "MessageWall": [
        ("Read wall (sender, username, text, timestamp)", "call", "getMessages()((address,string,string,uint256)[])", []),
        ("Post message (registered users)", "send", "post(string)", ["text"]),
    ],
    "Escrow": [
        ("State (0 Created, 1 Funded, 2 Released, 3 Refunded)", "call", "getState()(uint8)", []),
        ("Parties (buyer, seller, arbiter)", "call", "buyer()(address)", []),
        ("Deposit (buyer)", "pay", "deposit()", []),
        ("Release to seller (buyer/arbiter)", "send", "release()", []),
        ("Refund to buyer (seller/arbiter)", "send", "refund()", []),
    ],
}


def cast(*args):
    r = subprocess.run([foundry("cast"), *args, "--rpc-url", RPC], capture_output=True, text=True)
    if r.returncode == 0:
        return r.stdout.strip()
    err = (r.stdout or r.stderr).strip()  # with --json, cast writes errors to stdout
    if "execution reverted: " in err:
        err = err.split("execution reverted: ")[-1].split(", data:")[0]
    return "ERROR: " + err


def resolve(sig, args):
    """Address args also accept a user name, e.g. 'alice'."""
    types = sig[sig.index("(") + 1 : sig.index(")")].split(",")
    return [USERS[a][0] if t == "address" and a in USERS else a for t, a in zip(types, args)]


def run(contracts, me, key, contract, kind, sig, args):
    addr = contracts[contract]
    if contract == "Escrow" and sig.startswith("buyer"):
        return "\n".join(f"{p}: {cast('call', addr, f'{p}()(address)')}" for p in ("buyer", "seller", "arbiter"))
    if kind == "call":
        return cast("call", addr, sig, *args, "--from", me)
    extra = []
    if kind == "pay":
        extra = ["--value", input("  ETH amount (e.g. 0.5): ").strip() + "ether"]
    out = cast("send", addr, sig, *args, "--private-key", key, *extra, "--json")
    if out.startswith("ERROR"):
        return out
    receipt = json.loads(out)
    return ("OK" if receipt["status"] == "0x1" else "REVERTED") + ", tx " + receipt["transactionHash"]


def pick(title, options):
    print(f"\n{title}")
    for i, opt in enumerate(options, 1):
        print(f"  {i}) {opt}")
    choice = input("> ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(options):
        return int(choice) - 1
    return None  # anything else goes back


def node_up():
    return not cast("block-number").startswith("ERROR")


def ensure_node():
    if node_up():
        return
    if pick(f"anvil is not running on {RPC}.  [enter = quit]", ["Start anvil in the background"]) is None:
        sys.exit()
    port = str(urlparse(RPC).port or 8545)
    # New session so anvil outlives this terminal and other TUIs can share it.
    subprocess.Popen([foundry("anvil"), "--port", port], stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(50):
        time.sleep(0.2)
        if node_up():
            print(f"anvil started on port {port}. Stop it from the user menu.")
            return
    sys.exit("anvil did not start.")


def load_contracts():
    if not BROADCAST.exists():
        return None
    txs = json.loads(BROADCAST.read_text())["transactions"]
    contracts = {t["contractName"]: t["contractAddress"] for t in txs if t.get("contractName")}
    # A restarted anvil keeps the old broadcast file but has no code at those addresses.
    return contracts if cast("code", contracts["Escrow"]) not in ("0x", "") else None


def ensure_contracts():
    contracts = load_contracts()
    if contracts:
        return contracts
    print("Contracts not deployed on this node. Deploying...")
    r = subprocess.run([foundry("forge"), "script", "script/Deploy.s.sol", "--rpc-url", RPC, "--broadcast",
                        "--private-key", USERS["bob"][1]], cwd=HERE, capture_output=True, text=True)
    contracts = load_contracts()
    if not contracts:
        sys.exit("Deploy failed:\n" + r.stdout + r.stderr)
    return contracts


def stop_anvil():
    """Kills the local anvil process serving RPC's port (8545 when started without --port)."""
    port = str(urlparse(RPC).port or 8545)
    pids = subprocess.run(["pgrep", "-x", "anvil"], capture_output=True, text=True).stdout.split()
    stopped = False
    for pid in pids:
        args = subprocess.run(["ps", "-o", "args=", "-p", pid], capture_output=True, text=True).stdout.split()
        flag = next((f for f in ("--port", "-p") if f in args[:-1]), None)
        if (args[args.index(flag) + 1] if flag else "8545") == port:
            os.kill(int(pid), signal.SIGTERM)
            stopped = True
    print(f"anvil on port {port} stopped." if stopped else f"No local anvil process found on port {port}.")


def main():
    ensure_node()
    contracts = ensure_contracts()
    while True:
        options = [f"{n.title()} ({role})" for n, (_, _, role) in USERS.items()] + ["Stop anvil"]
        u = pick("== Choose a user ==  [enter = quit]", options)
        if u is None:
            return
        if u == len(USERS):
            return stop_anvil()
        name = list(USERS)[u]
        contract_menu(contracts, name, *USERS[name][:2])


def contract_menu(contracts, name, me, key):
    names = list(ACTIONS)
    while True:
        balance = cast("balance", me, "--ether")
        c = pick(f"== {name.title()} ({me}) | {balance} ETH ==  [enter = back]", names)
        if c is None:
            return
        contract = names[c]
        while True:
            actions = ACTIONS[contract]
            a = pick(f"-- {contract} ({contracts[contract]}) --  [enter = back]", [x[0] for x in actions])
            if a is None:
                break
            _, kind, sig, prompts = actions[a]
            args = resolve(sig, [input(f"  {p}: ").strip() for p in prompts])
            print(run(contracts, me, key, contract, kind, sig, args))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
