import itertools

import pytest
from brownie import accounts

from conftest import D, goto

# (account index, bid or None if it never reveals). Index 0 is the seller.
SCENARIOS = {
    "winner_and_penalty": [(1, 3), (2, 9), (3, None), (4, 9), (5, 1)],
    "all_reveal": [(1, 2), (2, 4), (3, 6)],
    "nobody_reveals": [(1, None), (2, None), (3, None)],
    "winner_pays_all": [(1, D), (2, D), (3, 1)],
}


def settle(auction, helpers, t, scenario):
    goto(t.start)
    for i, bid in scenario:
        helpers.commit(accounts[i], bid or 1)
    goto(t.commit_end)
    for i, bid in scenario:
        if bid:
            helpers.reveal(accounts[i])
    goto(t.reveal_end)
    auction.finalize()
    return [accounts[i] for i, _ in scenario]


def totals(auction, people):
    entitled = sum(auction.entitlementOf(p) for p in people) + auction.sellerEntitlement()
    withdrawn = sum(auction.withdrawnOf(p) for p in people) + auction.sellerWithdrawn()
    pending = sum(auction.withdrawableOf(p) for p in people) + auction.sellerWithdrawable()
    return entitled, withdrawn, pending


@pytest.mark.parametrize("name", SCENARIOS)
def test_entitlements_sum_to_total_deposits(auction, helpers, t, name):
    people = settle(auction, helpers, t, SCENARIOS[name])
    entitled, withdrawn, pending = totals(auction, people)
    assert entitled == auction.commitCount() * D == auction.balance()
    assert withdrawn == 0 and pending == entitled


@pytest.mark.parametrize("order", ["forward", "reverse", "seller_first", "seller_last"])
def test_withdrawals_in_any_order_conserve_total(auction, helpers, t, seller, order):
    people = settle(auction, helpers, t, SCENARIOS["winner_and_penalty"])
    claimants = [p for p in people if auction.withdrawableOf(p) > 0]
    if order == "reverse":
        claimants.reverse()
    actions = [("p", p) for p in claimants]
    if order == "seller_first":
        actions.insert(0, ("s", seller))
    elif order == "seller_last" or order in ("forward", "reverse"):
        actions.append(("s", seller))
    total = auction.commitCount() * D
    for kind, who in actions:
        to = accounts.add()
        (auction.withdraw if kind == "p" else auction.withdrawSeller)(to, {"from": who})
        entitled, withdrawn, pending = totals(auction, people)
        assert entitled == total  # entitlements are immutable once finalized
        assert withdrawn + pending == total  # moved from pending to withdrawn
        assert auction.balance() == pending  # the contract holds exactly what is still owed
    assert auction.balance() == 0 and withdrawn == total


def test_partial_withdrawals_leave_others_untouched(auction, helpers, t, seller):
    people = settle(auction, helpers, t, SCENARIOS["winner_and_penalty"])
    before = {p: auction.withdrawableOf(p) for p in people}
    auction.withdraw(people[0], {"from": people[0]})
    for p in people[1:]:
        assert auction.withdrawableOf(p) == before[p]
    assert totals(auction, people)[1:] == (D, auction.commitCount() * D - D)
