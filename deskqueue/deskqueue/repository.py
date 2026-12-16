import sqlite3

from .models import Activity, Priority, Status, Ticket


class TicketRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    @staticmethod
    def _ticket(row: sqlite3.Row) -> Ticket:
        return Ticket(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            priority=Priority(row["priority"]),
            status=Status(row["status"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _record(self, ticket_id: int, kind: str, detail: str) -> None:
        self.connection.execute(
            "INSERT INTO activity (ticket_id, kind, detail) VALUES (?, ?, ?)",
            (ticket_id, kind, detail),
        )

    def create(self, title: str, description: str, priority: Priority) -> int:
        with self.connection:
            row = self.connection.execute(
                "INSERT INTO tickets (title, description, priority) VALUES (?, ?, ?) RETURNING id",
                (title, description, priority),
            ).fetchone()
            ticket_id = row["id"]
            self._record(ticket_id, "created", "Ticket opened")
        return ticket_id

    def get(self, ticket_id: int) -> Ticket | None:
        row = self.connection.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
        return self._ticket(row) if row is not None else None

    def list_tickets(
        self,
        *,
        status: Status | None = None,
        priority: Priority | None = None,
        search: str | None = None,
    ) -> list[Ticket]:
        filters, values = [], []
        if status is not None:
            filters.append("status = ?")
            values.append(status)
        if priority is not None:
            filters.append("priority = ?")
            values.append(priority)
        if search is not None:
            filters.append(
                "(instr(lower(title), lower(?)) > 0 OR instr(lower(description), lower(?)) > 0)"
            )
            values.extend((search, search))
        where = " WHERE " + " AND ".join(filters) if filters else ""
        rows = self.connection.execute(
            "SELECT * FROM tickets"
            + where
            + " ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END, id",
            values,
        )
        return [self._ticket(row) for row in rows]

    def update_status(self, ticket_id: int, previous: Status, target: Status) -> bool:
        with self.connection:
            cursor = self.connection.execute(
                "UPDATE tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND status = ?",
                (target, ticket_id, previous),
            )
            if cursor.rowcount != 1:
                return False
            self._record(ticket_id, "status", f"{previous} → {target}")
        return True

    def add_comment(self, ticket_id: int, body: str) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE tickets SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (ticket_id,),
            )
            self._record(ticket_id, "comment", body)

    def history(self, ticket_id: int) -> list[Activity]:
        rows = self.connection.execute(
            "SELECT kind, detail, created_at FROM activity WHERE ticket_id = ? ORDER BY id",
            (ticket_id,),
        )
        return [Activity(**dict(row)) for row in rows]

    def counts(self) -> dict[Status, int]:
        counts = dict.fromkeys(Status, 0)
        for row in self.connection.execute(
            "SELECT status, COUNT(*) AS total FROM tickets GROUP BY status"
        ):
            counts[Status(row["status"])] = row["total"]
        return counts
