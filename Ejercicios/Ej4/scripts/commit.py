"""Commit a sealed bid. Usage: brownie run scripts/commit.py main <role> <bid> --network <network>

<bid> is in wei, or with a unit, e.g. "0.5 ether". The bid and a fresh random 32-byte secret are saved
under secrets/ (gitignored) BEFORE sending: without them the bid cannot be revealed. Only the hash goes on-chain.
"""
from brownie import chain, web3
from brownie.convert import Wei

from scripts.common import account_for, commitment_hash, get_auction, load_secret, new_secret, save_secret, secret_file, setup_gas


def main(role, bid):
    setup_gas()
    who, auction, bid = account_for(role), get_auction(), Wei(bid)
    if auction.commitmentOf(who)[1] != 0:
        raise SystemExit(f"{role} already has a commitment; the saved secret is kept at {secret_file(auction, who)}.")
    secret = new_secret()
    save_secret(auction, who, bid, secret)
    h = commitment_hash(web3.eth.chain_id, auction.address, who.address, int(bid), secret)
    tx = auction.commit(h, {"from": who, "value": auction.deposit()})
    print(f"{role} committed (order {tx.events['Committed']['order']}); secret saved in {secret_file(auction, who)}")
