import pytest
from brownie import SealedBidAuction, accounts, chain, network, web3
from eth_abi import encode
from eth_utils import keccak

D = 10**18
START_DELAY = 100
COMMIT_LEN = 100
REVEAL_LEN = 100


def commitment(chain_id, auction, bidder, bid, secret):
    """Off-chain hash: keccak256(abi.encode(chainId, contract, bidder, bid, secret))."""
    return keccak(encode(["uint256", "address", "address", "uint256", "bytes32"],
                         [chain_id, str(auction), str(bidder), bid, secret]))


@pytest.fixture(scope="session", autouse=True)
def gas_price():
    """Brownie's `development` network assumes base_fee 0; a node started with a base fee needs a real price."""
    if web3.eth.get_block("latest").get("baseFeePerGas"):
        network.gas_price("20 gwei")


@pytest.fixture(autouse=True)
def isolation(fn_isolation):
    pass


@pytest.fixture
def seller():
    return accounts[0]


@pytest.fixture
def alice():
    return accounts[1]


@pytest.fixture
def bob():
    return accounts[2]


@pytest.fixture
def carol():
    return accounts[3]


@pytest.fixture
def auction(seller):
    start = now() + START_DELAY
    return SealedBidAuction.deploy(seller, "lot", D, start, start + COMMIT_LEN,
                                   start + COMMIT_LEN + REVEAL_LEN, {"from": seller})


@pytest.fixture
def t(auction):
    """Stage boundaries of the default auction."""
    class T:
        start = auction.startTime()
        commit_end = auction.commitDeadline()
        reveal_end = auction.revealDeadline()
    return T


def mine_at(ts):
    """Mine an empty block with timestamp exactly ts (brownie's chain.mine(timestamp=...) is not usable with anvil)."""
    goto(ts)
    web3.provider.make_request("evm_mine", [])


def now():
    """Current chain time. Mines a block first: an idle node's last block can be far in the past."""
    chain.mine()
    return chain[-1].timestamp


def goto(ts):
    """Make the NEXT transaction land exactly at timestamp ts (anvil: evm_setNextBlockTimestamp)."""
    web3.provider.make_request("evm_setNextBlockTimestamp", [ts])


@pytest.fixture
def helpers(auction):
    class H:
        secrets = {}

        @staticmethod
        def hash_for(who, bid, secret=None):
            secret = secret or (len(H.secrets) + 1).to_bytes(32, "big")
            H.secrets[str(who)] = (bid, secret)
            return commitment(chain.id, auction, who, bid, secret)

        @staticmethod
        def commit(who, bid, secret=None):
            return auction.commit(H.hash_for(who, bid, secret), {"from": who, "value": D})

        @staticmethod
        def reveal(who):
            bid, secret = H.secrets[str(who)]
            return auction.reveal(bid, secret, {"from": who})
    return H


def rv(name):
    """Expect a revert with custom error `name` (brownie renders it as 'Name: ...')."""
    import brownie
    return brownie.reverts(revert_pattern=name + r".*")


def reverts_at(ts, error, fn, *args, opts):
    """Mine a transaction that REALLY lands at timestamp ts (fixed gas, no pre-flight estimate) and check it reverted."""
    from brownie.exceptions import VirtualMachineError
    goto(ts)
    height = len(chain)
    with pytest.raises(VirtualMachineError) as exc:
        fn(*args, {**opts, "gas_limit": 400_000, "allow_revert": True})
    assert exc.value.revert_msg.startswith(error), exc.value.revert_msg
    assert len(chain) == height + 1 and chain[-1].timestamp == ts, "reverting tx was not mined at the requested timestamp"
