// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract TodoList {
    enum Status { Pending, InProgress, Completed }

    struct Task {
        uint256 id;
        string title;
        uint8 priority;
        Status status;
        uint256 createdAt;
    }

    mapping(address => Task[]) private _tasks;
    // user => task id => index + 1 (0 = absent)
    mapping(address => mapping(uint256 => uint256)) private _indexPlusOne;
    mapping(address => uint256) private _nextId;

    event TaskAdded(address indexed user, uint256 indexed id, string title, uint8 priority);
    event TaskUpdated(address indexed user, uint256 indexed id, string title, uint8 priority, Status status);
    event TaskDeleted(address indexed user, uint256 indexed id);
    event TaskStatusChanged(address indexed user, uint256 indexed id, Status oldStatus, Status newStatus);

    function addTask(string memory title, uint8 priority) external returns (uint256 id) {
        require(bytes(title).length > 0, "Empty title");
        require(priority >= 1 && priority <= 5, "Priority must be 1-5");
        id = ++_nextId[msg.sender];
        _tasks[msg.sender].push(Task(id, title, priority, Status.Pending, block.timestamp));
        _indexPlusOne[msg.sender][id] = _tasks[msg.sender].length;
        emit TaskAdded(msg.sender, id, title, priority);
    }

    function updateTask(uint256 id, string memory title, uint8 priority, Status status) external {
        require(bytes(title).length > 0, "Empty title");
        require(priority >= 1 && priority <= 5, "Priority must be 1-5");
        Task storage t = _tasks[msg.sender][_index(id)];
        Status old = t.status;
        t.title = title;
        t.priority = priority;
        t.status = status;
        emit TaskUpdated(msg.sender, id, title, priority, status);
        if (old != status) emit TaskStatusChanged(msg.sender, id, old, status);
    }

    function deleteTask(uint256 id) external {
        uint256 i = _index(id);
        Task[] storage list = _tasks[msg.sender];
        Task memory last = list[list.length - 1];
        list[i] = last;
        _indexPlusOne[msg.sender][last.id] = i + 1;
        list.pop();
        delete _indexPlusOne[msg.sender][id];
        emit TaskDeleted(msg.sender, id);
    }

    function getTasks(uint256 offset, uint256 limit) external view returns (Task[] memory) {
        return _query(0, false, Status.Pending, offset, limit);
    }

    function getTasksByPriority(uint8 priority, uint256 offset, uint256 limit) external view returns (Task[] memory) {
        require(priority >= 1 && priority <= 5, "Priority must be 1-5");
        return _query(priority, false, Status.Pending, offset, limit);
    }

    function getTasksByStatus(Status status, uint256 offset, uint256 limit) external view returns (Task[] memory) {
        return _query(0, true, status, offset, limit);
    }

    // priority 0 = any. offset/limit apply after filtering.
    function _query(uint8 priority, bool byStatus, Status status, uint256 offset, uint256 limit)
        private
        view
        returns (Task[] memory)
    {
        Task[] storage list = _tasks[msg.sender];
        uint256 size = limit < list.length ? limit : list.length;
        Task[] memory tmp = new Task[](size);
        uint256 matched = 0;
        uint256 count = 0;
        for (uint256 i = 0; i < list.length && count < size; i++) {
            Task storage t = list[i];
            if (priority != 0 && t.priority != priority) continue;
            if (byStatus && t.status != status) continue;
            if (matched++ < offset) continue;
            tmp[count++] = t;
        }
        Task[] memory result = new Task[](count);
        for (uint256 j = 0; j < count; j++) result[j] = tmp[j];
        return result;
    }

    function _index(uint256 id) private view returns (uint256) {
        uint256 p = _indexPlusOne[msg.sender][id];
        require(p != 0, "Task not found");
        return p - 1;
    }
}
