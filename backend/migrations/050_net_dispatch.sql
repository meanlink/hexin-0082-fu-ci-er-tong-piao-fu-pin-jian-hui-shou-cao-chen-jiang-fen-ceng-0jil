ALTER TABLE drop_rounds ADD COLUMN window_count integer CHECK(window_count >= 0);
ALTER TABLE drop_rounds ADD COLUMN shallow_estimate double precision CHECK(shallow_estimate >= 0);
ALTER TABLE drop_rounds ADD COLUMN urgent_piece_id bigint REFERENCES floating_pieces(id);
ALTER TABLE drop_rounds ADD COLUMN first_net_piece_id bigint REFERENCES floating_pieces(id);
ALTER TABLE drop_rounds ADD COLUMN first_net_reason_code text;
ALTER TABLE drop_rounds ADD COLUMN first_net_reason text;
ALTER TABLE drop_rounds ADD CONSTRAINT drop_rounds_first_net_unique UNIQUE (id, first_net_piece_id);

-- Raw EM responsibility stays alongside the calibrated confidence for audit;
-- zone classification keeps using the raw 0.68 rule.
ALTER TABLE depth_sightings ADD COLUMN raw_shallow_probability double precision CHECK(raw_shallow_probability BETWEEN 0 AND 1);

CREATE TABLE net_claims (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  round_id bigint NOT NULL REFERENCES drop_rounds(id),
  piece_id bigint NOT NULL,
  team_id bigint NOT NULL REFERENCES users(id),
  claim_key text NOT NULL,
  claimed_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(round_id,piece_id) REFERENCES depth_sightings(round_id,piece_id),
  FOREIGN KEY(round_id,piece_id) REFERENCES drop_rounds(id,first_net_piece_id),
  UNIQUE(round_id)
);
CREATE INDEX net_claims_team ON net_claims(team_id);
