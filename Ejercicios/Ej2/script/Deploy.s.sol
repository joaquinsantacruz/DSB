// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "../contracts/ContactBook.sol";
import "../contracts/Counter.sol";
import "../contracts/PersonalWallet.sol";
import "../contracts/TodoList.sol";
import "../contracts/Voting.sol";
import "../contracts/UserRegistry.sol";
import "../contracts/MessageWall.sol";
import "../contracts/Escrow.sol";

// Minimal slice of Foundry's cheatcode interface, so the script needs no forge-std install.
interface Vm {
    function startBroadcast() external;
    function stopBroadcast() external;
    function envOr(string calldata name, address defaultValue) external view returns (address);
}

/// Deploys all Ej2 contracts. The broadcaster (--private-key) becomes owner/buyer.
/// Escrow parties come from SELLER / ARBITER env vars, defaulting to anvil accounts 1 and 2.
contract Deploy {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    function run() external {
        address seller = vm.envOr("SELLER", 0x70997970C51812dc3A010C7d01b50e0d17dc79C8);
        address arbiter = vm.envOr("ARBITER", 0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC);

        string[] memory candidates = new string[](3);
        candidates[0] = "Alice";
        candidates[1] = "Bob";
        candidates[2] = "Carol";

        vm.startBroadcast();
        new ContactBook();
        new Counter();
        new PersonalWallet();
        new TodoList();
        new Voting(candidates);
        UserRegistry userRegistry = new UserRegistry();
        new MessageWall(userRegistry);
        new Escrow(seller, arbiter);
        vm.stopBroadcast();
    }
}
