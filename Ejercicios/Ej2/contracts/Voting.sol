// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Voting {
    struct Candidate {
        string name;
        uint256 votes;
    }

    Candidate[] private _candidates;
    address public immutable owner;
    mapping(address => bool) public hasVoted;
    bool public ended;

    event VoteCast(address indexed voter, uint256 indexed candidateId);
    event WinnerDeclared(uint256 indexed candidateId, string name, uint256 votes);

    constructor(string[] memory names) {
        require(names.length >= 2, "At least 2 candidates");
        owner = msg.sender;
        for (uint256 i = 0; i < names.length; i++) {
            _candidates.push(Candidate(names[i], 0));
        }
    }

    function vote(uint256 candidateId) external {
        require(!ended, "Voting ended");
        require(!hasVoted[msg.sender], "Already voted");
        require(candidateId < _candidates.length, "Invalid candidate");
        hasVoted[msg.sender] = true;
        _candidates[candidateId].votes += 1;
        emit VoteCast(msg.sender, candidateId);
    }

    function getCandidates() external view returns (Candidate[] memory) {
        return _candidates;
    }

    function declareWinner() external {
        require(msg.sender == owner, "Only owner");
        require(!ended, "Voting ended");
        ended = true;
        uint256 winner = 0;
        // Strict ">" means a tie goes to the lowest index.
        for (uint256 i = 1; i < _candidates.length; i++) {
            if (_candidates[i].votes > _candidates[winner].votes) winner = i;
        }
        emit WinnerDeclared(winner, _candidates[winner].name, _candidates[winner].votes);
    }
}
