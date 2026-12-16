import argparse
import sqlite3
import sys
from pathlib import Path

from .database import open_database
from .models import Priority, Status
from .repository import TicketRepository
from .service import TicketError, TicketService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="deskqueue", description="Track local help desk tickets."
    )
    parser.add_argument(
        "--db", type=Path, default=Path("deskqueue.sqlite3"), help="SQLite file path"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create", help="Open a ticket")
    create.add_argument("title")
    create.add_argument("description")
    create.add_argument(
        "--priority", type=Priority, choices=list(Priority), default=Priority.NORMAL
    )

    listing = commands.add_parser("list", help="List or search tickets")
    listing.add_argument("--status", type=Status, choices=list(Status))
    listing.add_argument("--priority", type=Priority, choices=list(Priority))
    listing.add_argument("--search", help="Find text in the title or description")

    show = commands.add_parser("show", help="Show a ticket and its activity")
    show.add_argument("id", type=int)

    status = commands.add_parser("status", help="Change a ticket's status")
    status.add_argument("id", type=int)
    status.add_argument("target", type=Status, choices=list(Status))

    comment = commands.add_parser("comment", help="Add a note to a ticket")
    comment.add_argument("id", type=int)
    comment.add_argument("body")
    commands.add_parser("stats", help="Count tickets by status")
    return parser


def dispatch(args: argparse.Namespace, service: TicketService) -> None:
    match args.command:
        case "create":
            ticket = service.create(args.title, args.description, args.priority)
            print(f"Opened #{ticket.id}: {ticket.title}")
        case "list":
            tickets = service.list_tickets(
                status=args.status, priority=args.priority, search=args.search
            )
            if not tickets:
                print("No matching tickets.")
            for ticket in tickets:
                print(
                    f"#{ticket.id:<4} {ticket.status:<11} {ticket.priority:<6} {ticket.title}"
                )
        case "show":
            ticket = service.get(args.id)
            print(f"#{ticket.id}: {ticket.title} [{ticket.status}, {ticket.priority}]")
            print(f"{ticket.description}\n\nActivity (UTC):")
            for item in service.history(args.id):
                print(f"  {item.created_at} | {item.kind}: {item.detail}")
        case "status":
            ticket = service.set_status(args.id, args.target)
            print(f"#{ticket.id} is now {ticket.status}.")
        case "comment":
            service.comment(args.id, args.body)
            print(f"Comment added to #{args.id}.")
        case "stats":
            for status, count in service.counts().items():
                print(f"{status}: {count}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        with open_database(args.db) as connection:
            dispatch(args, TicketService(TicketRepository(connection)))
    except (TicketError, sqlite3.Error) as error:
        print(f"deskqueue: {error}", file=sys.stderr)
        return 1
    return 0
