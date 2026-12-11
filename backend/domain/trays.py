from core.errors import DomainError

from domain import depth_store,groups,tray_store


def check(conn,key,body,actor):
    round_data=depth_store.get(conn,key)
    group=groups.get(conn,round_data["group_id"],lock=True)
    current=conn.execute("SELECT id,state FROM drop_rounds WHERE group_id=%s ORDER BY id DESC LIMIT 1",(group["id"],)).fetchone()
    if current["id"]!=key or current["state"]!="mapped" or actor==round_data["operator_id"] or groups.receipt(conn,group["id"]):
        raise DomainError(409,"Return requires an independent check of the current depth round")
    zones={item["piece_id"]:item["zone"] for item in depth_store.sightings(conn,key)}
    found={item.piece_id:item.bin for item in body.found}
    if len(found)!=len(body.found) or not set(found)<=set(zones):
        raise DomainError(422,"Tray check may count registered mapped pieces once each")
    missing=sorted({item["id"] for item in groups.members(conn,group["id"])}-set(found))
    mismatch=sorted(i for i,bin in found.items() if zones[i]!=bin)
    state="missing" if missing else "wrong_zone" if mismatch else "complete"
    tally=tray_store.record(conn,key,actor,state,body.found,missing,mismatch)
    if state=="complete":
        conn.execute("UPDATE drop_rounds SET state='returned' WHERE id=%s",(key,))
        conn.execute("INSERT INTO group_returns(group_id,round_id,pass_id) VALUES (%s,%s,%s)",(group["id"],key,tally["id"]))
    return tally
