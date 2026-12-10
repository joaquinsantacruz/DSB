import brownie
import pytest
from brownie import SealedBidAuction, accounts, chain

from conftest import D, goto, mine_at, now, rv, reverts_at


def deploy(seller, deposit=D, start=None, c=100, r=100, who=None):
    start = now() + 100 if start is None else start
    return SealedBidAuction.deploy(who or seller, "lot", deposit, start, start + c, start + c + r, {"from": seller})


def test_config_is_stored(auction, seller):
    cfg = auction.config()
    assert cfg[0] == seller and cfg[1] == "lot" and cfg[2] == D
    assert cfg[3] < cfg[4] < cfg[5]


def test_invalid_config(seller):
    t0 = now()
    with rv("InvalidConfig"):
        deploy(seller, deposit=0)
    with rv("InvalidConfig"):
        deploy(seller, who="0x0000000000000000000000000000000000000000")
    with rv("InvalidConfig"):  # start in the past
        deploy(seller, start=t0 - 1000)
    with rv("InvalidConfig"):  # start == commitDeadline
        SealedBidAuction.deploy(seller, "x", D, t0 + 100, t0 + 100, t0 + 200, {"from": seller})
    with rv("InvalidConfig"):  # commitDeadline == revealDeadline
        SealedBidAuction.deploy(seller, "x", D, t0 + 100, t0 + 200, t0 + 200, {"from": seller})
    with rv("InvalidConfig"):  # revealDeadline before commitDeadline
        SealedBidAuction.deploy(seller, "x", D, t0 + 100, t0 + 300, t0 + 200, {"from": seller})


def test_commit_stage_limits(auction, helpers, t, alice, bob, carol):
    h = helpers.hash_for(alice, 1)
    reverts_at(t.start - 1, "WrongStage", auction.commit, h, opts={"from": alice, "value": D})  # start - 1
    goto(t.start)  # start: first accepted instant
    tx = helpers.commit(alice, 1)
    assert tx.timestamp == t.start
    goto(t.commit_end - 1)  # last accepted instant
    tx = helpers.commit(bob, 1)
    assert tx.timestamp == t.commit_end - 1
    h = helpers.hash_for(carol, 1)
    reverts_at(t.commit_end, "WrongStage", auction.commit, h, opts={"from": carol, "value": D})  # commitDeadline


def test_reveal_stage_limits(auction, helpers, t, alice, bob):
    goto(t.start)
    helpers.commit(alice, 5)
    helpers.commit(bob, 6)
    bid, secret = helpers.secrets[str(alice)]
    reverts_at(t.commit_end - 1, "WrongStage", auction.reveal, bid, secret, opts={"from": alice})  # still commit stage
    goto(t.commit_end)  # first accepted instant
    tx = helpers.reveal(alice)
    assert tx.timestamp == t.commit_end
    goto(t.reveal_end - 1)  # last accepted instant
    tx = helpers.reveal(bob)
    assert tx.timestamp == t.reveal_end - 1
    assert auction.validRevealCount() == 2


def test_reveal_rejected_at_reveal_deadline(auction, helpers, t, alice):
    goto(t.start)
    helpers.commit(alice, 5)
    bid, secret = helpers.secrets[str(alice)]
    reverts_at(t.reveal_end, "WrongStage", auction.reveal, bid, secret, opts={"from": alice})


def test_finalize_stage_limits(auction, helpers, t, alice):
    goto(t.start)
    helpers.commit(alice, 5)
    for ts in (t.start + 1, t.commit_end, t.reveal_end - 1):
        reverts_at(ts, "WrongStage", auction.finalize, opts={"from": alice})
    goto(t.reveal_end)
    tx = auction.finalize({"from": alice})
    assert tx.timestamp == t.reveal_end


def test_stage_view(auction, t):
    expected = [(t.start - 1, 0), (t.start, 1), (t.commit_end - 1, 1), (t.commit_end, 2),
                (t.reveal_end - 1, 2), (t.reveal_end, 3)]
    for ts, stage in expected:
        mine_at(ts)  # eth_call (.call) is evaluated at the latest block's timestamp
        assert auction.stage.call() == stage


def test_withdraw_before_finalize_reverts(auction, helpers, t, alice, seller):
    goto(t.start)
    helpers.commit(alice, 5)
    goto(t.commit_end)
    helpers.reveal(alice)
    with rv("NotFinalized"):
        auction.withdraw(alice, {"from": alice})
    with rv("NotFinalized"):
        auction.withdrawSeller(seller, {"from": seller})
    with rv("NotFinalized"):
        auction.award()
