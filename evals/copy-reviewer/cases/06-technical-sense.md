# 06-technical-sense

- **Expected verdict:** PASS
- **Expected category:** n/a
- **Why:** "unlock" (release a lock) and "robust to" (a design that survives a named failure) are used in their exact sense here. Listed words are blocking only as filler.
- **Platform:** LinkedIn post (the author's own)

## Text under review

```
A session-level advisory lock in Postgres survives COMMIT.

If the code forgets to unlock it, the lock stays with the connection. In a pool that doesn't reset sessions, a worker on another connection then finds the job "already running" and skips it, although nobody is running it.

pg_try_advisory_xact_lock is robust to that mistake: Postgres releases the lock when the transaction ends, whether it commits or rolls back.

The price is that the transaction has to stay open for as long as the job runs. For a job that takes minutes, would you pay that, or use a lease with an expiry in a table?
```
