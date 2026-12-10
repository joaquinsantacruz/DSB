"""Query the auction. Usage: brownie run scripts/status.py main [role] --network <network>"""
from brownie import web3

from scripts.common import STAGES, account_for, get_auction


def main(role=""):
    a = get_auction()
    _, item, deposit, start, commit_end, reveal_end = a.config()
    print(f"Auction {a.address} | item: {item}")
    print(f"seller {a.seller()} | deposit {deposit} wei")
    print(f"start {start} | commit until {commit_end} | reveal until {reveal_end}")
    print(f"stage: {STAGES[a.stage()]} | commitments {a.commitCount()} | valid reveals {a.validRevealCount()}")
    if a.finalized():
        winner, bid, has = a.award()
        print(f"award: {winner if has else 'no valid bids'} | winning bid {bid} wei")
        print(f"seller entitlement {a.sellerEntitlement()} | withdrawn {a.sellerWithdrawn()} | pending {a.sellerWithdrawable()}")
    else:
        print("not finalized")
    if role:
        who = account_for(role)
        h, order, revealed, bid = a.commitmentOf(who)
        print(f"{role} ({who}): order {order}, revealed {revealed}, bid {bid}, entitlement {a.entitlementOf(who)}, "
              f"withdrawn {a.withdrawnOf(who)}, withdrawable {a.withdrawableOf(who)}")
