"""Verify the deployed source on the network's explorer. Usage: brownie run scripts/verify.py main --network sepolia

Needs ETHERSCAN_TOKEN in .env and an explorer URL pointing to the Etherscan V2 API (see docs/README.md).
Fallback if Brownie's publish_source fails: the `forge verify-contract` command documented in the README.
"""
from brownie import SealedBidAuction

from scripts.common import load_address


def main():
    SealedBidAuction.publish_source(SealedBidAuction.at(load_address()))
