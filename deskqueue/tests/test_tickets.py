import sqlite3
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from deskqueue.cli import main

from deskqueue.database import open_database
from deskqueue.models import Priority, Status
from deskqueue.repository import TicketRepository
from deskqueue.service import TicketError, TicketService


class TicketTests(unittest.TestCase):
    def setUp(self):
        self.connection = self.enterContext(open_database(":memory:"))
        self.repo = TicketRepository(self.connection)
        self.service = TicketService(self.repo)

    def test_search_and_priority_order(self):
        low = self.service.create("Login help", "Password reset", Priority.LOW)
        high = self.service.create("Account down", "LOGIN fails", Priority.HIGH)
        self.service.create("Printer", "Paper tray empty")
        self.assertEqual(
            [t.id for t in self.service.list_tickets(search="login")], [high.id, low.id]
        )
        self.assertEqual(self.service.list_tickets(status=Status.RESOLVED), [])
        self.assertEqual(
            self.service.list_tickets(search="login", priority=Priority.LOW), [low]
        )

    def test_lifecycle_and_history(self):
        ticket_id = self.service.create("Login help", "Password reset").id
        with self.assertRaisesRegex(TicketError, "Allowed: in_progress"):
            self.service.set_status(ticket_id, Status.RESOLVED)
        self.service.set_status(ticket_id, Status.IN_PROGRESS)
        self.service.comment(ticket_id, "Sent reset instructions")
        self.service.set_status(ticket_id, Status.RESOLVED)
        self.assertEqual(
            self.service.counts(),
            {Status.OPEN: 0, Status.IN_PROGRESS: 0, Status.RESOLVED: 1},
        )
        self.service.set_status(ticket_id, Status.OPEN)
        self.assertEqual(
            [event.kind for event in self.service.history(ticket_id)],
            ["created", "status", "comment", "status", "status"],
        )

    def test_invalid_input(self):
        with self.assertRaisesRegex(TicketError, "Title"):
            self.service.create("  ", "details")
        with self.assertRaisesRegex(TicketError, "Description"):
            self.service.create("Valid title", " ")
        with self.assertRaisesRegex(TicketError, "does not exist"):
            self.service.comment(42, "A note")
        ticket_id = self.service.create("Valid", "Details").id
        with self.assertRaisesRegex(TicketError, "Comment"):
            self.service.comment(ticket_id, " ")
        self.assertEqual(len(self.service.history(ticket_id)), 1)

    def test_failed_audit_write_rolls_back_status(self):
        ticket_id = self.service.create("Login help", "Password reset").id
        self.connection.execute("""
            CREATE TRIGGER reject_status_activity BEFORE INSERT ON activity
            WHEN NEW.kind = 'status' BEGIN SELECT RAISE(ABORT, 'cannot audit'); END;
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.service.set_status(ticket_id, Status.IN_PROGRESS)
        self.assertIs(self.service.get(ticket_id).status, Status.OPEN)
        self.assertEqual(len(self.service.history(ticket_id)), 1)

    def test_stale_status_update_does_not_add_activity(self):
        ticket_id = self.service.create("Login help", "Password reset").id
        self.service.set_status(ticket_id, Status.IN_PROGRESS)
        self.assertFalse(
            self.repo.update_status(ticket_id, Status.OPEN, Status.RESOLVED)
        )
        self.assertEqual(len(self.service.history(ticket_id)), 2)


class CliTests(unittest.TestCase):
    def test_persistence_and_exit_codes(self):
        with TemporaryDirectory() as directory:
            options = ["--db", str(Path(directory) / "desk.sqlite3")]
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(main([*options, "create", "Bug", "The app closed"]), 0)
                self.assertEqual(main([*options, "show", "1"]), 0)
                self.assertEqual(main([*options, "show", "99"]), 1)
            self.assertIn("The app closed", out.getvalue())
            self.assertIn("Ticket #99 does not exist", err.getvalue())
