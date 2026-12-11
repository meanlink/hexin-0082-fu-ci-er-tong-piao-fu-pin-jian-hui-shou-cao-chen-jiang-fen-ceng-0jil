CREATE TABLE group_returns (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id bigint NOT NULL UNIQUE REFERENCES float_groups(id),
 round_id bigint NOT NULL,
 pass_id bigint NOT NULL UNIQUE,
 FOREIGN KEY(round_id,group_id) REFERENCES drop_rounds(id,group_id),
 FOREIGN KEY(pass_id,round_id) REFERENCES tray_passes(id,round_id)
);
