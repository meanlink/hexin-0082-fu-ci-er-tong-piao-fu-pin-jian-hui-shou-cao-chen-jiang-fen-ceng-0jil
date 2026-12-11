def record(conn,key,actor,state,found,missing,mismatch):
    row=conn.execute("INSERT INTO tray_passes(round_id,checker_id,found_count,state,missing_ids,misfiled_ids) "
                     "VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
                     (key,actor,len(found),state,missing,mismatch)).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO tray_items(pass_id,round_id,piece_id,bin) VALUES (%s,%s,%s,%s)",
                           [(row["id"],key,x.piece_id,x.bin) for x in found])
    return row
