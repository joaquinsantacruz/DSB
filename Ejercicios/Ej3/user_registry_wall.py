"""Ej3 point 6: UserRegistry + MessageWall (Ej2). Usage: python user_registry_wall.py [--user ...] <command> ..."""
from common import call, contract, resolve, rows, run_cli, send
from datetime import datetime, timezone


def register_user(user, username):
    send(contract("UserRegistry").functions.register(username), user)


def is_registered(user, address):
    return call(contract("UserRegistry").functions.isRegistered(resolve(address)), user)


def get_username(user, address):
    return call(contract("UserRegistry").functions.getUsername(resolve(address)), user)


def post_message(user, text):
    """Registered users only."""
    send(contract("MessageWall").functions.post(text), user)


def get_registry(user):
    """UserRegistry address the wall checks against."""
    return call(contract("MessageWall").functions.registry(), user)


def get_messages(user):
    """Every message on the wall."""
    msgs = rows(("sender", "username", "text", "timestamp"), call(contract("MessageWall").functions.getMessages(), user))
    for m in msgs:
        m["timestamp"] = datetime.fromtimestamp(m["timestamp"], timezone.utc).isoformat()
    return msgs


if __name__ == "__main__":
    run_cli("UserRegistry + MessageWall", ["UserRegistry", "MessageWall"],
            [register_user, is_registered, get_username, post_message, get_registry, get_messages])
