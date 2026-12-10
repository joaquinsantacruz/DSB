"""Withdraw funds. Usage: brownie run scripts/withdraw.py main <role> [recipient] --network <network>

The seller role uses withdrawSeller, any other role uses withdraw. <recipient> is an address or a role
name; it defaults to the caller.
"""
from scripts.common import account_for, get_auction, recipient, setup_gas


def main(role, to=""):
    setup_gas()
    who, auction = account_for(role), get_auction()
    to = recipient(to, who)
    if role.lower() == "seller":
        auction.withdrawSeller(to, {"from": who})
    else:
        auction.withdraw(to, {"from": who})
    print(f"{role} withdrew to {to}")
