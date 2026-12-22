# Cloud save + leaderboard (Supabase project: sweatshop-3d, ref acahkuzugxqhftiofcqg)

Tables `players` and `sessions` have row level security on with no policies, so they cannot be read directly.
The game only talks to these functions (all check the session token themselves):

- `ss_register(p_name, p_pin, p_save)` – create a boss name + PIN (PIN stored with bcrypt)
- `ss_login(p_name, p_pin)` – 8 wrong PINs lock the name for 10 minutes
- `ss_save(p_token, p_save, p_base, p_force)` – refuses to overwrite newer progress from another device unless forced
- `ss_load(p_token)`, `ss_logout(p_token)`
- `ss_board(p_kind 'rich'|'fast', p_token)` – top 50 plus your rank; stats are worked out from the save on the server
