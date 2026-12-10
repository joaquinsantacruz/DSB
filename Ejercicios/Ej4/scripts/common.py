"""Shared helpers for the Ej4 Brownie scripts: commit hash, secret storage, deployment lookup, accounts.

Run the scripts with `brownie run scripts/<name>.py main <args> --network <network>`.
"""
import json
import os
import secrets as _secrets
from pathlib import Path

from brownie import SealedBidAuction, accounts, config, network, web3
from eth_abi import encode
from eth_utils import keccak

ROOT = Path(__file__).resolve().parent.parent
ROLES = ["seller", "alice", "bob", "carol"]  # local node: accounts[0..3]
STAGES = ["not started", "commit", "reveal", "finalize / withdraw"]


def commitment_hash(chain_id, contract, bidder, bid, secret):
    """keccak256(abi.encode(uint256 chainId, address contract, address bidder, uint256 bid, bytes32 secret))."""
    return keccak(encode(["uint256", "address", "address", "uint256", "bytes32"],
                         [chain_id, str(contract), str(bidder), bid, secret]))


def new_secret():
    return _secrets.token_bytes(32)


def is_local():
    return network.show_active() in ("development", "anvil")


def setup_gas():
    """`development` assumes base_fee 0; a node started with a base fee needs an explicit gas price."""
    if is_local() and web3.eth.get_block("latest").get("baseFeePerGas"):
        network.gas_price("20 gwei")


def account_for(role):
    """Local: seller=accounts[0], alice=1, bob=2, carol=3. Live: key from PRIVATE_KEY_<ROLE> (or PRIVATE_KEY)."""
    role = role.lower()
    if role not in ROLES:
        raise SystemExit(f"Unknown role '{role}'. Use one of {ROLES}.")
    if is_local():
        return accounts[ROLES.index(role)]
    key = os.environ.get(f"PRIVATE_KEY_{role.upper()}") or os.environ.get("PRIVATE_KEY")
    if not key:
        raise SystemExit(f"Set PRIVATE_KEY_{role.upper()} (or PRIVATE_KEY) in .env for live networks.")
    return accounts.add(key)


def recipient(value, default):
    """Resolve a recipient: empty -> default, role name -> its account address, otherwise an address."""
    if not value:
        return str(default)
    return str(account_for(value)) if value.lower() in ROLES else value


# ---- deployments ---------------------------------------------------------------------------------
def deployment_file():
    return ROOT / "deployments" / f"{network.show_active()}.json"


def save_deployment(contract, params):
    f = deployment_file()
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps({"address": contract.address, "chainId": web3.eth.chain_id,
                             "deployTx": contract.tx.txid, **params}, indent=2))


def load_address():
    f = deployment_file()
    if not f.exists():
        raise SystemExit(f"No deployment for '{network.show_active()}'. Run scripts/deploy.py first.")
    return json.loads(f.read_text())["address"]


def deployed():
    """True when a deployment exists for the active network and the address has code."""
    f = deployment_file()
    return f.exists() and web3.eth.get_code(json.loads(f.read_text())["address"]) not in (b"", "0x")


def get_auction():
    return SealedBidAuction.at(load_address())


# ---- secrets -------------------------------------------------------------------------------------
def secret_file(auction, bidder):
    return ROOT / "secrets" / network.show_active() / auction.address / f"{bidder}.json"


def save_secret(auction, bidder, bid, secret):
    f = secret_file(auction, bidder)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"bid": int(bid), "secret": "0x" + secret.hex()}))
    f.chmod(0o600)


def load_secret(auction, bidder):
    f = secret_file(auction, bidder)
    if not f.exists():
        raise SystemExit(f"No saved secret for {bidder} ({f}). It is only created by scripts/commit.py.")
    d = json.loads(f.read_text())
    return d["bid"], bytes.fromhex(d["secret"][2:])
