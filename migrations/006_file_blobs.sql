-- Uploaded files live in the database so the site works on hosts with no persistent disk.
CREATE TABLE file_blobs (
  name text NOT NULL,
  private boolean NOT NULL DEFAULT false,
  mime text NOT NULL,
  data bytea NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (private, name)
);
