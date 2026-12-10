"""Reveal the saved bid. Usage: brownie run scripts/reveal.py main <role> --network <network>"""
from scripts.common import account_for, get_auction, load_secret, setup_gas


def main(role):
    setup_gas()
    who, auction = account_for(role), get_auction()
    bid, secret = load_secret(auction, who)
    auction.reveal(bid, secret, {"from": who})
    print(f"{role} revealed bid {bid} wei")
