"""Ej3 point 3: PersonalWallet (Ej2). Amounts are in ETH. Usage: python personal_wallet.py [--user ...] <command> ..."""
from decimal import Decimal

from common import call, contract, run_cli, send, w3


def get_balance(user):
    """Wallet balance."""
    wei = call(contract("PersonalWallet").functions.getBalance(), user)
    return f"{w3.from_wei(wei, 'ether')} ETH ({wei} wei)"


def deposit(user, amount_eth: str):
    send(contract("PersonalWallet").functions.deposit(), user, value=w3.to_wei(Decimal(amount_eth), "ether"))


def withdraw(user, amount_eth: str):
    """Owner only."""
    send(contract("PersonalWallet").functions.withdraw(w3.to_wei(Decimal(amount_eth), "ether")), user)


def get_owner(user):
    return call(contract("PersonalWallet").functions.owner(), user)


if __name__ == "__main__":
    run_cli("PersonalWallet", ["PersonalWallet"], [get_balance, deposit, withdraw, get_owner])
