# DeskQueue

DeskQueue is a local help desk for tracking support tickets from intake to resolution. It's a standalone Python project: it doesn't import the RAG application, use its Poetry environment, or call any API. Python 3.11+ with SQLite 3.35+ is enough to run it from source; the optional package install uses setuptools.

## Try it with sample tickets

From this directory, run these commands against a **new** `demo.sqlite3` file. They create two tickets and leave one resolved with a comment in its history.

```sh
python3 -m deskqueue --db demo.sqlite3 create "Login fails" "Password reset link has expired" --priority high
python3 -m deskqueue --db demo.sqlite3 create "Update billing email" "The customer changed teams" --priority low
python3 -m deskqueue --db demo.sqlite3 status 1 in_progress
python3 -m deskqueue --db demo.sqlite3 comment 1 "Sent a fresh reset link"
python3 -m deskqueue --db demo.sqlite3 status 1 resolved
python3 -m deskqueue --db demo.sqlite3 list --search reset
python3 -m deskqueue --db demo.sqlite3 show 1
python3 -m deskqueue --db demo.sqlite3 stats
```

The database is created automatically. Omit `--db` to use `deskqueue.sqlite3` in the current directory. Specify `--db` **before** the subcommand. To install the optional `deskqueue` console command in your own virtual environment, run `python -m pip install .` from this directory.

## What it does

| Command | Behavior |
| --- | --- |
| `create` | Open a ticket with a title, description, and `low`, `normal`, or `high` priority. |
| `list` | Filter by status or priority, and search title/description for a literal substring. Higher priorities appear first; ties use ascending ID. |
| `show` | Display the ticket and its creation, status changes, and comments in order. |
| `status` | Move through the ticket lifecycle. Resolve only after work has started; reopen a resolved ticket by moving it back to `open`. |
| `comment` | Add a note to an existing ticket. |
| `stats` | Count tickets in each status, including statuses with no tickets. |

| Current status | Allowed next statuses |
| --- | --- |
| `open` | `in_progress` |
| `in_progress` | `open`, `resolved` |
| `resolved` | `open` |

## Where the code lives

| Module | Responsibility |
| --- | --- |
| [`cli.py`](deskqueue/cli.py) | Parse arguments, call the service, and display output or errors. |
| [`service.py`](deskqueue/service.py) | Validate input, enforce the lifecycle, and surface business errors. |
| [`repository.py`](deskqueue/repository.py) | Query and update tickets and record activity using SQLite transactions. |
| [`database.py`](deskqueue/database.py) | Open the SQLite file, enable foreign keys, and create the schema. |
| [`models.py`](deskqueue/models.py) | Define tickets, activity records, and allowed status and priority values. |

`tickets` stores the current state. `activity` stores history and comments, with a foreign key back to `tickets.id`. Ticket creation, status changes, and comments each record their corresponding history inside the same transaction as the write. If writing history fails, the change rolls back.

Run the tests with:

```sh
python3 -m unittest discover -s tests -v
```

## Questions for a coding agent

- Trace `status 1 resolved` from the CLI to the two database writes. What happens if the ticket is still `open`?
- How does `list --search reset --priority high` combine its filters and decide the output order?
- Why does a status update include the previous status in its `WHERE` clause?
- Add a `--json` flag to `show` without changing its default output. Where should that logic and its tests live?
- Add an `assignee` field for existing databases. Would changing `CREATE TABLE IF NOT EXISTS` be enough, or would you need a migration?
