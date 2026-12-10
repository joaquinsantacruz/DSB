import os
import sys
from pathlib import Path


from brownie import chain

from conftest import commitment

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import common  # noqa: E402


def test_python_hash_matches_onchain(auction, alice):
    secret = os.urandom(32)
    py = common.commitment_hash(chain.id, str(auction), str(alice), 12345, secret)
    assert py == commitment(chain.id, auction, alice, 12345, secret)
    assert "0x" + py.hex() == auction.computeCommitment(alice, 12345, secret)


def test_reveal_succeeds_with_python_hash(auction, helpers, t, alice):
    from conftest import goto, D
    secret = os.urandom(32)
    goto(t.start)
    auction.commit(common.commitment_hash(chain.id, str(auction), str(alice), 77, secret), {"from": alice, "value": D})
    goto(t.commit_end)
    auction.reveal(77, secret, {"from": alice})
    assert auction.commitmentOf(alice)[3] == 77
