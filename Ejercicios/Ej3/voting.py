"""Ej3 point 5: Voting (Ej2). Usage: python voting.py [--user ...] <command> ..."""
from common import call, contract, resolve, rows, run_cli, send


def get_candidates(user):
    """Candidates with their ids and vote counts."""
    return [{"id": i, **c} for i, c in enumerate(rows(("name", "votes"), call(contract("Voting").functions.getCandidates(), user)))]


def vote_candidate(user, candidate_id: int):
    send(contract("Voting").functions.vote(candidate_id), user)


def has_voted(user, voter):
    return call(contract("Voting").functions.hasVoted(resolve(voter)), user)


def is_ended(user):
    return call(contract("Voting").functions.ended(), user)


def get_owner(user):
    return call(contract("Voting").functions.owner(), user)


def declare_winner(user):
    """Owner only; ends the voting and emits WinnerDeclared."""
    send(contract("Voting").functions.declareWinner(), user)


if __name__ == "__main__":
    run_cli("Voting", ["Voting"], [get_candidates, vote_candidate, has_voted, is_ended, get_owner, declare_winner])
