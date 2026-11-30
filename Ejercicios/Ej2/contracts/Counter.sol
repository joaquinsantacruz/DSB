// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Counter {
    address public immutable owner;
    mapping(address => bool) public whitelisted;
    uint256 private _count;

    event CounterChanged(address indexed by, uint256 newValue);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyWhitelisted() {
        require(whitelisted[msg.sender], "Not whitelisted");
        _;
    }

    constructor() {
        owner = msg.sender;
        whitelisted[msg.sender] = true;
    }

    function addToWhitelist(address account) external onlyOwner {
        whitelisted[account] = true;
    }

    function removeFromWhitelist(address account) external onlyOwner {
        whitelisted[account] = false;
    }

    function increment() external onlyWhitelisted {
        _count += 1;
        emit CounterChanged(msg.sender, _count);
    }

    function decrement() external onlyWhitelisted {
        require(_count > 0, "Counter is zero");
        _count -= 1;
        emit CounterChanged(msg.sender, _count);
    }

    function getCount() external view onlyWhitelisted returns (uint256) {
        return _count;
    }
}
