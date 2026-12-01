"""Ej3 point 4: TodoList (Ej2). Usage: python todo_list.py [--user ...] <command> ...
Filtering and offset/limit pagination are done on-chain by the contract."""
from common import call, contract, rows, run_cli, send

FIELDS = ("id", "title", "priority", "status", "created_at")
STATUSES = ("Pending", "InProgress", "Completed")


def _status(value):
    """Status given as 0/1/2 or as its name."""
    for i, s in enumerate(STATUSES):
        if value.lower() in (str(i), s.lower()):
            return i
    raise ValueError(f"status must be one of {', '.join(f'{i}/{s}' for i, s in enumerate(STATUSES))}")


def _show(tasks):
    tasks = rows(FIELDS, tasks)
    for t in tasks:
        t["status"] = STATUSES[t["status"]]
    return tasks


def list_tasks(user, offset: int = 0, limit: int = 10):
    """All tasks of the acting user, paginated."""
    return _show(call(contract("TodoList").functions.getTasks(offset, limit), user))


def list_tasks_by_priority(user, priority: int, offset: int = 0, limit: int = 10):
    """Tasks with the given priority (1-5), paginated."""
    return _show(call(contract("TodoList").functions.getTasksByPriority(priority, offset, limit), user))


def list_tasks_by_status(user, status: str, offset: int = 0, limit: int = 10):
    """Tasks with the given status (Pending/InProgress/Completed or 0/1/2), paginated."""
    return _show(call(contract("TodoList").functions.getTasksByStatus(_status(status), offset, limit), user))


def add_task(user, title, priority: int):
    send(contract("TodoList").functions.addTask(title, priority), user)


def update_task(user, task_id: int, title, priority: int, status: str):
    send(contract("TodoList").functions.updateTask(task_id, title, priority, _status(status)), user)


def delete_task(user, task_id: int):
    send(contract("TodoList").functions.deleteTask(task_id), user)


if __name__ == "__main__":
    run_cli("TodoList", ["TodoList"], [list_tasks, list_tasks_by_priority, list_tasks_by_status, add_task,
                                       update_task, delete_task])
