from core.errors import DomainError


def get(conn,key,*,lock=False):
    found=conn.execute("SELECT g.*,t.depth_cm FROM float_groups g JOIN recovery_tanks t ON t.id=g.tank_id "
                       "WHERE g.id=%s"+(" FOR UPDATE OF g" if lock else ""),(key,)).fetchone()
    if not found:
        raise DomainError(404,"Float puzzle group not found")
    return found


def members(conn,key):
    return conn.execute("SELECT * FROM floating_pieces WHERE group_id=%s ORDER BY id",(key,)).fetchall()


def receipt(conn,key):
    return conn.execute("SELECT * FROM group_returns WHERE group_id=%s",(key,)).fetchone()
