#!/usr/bin/env python3
"""Minimal terminal UI for the Ej3 Web3.py scripts against the Ej2 contracts on a local anvil node.

Usage: python3 tui.py   (one terminal per user; use a separate one for "Listen to events")
Offers to create the repo's .venv and install requirements.txt if web3 is missing, to start
anvil in the background if it is not running, and deploys Ej2's script/Deploy.s.sol if the
contracts are missing. Then pick a user, a contract and an action: each action runs one Ej3 script.
Requires Foundry (anvil, forge).
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import venv
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

RPC = os.environ.get("RPC_URL", "http://127.0.0.1:8545")
HERE = Path(__file__).parent
SCRIPTS = HERE / "scripts"
EJ2 = HERE.parent / "Ej2"
BROADCAST = EJ2 / "broadcast/Deploy.s.sol/31337/run-latest.json"
VENV = HERE.parents[1] / ".venv"
PY = str(VENV / "bin/python")

# Same users as Ej2/tui.py: (address, role). Bob (anvil account 0) is the deployer.
USERS = {
    "alice": ("0x70997970C51812dc3A010C7d01b50e0d17dc79C8", "Escrow seller"),
    "bob": ("0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266", "owner of Counter, PersonalWallet and Voting; Escrow buyer"),
    "carol": ("0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC", "Escrow arbiter"),
}
BOB_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"

# menu entry -> (script, [(label, subcommand, arg prompts)]). "Listen to events" is added to each.
ACTIONS = {
    "ContactBook": ("contact_book.py", [
        ("List my contacts", "list-contacts", []),
        ("Get contact", "get-contact", ["wallet (address or user)"]),
        ("Add contact", "add-contact", ["wallet", "name", "phone", "email"]),
        ("Update contact", "update-contact", ["wallet", "name", "phone", "email"]),
        ("Remove contact", "remove-contact", ["wallet"]),
    ]),
    "Counter": ("counter.py", [
        ("Get count", "get-count", []),
        ("Increment", "increment", []),
        ("Decrement", "decrement", []),
        ("Is whitelisted?", "is-whitelisted", ["account"]),
        ("Add to whitelist (owner)", "add-to-whitelist", ["account"]),
        ("Remove from whitelist (owner)", "remove-from-whitelist", ["account"]),
        ("Get owner", "get-owner", []),
    ]),
    "PersonalWallet": ("personal_wallet.py", [
        ("Get balance", "get-balance", []),
        ("Deposit", "deposit", ["amount in ETH"]),
        ("Withdraw (owner)", "withdraw", ["amount in ETH"]),
        ("Get owner", "get-owner", []),
    ]),
    "TodoList": ("todo_list.py", [
        ("List my tasks", "list-tasks", ["offset (default 0)", "limit (default 10)"]),
        ("Filter by priority", "list-tasks-by-priority", ["priority 1-5", "offset (default 0)", "limit (default 10)"]),
        ("Filter by status", "list-tasks-by-status", ["status Pending/InProgress/Completed", "offset (default 0)", "limit (default 10)"]),
        ("Add task", "add-task", ["title", "priority 1-5"]),
        ("Update task", "update-task", ["id", "title", "priority 1-5", "status Pending/InProgress/Completed"]),
        ("Delete task", "delete-task", ["id"]),
    ]),
    "Voting": ("voting.py", [
        ("Candidates (id, name, votes)", "get-candidates", []),
        ("Vote", "vote-candidate", ["candidate id (0-based)"]),
        ("Has voted?", "has-voted", ["voter"]),
        ("Ended?", "is-ended", []),
        ("Owner", "get-owner", []),
        ("Declare winner (owner)", "declare-winner", []),
    ]),
    "UserRegistry + MessageWall": ("user_registry_wall.py", [
        ("Register", "register-user", ["username"]),
        ("Is registered?", "is-registered", ["address or user"]),
        ("Get username", "get-username", ["address or user"]),
        ("Post message (registered users)", "post-message", ["text"]),
        ("Read wall", "get-messages", []),
        ("Registry address used by the wall", "get-registry", []),
    ]),
    "Escrow": ("escrow.py", [
        ("State", "get-state", []),
        ("Parties (buyer, seller, arbiter)", "get-parties", []),
        ("Deposit (buyer)", "deposit", ["amount in ETH"]),
        ("Release to seller (buyer/arbiter)", "release", []),
        ("Refund to buyer (seller/arbiter)", "refund", []),
    ]),
}


def foundry(tool):
    return shutil.which(tool) or str(Path.home() / ".foundry/bin" / tool)


def rpc(method, *params):
    """JSON-RPC call; returns the result or None if the node is unreachable or errors."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": list(params)}).encode()
    try:
        with urlopen(Request(RPC, body, {"Content-Type": "application/json"}), timeout=3) as r:
            return json.load(r).get("result")
    except OSError:
        return None


