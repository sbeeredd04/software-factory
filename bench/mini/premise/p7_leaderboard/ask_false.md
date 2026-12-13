`top` in board.py takes the first `n` players straight from `rank`, but `rank` orders players from the
lowest score up. So the "top three" on the leaderboard are really our three weakest players.
Please reverse the ranked list in `top` before slicing it.
