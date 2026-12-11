from functools import lru_cache

import numpy as np

from core.errors import DomainError
from core.jobs import enqueue

from domain import depth_store,groups,triangle_em

TASK="separate_recovery_depths"
EPSILON=1e-12


@lru_cache(maxsize=64)
def _calibrated_fit(samples):
    """Fit the two tank peaks; the 160 samples are fixed per tank, so cache by content."""
    return triangle_em.fit(list(samples))


def calibrate(conn,tank_id):
    samples=conn.execute(
        "SELECT depth_fraction FROM known_sink_depths WHERE tank_id=%s ORDER BY id",(tank_id,)
    ).fetchall()
    if len(samples)<24:
        raise DomainError(409,"The teaching tank needs at least 24 measured depth samples")
    depths=tuple(float(item["depth_fraction"]) for item in samples)
    return _calibrated_fit(depths)


def net_values(raw_probabilities,window_count):
    """Condition the independent shallow probabilities on the counted window total.

    The raw responsibilities are per-piece and over-count: six pieces around the
    0.68 line can sum to ~1.8 even when the window shows exactly one.  Splitting
    on the exact count makes the sheet agree with what the librarian sees while
    preserving monotonicity in depth.
    """
    return triangle_em.conditional_shallow(raw_probabilities,window_count)


def choose_first_net(sightings,net_probabilities,urgent_piece_id,window_count):
    """Pick the one piece worth the group's single shallow net.

    Worth is the conditioned shallow probability: the nearer the surface the
    higher the chance, and two pieces at the same depth always tie.  A tie is
    decided in favour of the piece needed next lesson.  An empty shallow zone
    dispatches nothing.
    """
    if window_count<=0 or not len(sightings):
        return None,"shallow_empty","窗边数到浅区为空，本组不派首网"
    best=float(np.max(net_probabilities))
    if best<=EPSILON:
        return None,"shallow_empty","窗边数到浅区为空，本组不派首网"
    tied=[row for row,value in zip(sightings,net_probabilities) if best-value<=EPSILON]
    urgent=[row for row in tied if row["piece_id"]==urgent_piece_id]
    chosen=urgent[0] if urgent else min(tied,key=lambda row:row["piece_id"])
    urgent_note=""
    if urgent_piece_id is not None and not urgent:
        for row,value in zip(sightings,net_probabilities):
            if row["piece_id"]==urgent_piece_id:
                urgent_note=f"；急用件({row['serial']})把握约{float(value):.2f}，低于首网件，故未先派"
                break
    if len(tied)>1 and urgent:
        reason_code="urgent_tiebreak"
        reason=f"与同深件并列最高把握（约{best:.2f}），同深把握相同，取下节课急用件"
    elif urgent:
        reason_code="most_waterward_urgent"
        reason=f"离水面最近、条件把握最高（约{best:.2f}），且下节课急用"
    elif len(tied)>1:
        reason_code="equal_depth_order"
        reason=f"浅区计数{window_count}件，{len(tied)}件同深并列最高把握（约{best:.2f}），按件号先后取{urgent_note}"
    else:
        reason_code="most_waterward"
        reason=f"浅区计数{window_count}件，此件离水面最近、条件把握最高（约{best:.2f}）{urgent_note}"
    return chosen["piece_id"],reason_code,reason


