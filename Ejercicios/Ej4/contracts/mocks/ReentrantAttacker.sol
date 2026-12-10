// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {SealedBidAuction} from "../SealedBidAuction.sol";

/// @notice Test mock: a participant that tries to re-enter `withdraw` from its receive hook.
contract ReentrantAttacker {
    SealedBidAuction public auction;
    bool public strict; // true: bubble the inner failure up, false: swallow it
    bool public reentryAttempted;
    bool public reentrySucceeded;

    function setStrict(bool strict_) external {
        strict = strict_;
    }

    function commit(SealedBidAuction a, bytes32 h) external payable {
        auction = a;
        a.commit{value: msg.value}(h);
    }

    function reveal(uint256 bid, bytes32 secret) external {
        auction.reveal(bid, secret);
    }

    function attack() external {
        auction.withdraw(payable(address(this)));
    }

    receive() external payable {
        if (reentryAttempted) return;
        reentryAttempted = true;
        try auction.withdraw(payable(address(this))) {
            reentrySucceeded = true;
        } catch (bytes memory reason) {
            if (strict) {
                assembly {
                    revert(add(reason, 32), mload(reason))
                }
            }
        }
    }
}
