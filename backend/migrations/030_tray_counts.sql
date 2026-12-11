CREATE TABLE tray_passes (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 round_id bigint NOT NULL REFERENCES drop_rounds(id),
 checker_id bigint NOT NULL REFERENCES users(id),
 found_count integer NOT NULL CHECK(found_count>0),
 state text NOT NULL CHECK(state IN ('missing','wrong_zone','complete')),
 missing_ids bigint[] NOT NULL,
 misfiled_ids bigint[] NOT NULL,
 UNIQUE(id,round_id)
);
CREATE TABLE tray_items (
 pass_id bigint NOT NULL,
 round_id bigint NOT NULL,
 piece_id bigint NOT NULL,
 bin text NOT NULL CHECK(bin IN ('shallow','deep','middle')),
 PRIMARY KEY(pass_id,piece_id),
 FOREIGN KEY(pass_id,round_id) REFERENCES tray_passes(id,round_id),
 FOREIGN KEY(round_id,piece_id) REFERENCES depth_sightings(round_id,piece_id)
);
