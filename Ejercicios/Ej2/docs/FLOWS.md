# Ej2: Contract flows

How each contract starts, what can happen while it is live, and how (or whether) it ends.

## Concepts shared by every contract

- **Start = deploy.** Deploying runs the `constructor` once, and only once. Whoever sends the deploy transaction is `msg.sender` inside it, which is how `owner` and `buyer` get set. The constructor's arguments can never be changed later.
- **Transaction vs. call.**
  - A function that changes state (`addContact`, `vote`, `deposit`, ...) needs a signed **transaction**. It costs gas and is mined in a block.
  - A `view` function (`getCount`, `listContacts`, ...) is a free **call**. It runs locally on the node and changes nothing.
- **`require` = all or nothing.** If any `require` fails, the transaction **reverts**: every state change and event in it is undone, and only the gas spent so far is lost. Every error listed below works this way.
- **Events are the output channel.** Contracts emit events (`emit X(...)`) so that off-chain programs, like the Assignment 3 Web3.py scripts, can learn what happened. Return values of transactions are not readable off-chain. Events are the way to observe them.
- **`msg.sender` decides "whose data".** `ContactBook`, `TodoList` and `Counter.getCount` read and write the data of the caller. A call without `from` reads the data of address `0x0`, which is empty.
- **No contract ever "ends" by itself.** A contract stays on chain forever. Escrow and Voting do have a **final state**: after it, every state-changing function reverts, but their views keep working.

---

## 1. ContactBook

Each address has its own private list of contacts. Users never see or touch each other's lists.

**Start:** deploy with no arguments. Every user's book starts empty.

