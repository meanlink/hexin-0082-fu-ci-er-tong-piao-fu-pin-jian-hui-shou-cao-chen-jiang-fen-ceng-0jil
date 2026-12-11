from core.errors import DomainError

from domain import depth_rounds


def run(conn,kind,payload):
    if kind!=depth_rounds.TASK:
        raise DomainError(422,"Unknown tank depth task")
    return depth_rounds.run(conn,payload["round_id"])