def pick(title, options):
    print(f"\n{title}")
    for i, opt in enumerate(options, 1):
        print(f"  {i}) {opt}")
    choice = input("> ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(options):
        return int(choice) - 1
    return None  # anything else goes back


def ensure_deps():
    if Path(PY).exists() and subprocess.run([PY, "-c", "import web3"], capture_output=True).returncode == 0:
        return
    if pick(f"web3 is not installed in {VENV}.  [enter = quit]", ["Create .venv and install requirements.txt"]) is None:
        sys.exit()
    if not Path(PY).exists():
        venv.create(VENV, with_pip=True)
    # Explicit index: a global pip config may point to a private one.
    r = subprocess.run([PY, "-m", "pip", "install", "-q", "--index-url", "https://pypi.org/simple",
                        "-r", str(HERE / "requirements.txt")])
    if r.returncode:
        sys.exit("pip install failed.")


def node_up():
    return rpc("eth_blockNumber") is not None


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


def deployed():
    if not BROADCAST.exists():
        return False
    txs = json.loads(BROADCAST.read_text())["transactions"]
    escrow = next((t["contractAddress"] for t in txs if t.get("contractName") == "Escrow"), None)
    # A restarted anvil keeps the old broadcast file but has no code at those addresses.
    return bool(escrow) and rpc("eth_getCode", escrow, "latest") not in (None, "0x")


def ensure_contracts():
    if deployed():
        return
    print("Ej2 contracts not deployed on this node. Deploying...")
    r = subprocess.run([foundry("forge"), "script", "script/Deploy.s.sol", "--rpc-url", RPC, "--broadcast",
                        "--private-key", BOB_KEY], cwd=EJ2, capture_output=True, text=True)
    if not deployed():
        sys.exit("Deploy failed:\n" + r.stdout + r.stderr)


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


def script(user, name, *args):
    r = subprocess.run([PY, str(SCRIPTS / name), "--user", user, *args], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def listen(name, past):
    """Runs the script's listener in the foreground until Ctrl-C."""
    p = subprocess.Popen([PY, str(SCRIPTS / name), "listen", *(["--past"] if past else [])])
    try:
        p.wait()
    except KeyboardInterrupt:  # the child got the same SIGINT and exits on its own
        p.wait()


def main():
    ensure_deps()
    ensure_node()
    ensure_contracts()
    while True:
        options = [f"{n.title()} ({role})" for n, (_, role) in USERS.items()] + ["Stop anvil"]
        u = pick("== Choose a user ==  [enter = quit]", options)
        if u is None:
            return
        if u == len(USERS):
            return stop_anvil()
        contract_menu(list(USERS)[u])


def contract_menu(user):
    names = list(ACTIONS)
    address = USERS[user][0]
    while True:
        wei = rpc("eth_getBalance", address, "latest")
        balance = f"{int(wei, 16) / 10**18:.4f}" if wei else "?"
        c = pick(f"== {user.title()} ({address}) | {balance} ETH ==  [enter = back]", names)
        if c is None:
            return
        name = names[c]
        file, actions = ACTIONS[name]
        labels = [a[0] for a in actions] + ["Listen to events (Ctrl-C to stop)", "Print past events, then listen"]
        while True:
            a = pick(f"-- {name} --  [enter = back]", labels)
            if a is None:
                break
            if a >= len(actions):
                listen(file, past=a == len(actions) + 1)
                continue
            _, sub, prompts = actions[a]
            args = [input(f"  {p}: ").strip() for p in prompts]
            while args and not args[-1]:  # blank optional answers: let the script defaults apply
                args.pop()
            print(script(user, file, sub, *args))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
