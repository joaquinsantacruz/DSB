"""LOCAL ONLY: jump to the start of the next stage. Usage: brownie run scripts/advance_time.py main --network development"""
from brownie import chain, web3

from scripts.common import STAGES, get_auction, is_local


def main():
    if not is_local():
        raise SystemExit("advance_time only works on a local node.")
    a = get_auction()
    stage = a.stage()
    if stage == 3:
        print("The reveal stage is already over: finalize and withdraw.")
        return
    target = [a.startTime(), a.commitDeadline(), a.revealDeadline()][stage]
    web3.provider.make_request("evm_setNextBlockTimestamp", [target])
    chain.mine()
    print(f"Time moved to {target}. Stage: {STAGES[a.stage()]}")
