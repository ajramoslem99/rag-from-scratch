from .models import Activity, Priority, Status, Ticket
from .repository import TicketRepository


class TicketError(Exception):
    """An operation could not be completed under the help desk's rules."""


_TRANSITIONS = {
    Status.OPEN: {Status.IN_PROGRESS},
    Status.IN_PROGRESS: {Status.OPEN, Status.RESOLVED},
    Status.RESOLVED: {Status.OPEN},
}


class TicketService:
    def __init__(self, repository: TicketRepository):
        self.repository = repository

    def create(
        self, title: str, description: str, priority: Priority = Priority.NORMAL
    ) -> Ticket:
        title, description = title.strip(), description.strip()
        if not title or len(title) > 120:
            raise TicketError("Title must contain 1–120 characters.")
        if not description:
            raise TicketError("Description cannot be blank.")
        return self.get(self.repository.create(title, description, priority))

    def get(self, ticket_id: int) -> Ticket:
        ticket = self.repository.get(ticket_id)
        if ticket is None:
            raise TicketError(f"Ticket #{ticket_id} does not exist.")
        return ticket

    def list_tickets(
        self,
        *,
        status: Status | None = None,
        priority: Priority | None = None,
        search: str | None = None,
    ) -> list[Ticket]:
        return self.repository.list_tickets(
            status=status, priority=priority, search=search
        )

    def set_status(self, ticket_id: int, target: Status) -> Ticket:
        previous = self.get(ticket_id).status
        if target not in _TRANSITIONS[previous]:
            allowed = ", ".join(sorted(_TRANSITIONS[previous]))
            raise TicketError(
                f"Cannot change {previous} to {target}. Allowed: {allowed}."
            )
        if not self.repository.update_status(ticket_id, previous, target):
            raise TicketError(f"Ticket #{ticket_id} changed; reload it and try again.")
        return self.get(ticket_id)

    def comment(self, ticket_id: int, body: str) -> None:
        if not (body := body.strip()):
            raise TicketError("Comment cannot be blank.")
        self.get(ticket_id)
        self.repository.add_comment(ticket_id, body)

    def history(self, ticket_id: int) -> list[Activity]:
        self.get(ticket_id)
        return self.repository.history(ticket_id)

    def counts(self) -> dict[Status, int]:
        return self.repository.counts()
