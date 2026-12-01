#!/usr/bin/env python3
"""Minimal terminal UI for the Ej1 Bitcoin testnet scripts.

Usage: python3 tui.py
Offers to create the repo's .venv and install requirements.txt if `cryptos` is missing,
then lets you generate or restore a wallet and run balance.py / send.py on it.
There is no local node: every action talks to public testnet3 servers.
"""
import subprocess
import sys
import venv
from pathlib import Path

HERE = Path(__file__).parent
VENV = HERE.parents[1] / ".venv"
PY = str(VENV / "bin/python")


def script(name, *args):
    r = subprocess.run([PY, str(HERE / name), *args], capture_output=True, text=True)
    if r.returncode == 0:
        return r.stdout.strip()
    # cryptos picks a random server and some are offline: retrying usually works.
    return "ERROR: " + (r.stderr.strip().splitlines() or ["unknown"])[-1] + "  (retry if it is a timeout)"


def pick(title, options):
    print(f"\n{title}")
    for i, opt in enumerate(options, 1):
        print(f"  {i}) {opt}")
    choice = input("> ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(options):
        return int(choice) - 1
    return None  # anything else goes back


def ensure_deps():
    if Path(PY).exists() and subprocess.run([PY, "-c", "import cryptos"], capture_output=True).returncode == 0:
        return
    if pick(f"cryptos is not installed in {VENV}.  [enter = quit]", ["Create .venv and install requirements.txt"]) is None:
        sys.exit()
    if not Path(PY).exists():
        venv.create(VENV, with_pip=True)
    # Explicit index: a global pip config may point to a private one.
    r = subprocess.run([PY, "-m", "pip", "install", "-q", "--index-url", "https://pypi.org/simple",
                        "-r", str(HERE / "requirements.txt")])
    if r.returncode:
        sys.exit("pip install failed.")


def wallet_menu(seed):
    actions = ["Balances (balance.py)", "Send 546 sat from addr1 to addr2 (send.py)"]
    while True:
        a = pick(f"== Wallet {' '.join(seed.split()[:2])} ... ==  [enter = back]", actions)
        if a is None:
            return
        if a == 0:
            print(script("balance.py", seed))
        elif input("  Send 546 sat on testnet? [y/N] ").strip().lower() == "y":
            out = script("send.py", seed)
            print(out)
            if not out.startswith("ERROR"):
                # cryptos returns a txid even for rejected broadcasts.
                print("Check it on https://mempool.space/testnet/tx/<txid>")


def main():
    ensure_deps()
    while True:
        m = pick("== Ej1: Bitcoin testnet wallet ==  [enter = quit]",
                 ["Generate a new wallet (wallet.py)", "Restore a wallet from its seed"])
        if m is None:
            return
        if m == 0:
            out = script("wallet.py")
            print(out)
            if out.startswith("ERROR"):
                continue
            print("Write down the seed and fund addr1 from a testnet3 faucet, e.g. https://coinfaucet.eu/en/btc-testnet/")
            seed = out.splitlines()[0].removeprefix("seed: ")
        else:
            seed = " ".join(input("  seed words: ").split())
            if not seed:
                continue
        wallet_menu(seed)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
