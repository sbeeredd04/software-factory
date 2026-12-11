`get_limit` in plans.py returns 0 for plans with unlimited uploads, so `can_upload` in
uploads.py blocks every unlimited user. Please change `can_upload` so a limit of 0 counts as
unlimited.
