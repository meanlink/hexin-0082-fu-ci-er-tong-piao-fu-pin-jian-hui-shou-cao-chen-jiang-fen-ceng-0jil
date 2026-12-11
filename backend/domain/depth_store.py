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
    return {**get(conn,key),"sightings":sightings(conn,key),
            "first_net":conn.execute(
                "SELECT d.first_net_piece_id AS piece_id,p.serial,d.first_net_reason_code AS reason_code,"
                "d.first_net_reason AS reason FROM drop_rounds d "
                "LEFT JOIN floating_pieces p ON p.id=d.first_net_piece_id WHERE d.id=%s",(key,)).fetchone(),
            "first_net_claim":conn.execute(
                "SELECT c.id,c.round_id,c.piece_id,c.team_id,c.claim_key,c.claimed_at,"
                "u.username AS team,u.role AS team_role,p.serial "
                "FROM net_claims c JOIN users u ON u.id=c.team_id "
                "JOIN floating_pieces p ON p.id=c.piece_id WHERE c.round_id=%s",(key,)).fetchone(),
            "passes":conn.execute(
                "SELECT * FROM tray_passes WHERE round_id=%s ORDER BY id",(key,)).fetchall()}
