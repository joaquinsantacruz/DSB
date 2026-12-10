import pytest
from brownie import ZERO_ADDRESS

from conftest import D, goto, rv


def run(auction, helpers, t, bids, reveal_order=None):
    """bids: list of (account, bid) committed in order; reveals in `reveal_order` (default same order)."""
    goto(t.start)
    for who, bid in bids:
        helpers.commit(who, bid)
    goto(t.commit_end)
    for who in reveal_order or [w for w, _ in bids]:
        helpers.reveal(who)
    goto(t.reveal_end)


def test_highest_bid_wins(auction, helpers, t, alice, bob, carol):
    run(auction, helpers, t, [(alice, 3), (bob, 9), (carol, 5)])
    tx = auction.finalize({"from": carol})  # third party
    assert tuple(auction.award()) == (bob, 9, True)
    ev = tx.events["Finalized"]
    assert (ev["winner"], ev["winningBid"], ev["commitCount"], ev["validRevealCount"]) == (bob, 9, 3, 3)
    assert auction.winner() == bob and auction.winningBid() == 9 and auction.finalized()


def test_tie_earliest_commit_wins_even_if_revealed_last(auction, helpers, t, alice, bob, carol):
    # commit order: alice, bob, carol. Reveal order inverted: carol, bob, alice.
    run(auction, helpers, t, [(alice, 7), (bob, 7), (carol, 7)], reveal_order=[carol, bob, alice])
    auction.finalize({"from": bob})
    assert auction.award()[0] == alice


def test_tie_lower_order_revealed_first_then_higher_order_loses(auction, helpers, t, alice, bob):
    run(auction, helpers, t, [(alice, 7), (bob, 7)])
    auction.finalize()
    assert auction.award()[0] == alice


def test_finalize_twice_reverts(auction, helpers, t, alice, bob):
    run(auction, helpers, t, [(alice, 7)])
    auction.finalize({"from": bob})
    with rv("AlreadyFinalized"):
        auction.finalize({"from": alice})
    with rv("AlreadyFinalized"):
        auction.finalize({"from": bob})


def test_no_commitments(auction, t, alice, seller):
    goto(t.reveal_end)
    tx = auction.finalize({"from": alice})
    assert tuple(auction.award()) == (ZERO_ADDRESS, 0, False)
    assert tx.events["Finalized"]["commitCount"] == 0
    assert auction.sellerEntitlement() == 0
    with rv("NothingToWithdraw"):
        auction.withdrawSeller(seller, {"from": seller})


def test_no_valid_reveals_all_deposits_to_seller(auction, helpers, t, alice, bob, seller):
    goto(t.start)
    helpers.commit(alice, 5)
    helpers.commit(bob, D + 1)  # invalid bid, can never reveal validly
    goto(t.commit_end)
    with rv("InvalidBid"):
        helpers.reveal(bob)
    goto(t.reveal_end)
    auction.finalize()
    assert tuple(auction.award()) == (ZERO_ADDRESS, 0, False)
    assert auction.sellerEntitlement() == 2 * D
    for who in (alice, bob):
        assert auction.entitlementOf(who) == 0
        with rv("NothingToWithdraw"):
            auction.withdraw(who, {"from": who})


def test_events_rebuild_participants_order_and_result(auction, helpers, t, alice, bob):
    goto(t.start)
    t1 = helpers.commit(alice, 4)
    t2 = helpers.commit(bob, 6)
    goto(t.commit_end)
    t3 = helpers.reveal(bob)
    goto(t.reveal_end)
    t4 = auction.finalize()
    assert [(e["bidder"], e["order"]) for e in (t1.events["Committed"], t2.events["Committed"])] == [(alice, 1), (bob, 2)]
    assert t3.events["Revealed"]["bid"] == 6
    assert t4.events["Finalized"]["winner"] == bob
    assert "bid" not in t1.events["Committed"] and "secret" not in t1.events["Committed"]
