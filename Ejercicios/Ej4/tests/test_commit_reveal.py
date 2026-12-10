import brownie
import pytest
from brownie import chain

from conftest import D, goto, rv


@pytest.fixture
def commit_stage(t):
    goto(t.start)


def test_commit_stores_hash_and_order(auction, helpers, commit_stage, alice, bob):
    tx = helpers.commit(alice, 7)
    helpers.commit(bob, 8)
    h, order, revealed, bid = auction.commitmentOf(alice)
    assert order == 1 and not revealed and bid == 0 and h == "0x" + helpers.hash_for(alice, 7, helpers.secrets[str(alice)][1]).hex()
    assert auction.commitmentOf(bob)[1] == 2
    assert auction.commitCount() == 2
    assert auction.balance() == 2 * D
    ev = tx.events["Committed"]
    assert ev["bidder"] == alice and ev["order"] == 1
    assert "bid" not in ev and "secret" not in ev


def test_second_commit_reverts_and_cannot_replace(auction, helpers, commit_stage, alice):
    helpers.commit(alice, 7)
    before = auction.commitmentOf(alice)
    with rv("AlreadyCommitted"):
        helpers.commit(alice, 9)
    assert auction.commitmentOf(alice) == before and auction.commitCount() == 1


@pytest.mark.parametrize("value", [0, D - 1, D + 1])
def test_wrong_deposit(auction, commit_stage, alice, value):
    with rv("WrongDeposit"):
        auction.commit(b"\x01" * 32, {"from": alice, "value": value})


def test_seller_cannot_commit(auction, helpers, commit_stage, seller):
    with rv("SellerCannotBid"):
        helpers.commit(seller, 1)


def test_reveal_valid(auction, helpers, t, alice):
    goto(t.start)
    helpers.commit(alice, 5)
    goto(t.commit_end)
    tx = helpers.reveal(alice)
    assert auction.commitmentOf(alice)[2] is True and auction.commitmentOf(alice)[3] == 5
    assert auction.validRevealCount() == 1
    assert tx.events["Revealed"]["bid"] == 5 and tx.events["Revealed"]["order"] == 1


@pytest.fixture
def committed(auction, helpers, t, alice):
    goto(t.start)
    helpers.commit(alice, 5)
    goto(t.commit_end)
    return helpers.secrets[str(alice)]


def test_reveal_without_commitment(auction, committed, bob):
    with rv("NoCommitment"):
        auction.reveal(5, committed[1], {"from": bob})


def test_reveal_wrong_secret_bid_or_sender(auction, committed, alice, bob):
    bid, secret = committed
    with rv("InvalidReveal"):
        auction.reveal(bid, b"\x99" * 32, {"from": alice})
    with rv("InvalidReveal"):
        auction.reveal(bid + 1, secret, {"from": alice})
    assert auction.validRevealCount() == 0


def test_sender_mismatch_cannot_reuse_hash(auction, helpers, t, alice, bob):
    """Bob copies Alice's commitment hash: he can never reveal it (the sender is part of the hash)."""
    goto(t.start)
    helpers.commit(alice, 5)
    h = auction.commitmentOf(alice)[0]
    auction.commit(h, {"from": bob, "value": D})
    goto(t.commit_end)
    bid, secret = helpers.secrets[str(alice)]
    with rv("InvalidReveal"):
        auction.reveal(bid, secret, {"from": bob})
    helpers.reveal(alice)  # Alice is unaffected


def test_hash_bound_to_chain_and_contract(auction, t, alice, bob):
    from conftest import commitment
    goto(t.start)
    secret = b"\x07" * 32
    wrong_chain = commitment(chain.id + 1, auction, alice, 5, secret)
    wrong_contract = commitment(chain.id, bob, bob, 5, secret)  # any address other than the auction
    auction.commit(wrong_chain, {"from": alice, "value": D})
    auction.commit(wrong_contract, {"from": bob, "value": D})
    goto(t.commit_end)
    with rv("InvalidReveal"):
        auction.reveal(5, secret, {"from": alice})
    with rv("InvalidReveal"):
        auction.reveal(5, secret, {"from": bob})


def test_bid_zero_and_above_deposit(auction, helpers, t, alice, bob):
    goto(t.start)
    helpers.commit(alice, 0)
    helpers.commit(bob, D + 1)
    goto(t.commit_end)
    with rv("InvalidBid"):
        helpers.reveal(alice)
    with rv("InvalidBid"):
        helpers.reveal(bob)
    assert auction.validRevealCount() == 0


def test_double_reveal(auction, committed, helpers, alice):
    helpers.reveal(alice)
    with rv("AlreadyRevealed"):
        helpers.reveal(alice)
    assert auction.validRevealCount() == 1


def test_recovery_after_invalid_attempt(auction, committed, helpers, alice):
    bid, secret = committed
    with rv("InvalidReveal"):
        auction.reveal(bid, b"\x00" * 32, {"from": alice})
    assert auction.commitmentOf(alice)[2] is False
    helpers.reveal(alice)
    assert auction.validRevealCount() == 1


def test_reveal_accepts_bid_equal_to_deposit(auction, helpers, t, alice):
    goto(t.start)
    helpers.commit(alice, D)
    goto(t.commit_end)
    helpers.reveal(alice)
    assert auction.commitmentOf(alice)[3] == D


def test_reveal_cannot_carry_value(auction, committed, alice):
    bid, secret = committed
    with brownie.reverts():
        auction.reveal(bid, secret, {"from": alice, "value": 1})
