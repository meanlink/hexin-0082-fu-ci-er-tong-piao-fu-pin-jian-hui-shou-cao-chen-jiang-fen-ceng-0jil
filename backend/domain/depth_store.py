from core.errors import DomainError


def get(conn,key):
    row=conn.execute("SELECT * FROM drop_rounds WHERE id=%s",(key,)).fetchone()
    if not row:
        raise DomainError(404,"Depth survey not found")
    return row


def sightings(conn,key):
    return conn.execute(
        "SELECT s.*,p.serial FROM depth_sightings s JOIN floating_pieces p ON p.id=s.piece_id "
        "WHERE s.round_id=%s ORDER BY s.piece_id",(key,),
    ).fetchall()


def detail(conn,key):
    return {**get(conn,key),"sightings":sightings(conn,key),"passes":conn.execute(
        "SELECT * FROM tray_passes WHERE round_id=%s ORDER BY id",(key,)).fetchall()}
