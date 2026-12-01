"""Ej3 point 7: Escrow (Ej2). Amounts are in ETH. Usage: python escrow.py [--user ...] <command> ..."""
from decimal import Decimal

from common import call, contract, run_cli, send, w3

STATES = ("Created", "Funded", "Released", "Refunded")


def get_state(user):
    return STATES[call(contract("Escrow").functions.getState(), user)]


def get_parties(user):
    c = contract("Escrow")
    return {role: call(getattr(c.functions, role)(), user) for role in ("buyer", "seller", "arbiter")}


def deposit(user, amount_eth: str):
    """Buyer only, while the escrow is Created."""
    send(contract("Escrow").functions.deposit(), user, value=w3.to_wei(Decimal(amount_eth), "ether"))


def release(user):
    """Buyer or arbiter: pays the seller."""
    send(contract("Escrow").functions.release(), user)


def refund(user):
    """Seller or arbiter: returns the funds to the buyer."""
    send(contract("Escrow").functions.refund(), user)


if __name__ == "__main__":
    run_cli("Escrow", ["Escrow"], [get_state, get_parties, deposit, release, refund])