**Flows (for the caller's own book):**

```mermaid
stateDiagram-v2
    [*] --> Absent
    Absent --> Present: addContact(wallet, ...) / ContactAdded
    Present --> Present: updateContact(wallet, ...) / ContactUpdated
    Present --> Absent: removeContact(wallet) / ContactRemoved
```

The diagram shows the life of **one contact**, keyed by its `wallet` address.

| Function | Type | What happens | Reverts when |
|----------|------|--------------|--------------|
| `addContact(wallet, name, phone, email)` | tx | Appends the contact and records its position in `_indexPlusOne` | `wallet` is `0x0` (`Zero address`), or it is already in your book (`Contact already exists`) |
| `getContact(wallet)` | call | Returns the contact | Not in your book (`Contact not found`) |
| `updateContact(wallet, name, phone, email)` | tx | Overwrites name, phone and email. The wallet stays as the key. | Not in your book |
| `removeContact(wallet)` | tx | Moves the last contact into the removed slot, then pops the array (swap-and-pop). The order of `listContacts()` changes. | Not in your book |
| `listContacts()` | call | Returns all your contacts | Never |

**End:** none. A removed contact can be added again.

---

## 2. Counter

A single shared counter. Only whitelisted addresses can read or change it, and the owner manages the whitelist.

**Start:** deploy with no arguments. The deployer becomes `owner` and is whitelisted. The counter is `0`.

```mermaid
sequenceDiagram
    actor Owner
    actor Alice
    participant Counter
    Owner->>Counter: deploy (owner = Owner, whitelisted[Owner] = true)
    Alice->>Counter: increment()
    Counter-->>Alice: revert "Not whitelisted"
    Owner->>Counter: addToWhitelist(Alice)
    Alice->>Counter: increment()
    Counter-->>Alice: CounterChanged(Alice, 1)
    Alice->>Counter: getCount()
    Counter-->>Alice: 1
    Owner->>Counter: removeFromWhitelist(Alice)
    Alice->>Counter: decrement()
    Counter-->>Alice: revert "Not whitelisted"
```

| Function | Who | What happens | Reverts when |
|----------|-----|--------------|--------------|
| `addToWhitelist(account)` / `removeFromWhitelist(account)` | owner | Grants or revokes access. No event. | Caller is not the owner |
| `increment()` | whitelisted | `+1`, emits `CounterChanged(caller, newValue)` | Caller not whitelisted |
| `decrement()` | whitelisted | `-1`, emits `CounterChanged(caller, newValue)` | Caller not whitelisted, or the counter is `0` (`Counter is zero`) |
| `getCount()` | whitelisted | Returns the value | Caller not whitelisted |
| `owner()`, `whitelisted(addr)` | anyone | Auto-generated public getters | Never |

**Edge case:** the owner can remove itself from the whitelist. It then loses access to the counter, but it can still manage the whitelist and add itself back.

**End:** none.

---

## 3. PersonalWallet

Anyone can deposit ether, and only the owner can withdraw it.

**Start:** deploy with no arguments. The deployer becomes `owner`. The balance is `0`.

**Flows:**

1. **Deposit through the function:** `deposit()` with `value > 0` → `Deposited(sender, amount)`.
2. **Deposit with a plain transfer:** sending ether straight to the contract address, with no function call, runs `receive()`. It does the same thing as `deposit()`.
3. **Withdraw:** the owner calls `withdraw(amount)`. The contract emits `Withdrawn(owner, amount)` and sends `amount` wei to the owner.
4. **Check the balance:** `getBalance()` → the contract's balance in wei.

| Reverts when | Message |
|--------------|---------|
| Deposit of `0` wei | `Deposit must be greater than zero` |
| `withdraw` by anyone other than the owner | `Only owner` |
| `withdraw` above the balance | `Insufficient balance` |
| The owner's address rejects the ether (only possible if the owner is a contract) | `Transfer failed`. Everything reverts, including the event. |

**Edge case:** `withdraw(0)` is allowed and emits `Withdrawn(owner, 0)`.

**End:** none. The wallet can be emptied and refilled any number of times.

---

## 4. TodoList

Each address has its own task list. Task ids are per user, start at `1` and are never reused.

**Start:** deploy with no arguments. Every user's list is empty and their next id is `1`.

**Life of one task:**

```mermaid
stateDiagram-v2
    [*] --> Pending: addTask(title, priority) / TaskAdded
    Pending --> InProgress: updateTask(..., InProgress)
    InProgress --> Completed: updateTask(..., Completed)
    Completed --> Pending: updateTask(..., Pending)
    Pending --> [*]: deleteTask(id) / TaskDeleted
    InProgress --> [*]: deleteTask(id) / TaskDeleted
    Completed --> [*]: deleteTask(id) / TaskDeleted
```

Status can jump between **any** two values. The contract does not enforce an order, and the diagram only shows the usual path.

- Every `updateTask` emits `TaskUpdated(user, id, title, priority, status)`.
- If the status actually changed, the same transaction **also** emits `TaskStatusChanged(user, id, old, new)`.

| Function | Type | Reverts when |
|----------|------|--------------|
| `addTask(title, priority)` | tx | Empty title, or priority outside 1-5 |
| `updateTask(id, title, priority, status)` | tx | The task id doesn't exist for you, empty title, priority outside 1-5, or `status` outside 0-2 (ABI decoding fails) |
| `deleteTask(id)` | tx | The task id doesn't exist for you. On success, swap-and-pop changes the list order. |
| `getTasks(offset, limit)` | call | Never |
| `getTasksByPriority(priority, offset, limit)` | call | Priority outside 1-5 |
| `getTasksByStatus(status, offset, limit)` | call | `status` outside 0-2 |

Status values over the ABI: `0 = Pending`, `1 = InProgress`, `2 = Completed`.

### How pagination works

All three list functions use the same loop:

1. Walk your tasks in storage order.
2. Skip the tasks that don't match the filter.
3. Skip the first `offset` **matching** tasks.
4. Collect the next matches, up to `limit` tasks.

Example: you have tasks with priorities `[5, 3, 5, 5, 1]` (ids 1 to 5). `getTasksByPriority(5, 1, 10)` returns ids `3, 4`: id 1 is the first match, and the offset skips it. An `offset` past the end returns an empty array.

**End:** none.

---

## 5. Voting

A single election. Every address votes once, and the owner closes the election and announces the winner.

**Start:** deploy with a list of names, e.g. `["Alice","Bob","Carol"]` (at least 2). The deployer becomes `owner`. Candidate ids are the array positions (`0, 1, 2`), and all vote counts start at `0`.

```mermaid
stateDiagram-v2
    [*] --> Open: constructor(names)
    Open --> Open: vote(id) / VoteCast
    Open --> Ended: declareWinner() / WinnerDeclared
    Ended --> [*]
```

| Function | Who | In state | What happens | Reverts when |
|----------|-----|----------|--------------|--------------|
| `vote(candidateId)` | anyone | Open | Marks the caller as voted, adds 1 vote, emits `VoteCast(voter, id)` | Voting ended, caller already voted, or invalid id |
| `declareWinner()` | owner | Open | Sets `ended = true`, finds the max, emits `WinnerDeclared(id, name, votes)` | Not the owner, or voting already ended |
| `getCandidates()` | anyone | any | Returns names and vote counts | Never |
| `hasVoted(addr)`, `ended()`, `owner()` | anyone | any | Public getters | Never |

**Tie:** the lowest index wins. If nobody voted, candidate `0` wins with 0 votes.

**End:** `declareWinner()` is the end of the election. After it, `vote` and `declareWinner` always revert, while the results stay readable. The winner is not stored: it is in the `WinnerDeclared` event, and anyone can also recompute it from `getCandidates()`.

---

## 6. UserRegistry + MessageWall

These two contracts work together. `MessageWall` stores the `UserRegistry` address and asks it, on every post, whether the sender is registered.

**Start (order matters):**

1. Deploy `UserRegistry` (no arguments).
2. Deploy `MessageWall` with the registry address. This link is `immutable`: the wall is bound to that registry forever.

```mermaid
sequenceDiagram
    actor Alice
    participant Registry as UserRegistry
    participant Wall as MessageWall
    Alice->>Wall: post("hi")
    Wall->>Registry: isRegistered(Alice)
    Registry-->>Wall: false
    Wall-->>Alice: revert "User not registered"
    Alice->>Registry: register("alice")
    Registry-->>Alice: UserRegistered(Alice, "alice")
    Alice->>Wall: post("hi")
    Wall->>Registry: isRegistered(Alice)
    Registry-->>Wall: true
    Wall->>Registry: getUsername(Alice)
    Registry-->>Wall: "alice"
    Wall-->>Alice: MessagePosted(Alice, "alice", "hi")
```

The calls from the wall to the registry are **contract-to-contract calls inside the same transaction**. The sender of those calls is the wall, but the wall passes Alice's address explicitly, so it doesn't matter.

**UserRegistry**

| Function | Type | Reverts when |
|----------|------|--------------|
| `register(username)` | tx | Empty username, caller already registered, or the username is taken by someone else |
| `isRegistered(addr)` | call | Never |
| `getUsername(addr)` | call | Address not registered |

Registration is **permanent**: there is no rename or unregister, so a taken username stays taken.

**MessageWall**

| Function | Type | Reverts when |
|----------|------|--------------|
| `post(text)` | tx | Sender not registered, or empty text. On success it stores the sender, username, text and timestamp. |
| `getMessages()` | call | Never. Returns every message, oldest first. |

The username is **copied** into each message when it is posted. Since usernames can't change, it always matches the registry.

**End:** none.

---

## 7. Escrow

A one-shot deal between three fixed parties. Once it reaches a final state, it can never be used again.

**Start:** the **buyer** deploys with `(seller, arbiter)`. The three addresses must be different and non-zero. The state is `Created` and the contract holds no ether.

```mermaid
stateDiagram-v2
    [*] --> Created: constructor(seller, arbiter) by buyer
    Created --> Funded: deposit() by buyer / Funded
    Funded --> Released: release() by buyer or arbiter / Released
    Funded --> Refunded: refund() by seller or arbiter / Refunded
    Released --> [*]
    Refunded --> [*]
```

| Function | Allowed caller | Required state | Effect |
|----------|----------------|----------------|--------|
| `deposit()` | buyer | `Created` | Requires `value > 0`. The state becomes `Funded` and it emits `Funded(buyer, amount)`. |
| `release()` | buyer or arbiter | `Funded` | The state becomes `Released`, it sends the whole balance to the seller and emits `Released(seller, amount)` |
| `refund()` | seller or arbiter | `Funded` | The state becomes `Refunded`, it sends the whole balance back to the buyer and emits `Refunded(buyer, amount)` |
| `getState()` | anyone | any | `0 = Created`, `1 = Funded`, `2 = Released`, `3 = Refunded` |

Note the **crossed roles**:

- **Release:** the buyer is the one who can release, since it is the buyer's money going out. The seller can't pay themselves.
- **Refund:** the seller is the one who can refund, since it is giving up the payment. The buyer can't take the money back alone.
- **Arbiter:** it can do either, to settle disputes.

**Possible paths:**

1. **Happy path:** Created → `deposit` → Funded → `release` → Released. The seller is paid.
2. **Cancelled deal:** Created → `deposit` → Funded → `refund` → Refunded. The buyer gets the money back.
3. **Never funded:** the contract stays in `Created` forever. `release` and `refund` revert, because they need `Funded`.

**What the state guard prevents:** every function checks the state first (`inState`), so it reverts with `Invalid state` when:

- someone tries to deposit twice, to release or refund twice, or to release after a refund;
- someone tries to release or refund before the deposit.

The state is updated **before** sending ether (checks-effects-interactions). A re-entrant call during the transfer therefore already sees the final state and reverts.

**End:** `Released` or `Refunded` are terminal. No function can leave them, and the contract has no `receive()`, so plain ether transfers to it also revert.
