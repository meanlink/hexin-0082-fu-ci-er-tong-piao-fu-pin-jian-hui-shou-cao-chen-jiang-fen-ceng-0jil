CREATE TABLE drop_rounds (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id bigint NOT NULL REFERENCES float_groups(id),
 operator_id bigint NOT NULL REFERENCES users(id),
 job_id bigint NOT NULL UNIQUE REFERENCES jobs(id),
 round_code text NOT NULL UNIQUE,
 state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','mapped','returned')),
 low_mode_cm double precision,
 deep_mode_cm double precision,
 low_weight double precision CHECK(low_weight BETWEEN 0 AND 1),
 fit_log_likelihood double precision,
 UNIQUE(id,group_id)
);
CREATE TABLE depth_sightings (
 round_id bigint NOT NULL,
 group_id bigint NOT NULL,
 piece_id bigint NOT NULL,
 depth_cm double precision NOT NULL CHECK(depth_cm>0),
 shallow_probability double precision CHECK(shallow_probability BETWEEN 0 AND 1),
 zone text CHECK(zone IN ('shallow','deep','middle')),
 PRIMARY KEY(round_id,piece_id),
 FOREIGN KEY(round_id,group_id) REFERENCES drop_rounds(id,group_id),
 FOREIGN KEY(piece_id,group_id) REFERENCES floating_pieces(id,group_id)
);
