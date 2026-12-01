"""Ej3 point 2: Counter (Ej2). Usage: python counter.py [--user alice|bob|carol] <command> ..."""
from common import call, contract, resolve, run_cli, send


def get_count(user):
    """Current value (whitelisted users only)."""
    return call(contract("Counter").functions.getCount(), user)


def increment(user):
    send(contract("Counter").functions.increment(), user)


def decrement(user):
    send(contract("Counter").functions.decrement(), user)


def is_whitelisted(user, account):
    return call(contract("Counter").functions.whitelisted(resolve(account)), user)


def add_to_whitelist(user, account):
    """Owner only."""
    send(contract("Counter").functions.addToWhitelist(resolve(account)), user)


def remove_from_whitelist(user, account):
    """Owner only."""
    send(contract("Counter").functions.removeFromWhitelist(resolve(account)), user)


def get_owner(user):
    return call(contract("Counter").functions.owner(), user)


if __name__ == "__main__":
    run_cli("Counter", ["Counter"], [get_count, increment, decrement, is_whitelisted, add_to_whitelist,
                                     remove_from_whitelist, get_owner])
