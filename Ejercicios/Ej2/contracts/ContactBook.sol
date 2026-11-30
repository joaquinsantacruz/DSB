// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ContactBook {
    struct Contact {
        string name;
        address wallet;
        string phone;
        string email;
    }

    mapping(address => Contact[]) private _contacts;
    // owner => contact wallet => index + 1 (0 = absent)
    mapping(address => mapping(address => uint256)) private _indexPlusOne;

    event ContactAdded(address indexed owner, address indexed wallet, string name);
    event ContactUpdated(address indexed owner, address indexed wallet, string name);
    event ContactRemoved(address indexed owner, address indexed wallet);

    function addContact(address wallet, string memory name, string memory phone, string memory email) external {
        require(wallet != address(0), "Zero address");
        require(_indexPlusOne[msg.sender][wallet] == 0, "Contact already exists");
        _contacts[msg.sender].push(Contact(name, wallet, phone, email));
        _indexPlusOne[msg.sender][wallet] = _contacts[msg.sender].length;
        emit ContactAdded(msg.sender, wallet, name);
    }

    function getContact(address wallet) external view returns (Contact memory) {
        return _contacts[msg.sender][_index(wallet)];
    }

    function updateContact(address wallet, string memory name, string memory phone, string memory email) external {
        _contacts[msg.sender][_index(wallet)] = Contact(name, wallet, phone, email);
        emit ContactUpdated(msg.sender, wallet, name);
    }

    function removeContact(address wallet) external {
        uint256 i = _index(wallet);
        Contact[] storage list = _contacts[msg.sender];
        Contact memory last = list[list.length - 1];
        list[i] = last;
        _indexPlusOne[msg.sender][last.wallet] = i + 1;
        list.pop();
        delete _indexPlusOne[msg.sender][wallet];
        emit ContactRemoved(msg.sender, wallet);
    }

    function listContacts() external view returns (Contact[] memory) {
        return _contacts[msg.sender];
    }

    function _index(address wallet) private view returns (uint256) {
        uint256 p = _indexPlusOne[msg.sender][wallet];
        require(p != 0, "Contact not found");
        return p - 1;
    }
}
