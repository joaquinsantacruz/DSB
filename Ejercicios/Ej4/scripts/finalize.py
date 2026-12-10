"""Finalize the auction (anyone, once). Usage: brownie run scripts/finalize.py main [role] --network <network>"""
from scripts.common import account_for, get_auction, setup_gas


def main(role="alice"):
    setup_gas()
    auction = get_auction()
    auction.finalize({"from": account_for(role)})
    winner, bid, has_bids = auction.award()
    print(f"Finalized. Winner: {winner if has_bids else 'none (no valid bids)'}, winning bid: {bid} wei")
