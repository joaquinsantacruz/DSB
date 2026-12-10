import pytest
from brownie import RejectingReceiver, ReentrantAttacker, accounts

from conftest import D, commitment, goto, rv
from brownie import chain


def test_participant_rejecting_eth_does_not_block_others(auction, helpers, t, alice, seller):
    rej = RejectingReceiver.deploy({"from": alice})
    secret = b"\x05" * 32
    goto(t.start)
    rej.commit(auction, commitment(chain.id, auction, rej, 4, secret), {"from": alice, "value": D})
    helpers.commit(alice, 8)
    goto(t.commit_end)
    rej.reveal(auction, 4, secret, {"from": alice})
    helpers.reveal(alice)
    goto(t.reveal_end)
    auction.finalize()
    assert auction.entitlementOf(rej) == D

    with rv("TransferFailed"):  # sending to itself fails and the whole tx reverts
        rej.withdraw(auction, rej, {"from": alice})
    assert auction.withdrawableOf(rej) == D and auction.withdrawnOf(rej) == 0 and auction.balance() == 2 * D

    auction.withdraw(alice, {"from": alice})  # others are not blocked
    auction.withdrawSeller(seller, {"from": seller})
    to = accounts.add()
    rej.withdraw(auction, to, {"from": alice})  # and the rejecting account recovers via another recipient
    assert to.balance() == D and auction.withdrawableOf(rej) == 0


def test_seller_contract_rejecting_eth_can_redirect(helpers, t, alice):
    from brownie import SealedBidAuction
    rej = RejectingReceiver.deploy({"from": alice})
    start = chain[-1].timestamp + 100
    a = SealedBidAuction.deploy(rej, "lot", D, start, start + 100, start + 200, {"from": alice})
    secret = b"\x06" * 32
    goto(start)
    a.commit(commitment(chain.id, a, alice, 5, secret), {"from": alice, "value": D})
    goto(start + 100)
    a.reveal(5, secret, {"from": alice})
    goto(start + 200)
    a.finalize()
    with rv("TransferFailed"):
        rej.withdrawSeller(a, rej, {"from": alice})
    assert a.sellerWithdrawable() == 5
    to = accounts.add()
    rej.withdrawSeller(a, to, {"from": alice})
    assert to.balance() == 5


@pytest.fixture
def attacker_setup(auction, t, alice, bob, helpers):
    atk = ReentrantAttacker.deploy({"from": alice})
    secret = b"\x09" * 32
    goto(t.start)
    atk.commit(auction, commitment(chain.id, auction, atk, 4, secret), {"from": alice, "value": D})
    helpers.commit(bob, 6)  # an honest participant whose funds must stay safe
    goto(t.commit_end)
    atk.reveal(4, secret, {"from": alice})
    helpers.reveal(bob)
    goto(t.reveal_end)
    auction.finalize()
    return atk


def test_reentrancy_is_blocked_and_pays_once(auction, attacker_setup, bob):
    atk = attacker_setup
    atk.attack({"from": accounts[1]})
    assert atk.reentryAttempted() and not atk.reentrySucceeded()
    assert atk.balance() == D  # paid exactly once
    assert auction.withdrawableOf(atk) == 0
    assert auction.balance() == D  # bob's deposit (minus nothing) and seller's share intact: 2D - D = D
    assert auction.withdrawableOf(bob) == D - 6


def test_reentrancy_strict_mode_reverts_whole_withdrawal(auction, attacker_setup):
    atk = attacker_setup
    atk.setStrict(True, {"from": accounts[1]})
    with rv("TransferFailed"):
        atk.attack({"from": accounts[1]})
    assert auction.withdrawableOf(atk) == D and auction.balance() == 2 * D
