import pytest
from brownie import ZERO_ADDRESS, accounts

from conftest import D, goto, rv


@pytest.fixture
def settled(auction, helpers, t, alice, bob, carol):
    """alice bids 3 and bob 9 (winner); carol commits but never reveals."""
    goto(t.start)
    helpers.commit(alice, 3)
    helpers.commit(bob, 9)
    helpers.commit(carol, 5)
    goto(t.commit_end)
    helpers.reveal(alice)
    helpers.reveal(bob)
    goto(t.reveal_end)
    auction.finalize()
    return auction


def fresh():
    return accounts.add()


def test_entitlements(settled, alice, bob, carol, seller):
    assert settled.entitlementOf(alice) == D
    assert settled.entitlementOf(bob) == D - 9  # winner
    assert settled.entitlementOf(carol) == 0  # penalty
    assert settled.sellerEntitlement() == 9 + D  # winning bid + carol's forfeited deposit


def test_participant_and_seller_withdraw(settled, alice, bob, carol, seller):
    to = fresh()
    tx = settled.withdraw(to, {"from": alice})
    assert to.balance() == D and settled.withdrawableOf(alice) == 0 and settled.withdrawnOf(alice) == D
    ev = tx.events["Withdrawn"]
    assert (ev["account"], ev["to"], ev["amount"]) == (alice, to, D)
    s_to = fresh()
    settled.withdrawSeller(s_to, {"from": seller})
    assert s_to.balance() == 9 + D and settled.sellerWithdrawn() == 9 + D
    settled.withdraw(bob, {"from": bob})
    assert settled.balance() == 0


def test_penalised_participant_cannot_withdraw(settled, carol):
    with rv("NothingToWithdraw"):
        settled.withdraw(carol, {"from": carol})


def test_double_withdrawals_revert(settled, alice, seller):
    settled.withdraw(alice, {"from": alice})
    with rv("NothingToWithdraw"):
        settled.withdraw(alice, {"from": alice})
    settled.withdrawSeller(seller, {"from": seller})
    with rv("NothingToWithdraw"):
        settled.withdrawSeller(seller, {"from": seller})


def test_unauthorised_calls(settled, alice, bob, seller):
    with rv("NotSeller"):
        settled.withdrawSeller(alice, {"from": alice})
    with rv("NotSeller"):
        settled.withdrawSeller(alice, {"from": bob})
    outsider = accounts[7]
    with rv("NothingToWithdraw"):  # not a participant: no entitlement
        settled.withdraw(outsider, {"from": outsider})
    with rv("NothingToWithdraw"):  # the seller is not a participant
        settled.withdraw(seller, {"from": seller})


def test_zero_address_recipient(settled, alice, seller):
    with rv("ZeroAddress"):
        settled.withdraw(ZERO_ADDRESS, {"from": alice})
    with rv("ZeroAddress"):
        settled.withdrawSeller(ZERO_ADDRESS, {"from": seller})
    assert settled.withdrawableOf(alice) == D


def test_winner_bidding_exactly_deposit_has_nothing_to_withdraw(auction, helpers, t, alice, bob, seller):
    goto(t.start)
    helpers.commit(alice, D)
    helpers.commit(bob, 5)
    goto(t.commit_end)
    helpers.reveal(alice)
    helpers.reveal(bob)
    goto(t.reveal_end)
    auction.finalize()
    assert tuple(auction.award())[:2] == (alice, D)
    assert auction.entitlementOf(alice) == 0
    with rv("NothingToWithdraw"):
        auction.withdraw(alice, {"from": alice})
    auction.withdraw(bob, {"from": bob})
    auction.withdrawSeller(seller, {"from": seller})
    assert auction.balance() == 0


def test_loser_with_no_winner_penalty_flow(auction, helpers, t, alice, seller):
    goto(t.start)
    helpers.commit(alice, 4)
    goto(t.reveal_end)  # never revealed
    auction.finalize()
    assert auction.sellerEntitlement() == D
    auction.withdrawSeller(seller, {"from": seller})
    assert auction.balance() == 0
