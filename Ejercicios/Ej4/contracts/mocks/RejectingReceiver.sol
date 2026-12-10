// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {SealedBidAuction} from "../SealedBidAuction.sol";

/// @notice Test mock: a participant (or seller) contract that cannot receive ETH.
contract RejectingReceiver {
    function commit(SealedBidAuction a, bytes32 h) external payable {
        a.commit{value: msg.value}(h);
    }

    function reveal(SealedBidAuction a, uint256 bid, bytes32 secret) external {
        a.reveal(bid, secret);
    }

    function withdraw(SealedBidAuction a, address payable to) external {
        a.withdraw(to);
    }

    function withdrawSeller(SealedBidAuction a, address payable to) external {
        a.withdrawSeller(to);
    }

    receive() external payable {
        revert("no ETH");
    }
}
