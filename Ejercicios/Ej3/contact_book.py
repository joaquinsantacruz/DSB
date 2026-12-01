"""Ej3 point 1: ContactBook (Ej2). Usage: python contact_book.py [--user alice|bob|carol] <command> ..."""
from common import call, contract, resolve, rows, run_cli, send

FIELDS = ("name", "wallet", "phone", "email")


def get_contact(user, wallet):
    """Contact stored by the acting user for a wallet (address or user name)."""
    return dict(zip(FIELDS, call(contract("ContactBook").functions.getContact(resolve(wallet)), user)))


def list_contacts(user):
    """All contacts of the acting user."""
    return rows(FIELDS, call(contract("ContactBook").functions.listContacts(), user))


def add_contact(user, wallet, name, phone, email):
    send(contract("ContactBook").functions.addContact(resolve(wallet), name, phone, email), user)


def update_contact(user, wallet, name, phone, email):
    send(contract("ContactBook").functions.updateContact(resolve(wallet), name, phone, email), user)


def remove_contact(user, wallet):
    send(contract("ContactBook").functions.removeContact(resolve(wallet)), user)


if __name__ == "__main__":
    run_cli("ContactBook", ["ContactBook"], [get_contact, list_contacts, add_contact, update_contact, remove_contact])