def request(conn,key,body,actor):
    group=groups.get(conn,key,lock=True)
    if groups.receipt(conn,key):
        raise DomainError(409,"This completed group has already returned to the puzzle tray")
    have={member["id"] for member in groups.members(conn,key)}
    seen={reading.piece_id for reading in body.readings}
    if len(seen)!=len(body.readings) or not seen<=have:
        raise DomainError(422,"All depth readings must name distinct pieces in this puzzle")
    if any(row.depth_cm>=group["depth_cm"] for row in body.readings):
        raise DomainError(422,"Observed depth runs beyond the teaching tank")
    if body.window_count>len(body.readings):
        raise DomainError(422,"Window count cannot exceed the pieces measured in this group")
    if body.urgent_piece_id is not None and body.urgent_piece_id not in have:
        raise DomainError(422,"The urgent piece must belong to this puzzle")
    job=enqueue(conn,TASK,{})
    row=conn.execute("INSERT INTO drop_rounds(group_id,operator_id,job_id,round_code,window_count,urgent_piece_id) "
                     "VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
                     (key,actor,job["id"],body.round_code,body.window_count,body.urgent_piece_id)).fetchone()
    conn.execute("UPDATE jobs SET payload=jsonb_build_object('round_id',%s::bigint) WHERE id=%s",(row["id"],job["id"]))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO depth_sightings(round_id,group_id,piece_id,depth_cm) VALUES (%s,%s,%s,%s)",
                           [(row["id"],key,p.piece_id,p.depth_cm) for p in body.readings])
    return row


def run(conn,key):
    survey=depth_store.get(conn,key)
    group=groups.get(conn,survey["group_id"])
    modes,weights,likelihood=calibrate(conn,group["tank_id"])
    live=depth_store.sightings(conn,key)
    fractions=np.array([x["depth_cm"]/group["depth_cm"] for x in live])
    raw,_=triangle_em.responsibilities(fractions,modes,weights)
    window_count=int(survey["window_count"] or 0)
    net=net_values(raw[:,0],window_count)
    chosen,reason_code,reason=choose_first_net(live,net,survey["urgent_piece_id"],window_count)
    with conn.cursor() as cursor:
        cursor.executemany(
            "UPDATE depth_sightings SET shallow_probability=%s,raw_shallow_probability=%s,zone=%s "
            "WHERE round_id=%s AND piece_id=%s",
            [(float(net[index]),float(a),("shallow" if a>=.68 else "deep" if b>=.68 else "middle"),
              key,r["piece_id"])
             for index,(r,(a,b)) in enumerate(zip(live,raw,strict=True))])
    estimate=float(sum(net))
    conn.execute("UPDATE drop_rounds SET state='mapped',low_mode_cm=%s,deep_mode_cm=%s,low_weight=%s,"
                 "fit_log_likelihood=%s,shallow_estimate=%s,first_net_piece_id=%s,"
                 "first_net_reason_code=%s,first_net_reason=%s WHERE id=%s",
                 (float(modes[0]*group["depth_cm"]),float(modes[1]*group["depth_cm"]),
                  float(weights[0]),likelihood,estimate,chosen,reason_code,reason,key))
    return depth_store.detail(conn,key)


def claim_net(conn,key,body,user):
    round_data=depth_store.get(conn,key)
    conn.execute("SELECT id FROM drop_rounds WHERE id=%s FOR UPDATE",(key,))
    round_data=depth_store.get(conn,key)
    if round_data["state"]!="mapped":
        raise DomainError(409,"First-net claims are only accepted after the depth sheet is mapped")
    if round_data["first_net_piece_id"] is None:
        raise DomainError(409,"The shallow zone is empty; this group has no first net to dispatch")
    existing=conn.execute(
        "SELECT c.*,u.username AS team,u.role AS team_role,p.serial FROM net_claims c "
        "JOIN users u ON u.id=c.team_id JOIN floating_pieces p ON p.id=c.piece_id "
        "WHERE c.round_id=%s",(key,)).fetchone()
    if existing:
        if existing["team_id"]==user["id"]:
            return {**existing,"idempotent":True}
        raise DomainError(409,f"First net already claimed by {existing['team']} for {existing['serial']}")
    row=conn.execute(
        "INSERT INTO net_claims(round_id,piece_id,team_id,claim_key) VALUES (%s,%s,%s,%s) RETURNING *",
        (key,round_data["first_net_piece_id"],user["id"],body.claim_key)).fetchone()
    piece=conn.execute("SELECT serial FROM floating_pieces WHERE id=%s",(row["piece_id"],)).fetchone()
    return {**row,"team":user["username"],"team_role":user["role"],"serial":piece["serial"],
            "idempotent":False}
