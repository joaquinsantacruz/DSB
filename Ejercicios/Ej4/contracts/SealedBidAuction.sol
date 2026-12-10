// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title SealedBidAuction
/// @notice Single-lot sealed-bid auction using commit-reveal. Bidders lock a fixed deposit `D`
///         together with a hash of their bid, reveal it later, and pull their funds after
///         finalization. The award is only recorded on-chain (no NFT).
/// @dev Every state-changing path is O(1): the best candidate is tracked while revealing, and
///      entitlements are computed from counters instead of looping over participants.
contract SealedBidAuction {
    // ---------------------------------------------------------------- errors
    error InvalidConfig();
    error WrongStage();
    error SellerCannotBid();
    error WrongDeposit();
    error AlreadyCommitted();
    error NoCommitment();
    error AlreadyRevealed();
    error InvalidReveal();
    error InvalidBid();
    error AlreadyFinalized();
    error NotFinalized();
    error NotSeller();
    error ZeroAddress();
    error NothingToWithdraw();
    error TransferFailed();
    error Reentrancy();

    // ---------------------------------------------------------------- events
    /// @notice A sealed bid was registered. The bid and the secret are NOT published.
    event Committed(address indexed bidder, uint256 order, bytes32 commitment);
    /// @notice A bid was revealed and accepted as valid.
    event Revealed(address indexed bidder, uint256 order, uint256 bid);
    /// @notice The auction was finalized; `winner` is address(0) when there are no valid bids.
    event Finalized(address indexed winner, uint256 winningBid, uint256 commitCount, uint256 validRevealCount);
    /// @notice `account` withdrew `amount` wei, sent to `to`.
    event Withdrawn(address indexed account, address indexed to, uint256 amount);

    // ---------------------------------------------------------------- config
    // Set once in the constructor and never written again (no setters).
    address public seller;
    uint256 public deposit;
    uint256 public startTime;
    uint256 public commitDeadline;
    uint256 public revealDeadline;
    string public item;

    // ---------------------------------------------------------------- state
    struct Commitment {
        bytes32 hash;
        uint64 order; // 1-based registration order, 0 = no commitment
        bool revealed;
        uint256 bid; // only set once revealed
    }

    mapping(address => Commitment) private _commitments;
    mapping(address => uint256) private _withdrawn;
    uint256 public sellerWithdrawn;

    uint256 public commitCount;
    uint256 public validRevealCount;

    // best candidate so far (updated on every valid reveal)
    address private _bestBidder;
    uint256 private _bestBid;
    uint64 private _bestOrder;

    bool public finalized;
    address public winner;
    uint256 public winningBid;

    bool private _locked;

    modifier nonReentrant() {
        if (_locked) revert Reentrancy();
        _locked = true;
        _;
        _locked = false;
    }

    /// @param seller_ Account that receives the proceeds (cannot bid).
    /// @param item_ Description or reference of the lot.
    /// @param deposit_ Fixed deposit `D` in wei; also the maximum bid.
    /// @param start_ Start of the commit stage; must not be in the past.
    /// @param commitDeadline_ End (exclusive) of the commit stage.
    /// @param revealDeadline_ End (exclusive) of the reveal stage.
    constructor(
        address seller_,
        string memory item_,
        uint256 deposit_,
        uint256 start_,
        uint256 commitDeadline_,
        uint256 revealDeadline_
    ) {
        if (
            seller_ == address(0) || deposit_ == 0 || start_ < block.timestamp || start_ >= commitDeadline_
                || commitDeadline_ >= revealDeadline_
        ) revert InvalidConfig();
        seller = seller_;
        item = item_;
        deposit = deposit_;
        startTime = start_;
        commitDeadline = commitDeadline_;
        revealDeadline = revealDeadline_;
    }

    // ---------------------------------------------------------------- commit
    /// @notice Registers a sealed bid. Must send exactly `deposit` wei; one commitment per wallet.
    /// @param commitment keccak256(abi.encode(chainId, auction, bidder, bid, secret)).
    function commit(bytes32 commitment) external payable {
        if (block.timestamp < startTime || block.timestamp >= commitDeadline) revert WrongStage();
        if (msg.sender == seller) revert SellerCannotBid();
        if (msg.value != deposit) revert WrongDeposit();
        Commitment storage c = _commitments[msg.sender];
        if (c.order != 0) revert AlreadyCommitted();

        uint64 order = uint64(++commitCount);
        c.hash = commitment;
        c.order = order;
        emit Committed(msg.sender, order, commitment);
    }

    // ---------------------------------------------------------------- reveal
    /// @notice Reveals a previously committed bid. Reverts (leaving state untouched) if invalid,
    ///         so a correct reveal can still be sent later within the stage.
    /// @param bid Bid in wei, `0 < bid <= deposit`.
    /// @param secret The 32-byte secret used in the commitment.
    function reveal(uint256 bid, bytes32 secret) external {
        if (block.timestamp < commitDeadline || block.timestamp >= revealDeadline) revert WrongStage();
        Commitment storage c = _commitments[msg.sender];
        if (c.order == 0) revert NoCommitment();
        if (c.revealed) revert AlreadyRevealed();
        if (computeCommitment(msg.sender, bid, secret) != c.hash) revert InvalidReveal();
        if (bid == 0 || bid > deposit) revert InvalidBid();

        c.revealed = true;
        c.bid = bid;
        validRevealCount++;
        // Higher bid wins; on a tie the earlier registration wins, whatever the reveal order.
        if (bid > _bestBid || (bid == _bestBid && c.order < _bestOrder)) {
            _bestBid = bid;
            _bestBidder = msg.sender;
            _bestOrder = c.order;
        }
        emit Revealed(msg.sender, c.order, bid);
    }

    // ---------------------------------------------------------------- finalize
    /// @notice Fixes the result and records the award. Callable by anyone, once, after the
    ///         reveal stage. Moves no funds.
    function finalize() external {
        if (block.timestamp < revealDeadline) revert WrongStage();
        if (finalized) revert AlreadyFinalized();
        finalized = true;
        winner = _bestBidder;
        winningBid = _bestBid;
        emit Finalized(winner, winningBid, commitCount, validRevealCount);
    }

    // ---------------------------------------------------------------- withdrawals
    /// @notice A participant withdraws their entitlement to `to`.
    /// @param to Non-zero recipient.
    function withdraw(address payable to) external nonReentrant {
        if (!finalized) revert NotFinalized();
        if (to == address(0)) revert ZeroAddress();
        uint256 amount = withdrawableOf(msg.sender);
        if (amount == 0) revert NothingToWithdraw();
        _withdrawn[msg.sender] += amount;
        _send(msg.sender, to, amount);
    }

    /// @notice The seller withdraws the winning bid plus the deposits forfeited by non-revealers.
    /// @param to Non-zero recipient.
    function withdrawSeller(address payable to) external nonReentrant {
        if (msg.sender != seller) revert NotSeller();
        if (!finalized) revert NotFinalized();
        if (to == address(0)) revert ZeroAddress();
        uint256 amount = sellerWithdrawable();
        if (amount == 0) revert NothingToWithdraw();
        sellerWithdrawn += amount;
        _send(msg.sender, to, amount);
    }

    function _send(address account, address payable to, uint256 amount) private {
        emit Withdrawn(account, to, amount);
        (bool ok,) = to.call{value: amount}("");
        if (!ok) revert TransferFailed(); // reverts the whole tx, so the accounting is restored
    }

    // ---------------------------------------------------------------- views
    /// @notice Hash a bidder must commit to for (`bidder`, `bid`, `secret`) on this chain and contract.
    function computeCommitment(address bidder, uint256 bid, bytes32 secret) public view returns (bytes32) {
        return keccak256(abi.encode(block.chainid, address(this), bidder, bid, secret));
    }

    /// @notice Full configuration of the auction.
    function config()
        external
        view
        returns (
            address seller_,
            string memory item_,
            uint256 deposit_,
            uint256 start_,
            uint256 commitDeadline_,
            uint256 revealDeadline_
        )
    {
        return (seller, item, deposit, startTime, commitDeadline, revealDeadline);
    }

    /// @notice Commitment data of `bidder`. `bid` is 0 until revealed; `order` is 0 if none.
    function commitmentOf(address bidder)
        external
        view
        returns (bytes32 hash, uint256 order, bool revealed, uint256 bid)
    {
        Commitment storage c = _commitments[bidder];
        return (c.hash, c.order, c.revealed, c.bid);
    }

    /// @notice Recorded award. Reverts before finalization.
    /// @return winner_ Winner, or address(0) if there were no valid bids.
    /// @return bid_ Winning bid in wei (0 without valid bids).
    /// @return hasValidBids_ Whether at least one valid reveal exists.
    function award() external view returns (address winner_, uint256 bid_, bool hasValidBids_) {
        if (!finalized) revert NotFinalized();
        return (winner, winningBid, winner != address(0));
    }

    /// @notice Current stage: 0 not started, 1 commit, 2 reveal, 3 finalize (ended).
    function stage() external view returns (uint8) {
        if (block.timestamp < startTime) return 0;
        if (block.timestamp < commitDeadline) return 1;
        if (block.timestamp < revealDeadline) return 2;
        return 3;
    }

    /// @notice Total amount `account` is entitled to (0 before finalization), regardless of withdrawals.
    function entitlementOf(address account) public view returns (uint256) {
        Commitment storage c = _commitments[account];
        if (!finalized || !c.revealed) return 0;
        return account == winner ? deposit - winningBid : deposit;
    }

    /// @notice Amount `account` can still withdraw.
    function withdrawableOf(address account) public view returns (uint256) {
        return entitlementOf(account) - _withdrawn[account];
    }

    /// @notice Amount already withdrawn by `account`.
    function withdrawnOf(address account) external view returns (uint256) {
        return _withdrawn[account];
    }

    /// @notice Total seller entitlement (0 before finalization), regardless of withdrawals.
    function sellerEntitlement() public view returns (uint256) {
        if (!finalized) return 0;
        return winningBid + (commitCount - validRevealCount) * deposit;
    }

    /// @notice Amount the seller can still withdraw.
    function sellerWithdrawable() public view returns (uint256) {
        return sellerEntitlement() - sellerWithdrawn;
    }
}
