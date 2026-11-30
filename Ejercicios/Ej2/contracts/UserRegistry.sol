// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract UserRegistry {
    mapping(address => string) private _usernames;
    mapping(bytes32 => bool) private _taken;

    event UserRegistered(address indexed user, string username);

    function register(string memory username) external {
        require(bytes(username).length > 0, "Empty username");
        require(bytes(_usernames[msg.sender]).length == 0, "Address already registered");
        bytes32 h = keccak256(bytes(username));
        require(!_taken[h], "Username taken");
        _taken[h] = true;
        _usernames[msg.sender] = username;
        emit UserRegistered(msg.sender, username);
    }

    function isRegistered(address user) public view returns (bool) {
        return bytes(_usernames[user]).length > 0;
    }

    function getUsername(address user) external view returns (string memory) {
        require(isRegistered(user), "User not registered");
        return _usernames[user];
    }
}
