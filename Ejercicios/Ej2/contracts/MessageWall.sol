// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./UserRegistry.sol";

contract MessageWall {
    struct Message {
        address sender;
        string username;
        string text;
        uint256 timestamp;
    }

    UserRegistry public immutable registry;
    Message[] private _messages;

    event MessagePosted(address indexed sender, string username, string text);

    constructor(UserRegistry _registry) {
        registry = _registry;
    }

    function post(string memory text) external {
        require(registry.isRegistered(msg.sender), "User not registered");
        require(bytes(text).length > 0, "Empty message");
        string memory username = registry.getUsername(msg.sender);
        _messages.push(Message(msg.sender, username, text, block.timestamp));
        emit MessagePosted(msg.sender, username, text);
    }

    function getMessages() external view returns (Message[] memory) {
        return _messages;
    }
}
