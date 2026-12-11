from random import Random


def seed(conn):
    tank=conn.execute("INSERT INTO recovery_tanks(code,depth_cm) VALUES ('SCI-TANK-40',40) "
                      "ON CONFLICT DO NOTHING RETURNING id").fetchone()
    if not tank:
        return
    grp=conn.execute("INSERT INTO float_groups(code,tank_id) VALUES ('FLOAT-GROUP-8',%s) RETURNING id",(tank["id"],)).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO floating_pieces(group_id,serial,shape) VALUES (%s,%s,%s)",
                           [(grp["id"],f"PIECE-{i:02}",shape) for i,shape in enumerate(
                               ("弧块","圆孔","叶片","桥角","半月","方窗"),1)])
        rng=Random(82)
        cursor.executemany("INSERT INTO known_sink_depths(tank_id,depth_fraction) VALUES (%s,%s)",
                           [(tank["id"],rng.triangular(a,b,m)) for a,b,m in [(0,.72,.2),(.28,1,.79)] for _ in range(80)])
