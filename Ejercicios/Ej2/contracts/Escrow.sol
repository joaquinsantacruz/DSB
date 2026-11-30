// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Escrow {
    enum State { Created, Funded, Released, Refunded }

    address public immutable buyer;
    address public immutable seller;
    address public immutable arbiter;
    State private _state;

    event Funded(address indexed buyer, uint256 amount);
    event Released(address indexed seller, uint256 amount);
    event Refunded(address indexed buyer, uint256 amount);

    modifier inState(State s) {
        require(_state == s, "Invalid state");
        _;
    }

    constructor(address _seller, address _arbiter) {
        require(_seller != address(0) && _arbiter != address(0), "Zero address");
        require(
            msg.sender != _seller && msg.sender != _arbiter && _seller != _arbiter,
            "Parties must be distinct"
        );
        buyer = msg.sender;
        seller = _seller;
        arbiter = _arbiter;
    }

    function deposit() external payable inState(State.Created) {
        require(msg.sender == buyer, "Only buyer");
        require(msg.value > 0, "Deposit must be greater than zero");
        _state = State.Funded;
        emit Funded(msg.sender, msg.value);
    }

    function release() external inState(State.Funded) {
        require(msg.sender == buyer || msg.sender == arbiter, "Not allowed");
        _state = State.Released;
        uint256 amount = address(this).balance;
        emit Released(seller, amount);
        (bool ok, ) = seller.call{value: amount}("");
        require(ok, "Transfer failed");
    }

    function refund() external inState(State.Funded) {
        require(msg.sender == seller || msg.sender == arbiter, "Not allowed");
        _state = State.Refunded;
        uint256 amount = address(this).balance;
        emit Refunded(buyer, amount);
        (bool ok, ) = buyer.call{value: amount}("");
        require(ok, "Transfer failed");
    }

    function getState() external view returns (State) {
        return _state;
    }
}
