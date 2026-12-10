"""Deploy SealedBidAuction. Usage: brownie run scripts/deploy.py main [publish] --network <network>

Parameters (deposit, start delay, durations) come from `auction.networks.<network>` in brownie-config.yaml.
Pass `publish` to verify the source on the network's explorer right after deploying.
"""
import time

from brownie import SealedBidAuction, config, network, web3

from scripts.common import account_for, save_deployment, setup_gas


def main(publish=""):
    name = network.show_active()
    cfg = config["auction"]["networks"].get(name)
    if cfg is None:
        raise SystemExit(f"No auction parameters for network '{name}' in brownie-config.yaml.")
    setup_gas()
    seller = account_for("seller")
    now = max(web3.eth.get_block("latest").timestamp, int(time.time()))
    start = now + cfg["start_delay"]
    commit_end = start + cfg["commit_duration"]
    reveal_end = commit_end + cfg["reveal_duration"]
    auction = SealedBidAuction.deploy(seller, config["auction"]["item"], cfg["deposit"], start, commit_end,
                                      reveal_end, {"from": seller}, publish_source=publish == "publish")
    save_deployment(auction, {"seller": seller.address, "deposit": cfg["deposit"], "start": start,
                              "commitDeadline": commit_end, "revealDeadline": reveal_end})
    print(f"SealedBidAuction deployed at {auction.address} on {name} (chainId {web3.eth.chain_id})")
    print(f"commit {start}..{commit_end}, reveal ..{reveal_end}")
