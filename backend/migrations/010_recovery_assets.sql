CREATE TABLE recovery_tanks (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code text NOT NULL UNIQUE,
 depth_cm double precision NOT NULL CHECK(depth_cm>0)
);
CREATE TABLE float_groups (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 code text NOT NULL UNIQUE,
 tank_id bigint NOT NULL REFERENCES recovery_tanks(id)
);
CREATE TABLE floating_pieces (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 group_id bigint NOT NULL REFERENCES float_groups(id),
 serial text NOT NULL UNIQUE,
 shape text NOT NULL,
 UNIQUE(id,group_id)
);
CREATE TABLE known_sink_depths (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tank_id bigint NOT NULL REFERENCES recovery_tanks(id),
 depth_fraction double precision NOT NULL CHECK(depth_fraction>0 AND depth_fraction<1)
);
