import numpy as np

from core.errors import DomainError
from core.jobs import enqueue

from domain import depth_store,groups,triangle_em

TASK="separate_recovery_depths"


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
    job=enqueue(conn,TASK,{})
    row=conn.execute("INSERT INTO drop_rounds(group_id,operator_id,job_id,round_code) "
                     "VALUES (%s,%s,%s,%s) RETURNING *",(key,actor,job["id"],body.round_code)).fetchone()
    conn.execute("UPDATE jobs SET payload=jsonb_build_object('round_id',%s::bigint) WHERE id=%s",(row["id"],job["id"]))
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO depth_sightings(round_id,group_id,piece_id,depth_cm) VALUES (%s,%s,%s,%s)",
                           [(row["id"],key,p.piece_id,p.depth_cm) for p in body.readings])
    return row


def run(conn,key):
    survey=depth_store.get(conn,key)
    group=groups.get(conn,survey["group_id"])
    samples=conn.execute("SELECT depth_fraction FROM known_sink_depths WHERE tank_id=%s ORDER BY id",(group["tank_id"],)).fetchall()
    if len(samples)<24:
        raise DomainError(409,"The teaching tank needs at least 24 measured depth samples")
    modes,weights,likelihood=triangle_em.fit([item["depth_fraction"] for item in samples])
    live=depth_store.sightings(conn,key)
    probabilities,_=triangle_em.responsibilities(np.array([x["depth_cm"]/group["depth_cm"] for x in live]),modes,weights)
    with conn.cursor() as cursor:
        cursor.executemany("UPDATE depth_sightings SET shallow_probability=%s,zone=%s WHERE round_id=%s AND piece_id=%s",
                           [(float(a),("shallow" if a>=.68 else "deep" if b>=.68 else "middle"),key,r["piece_id"])
                            for r,(a,b) in zip(live,probabilities,strict=True)])
    conn.execute("UPDATE drop_rounds SET state='mapped',low_mode_cm=%s,deep_mode_cm=%s,low_weight=%s,fit_log_likelihood=%s WHERE id=%s",
                 (float(modes[0]*group["depth_cm"]),float(modes[1]*group["depth_cm"]),float(weights[0]),likelihood,key))
    return depth_store.detail(conn,key)
