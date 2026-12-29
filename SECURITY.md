# Security
- After 10 wrong codes in a minute, access pauses. Runs are limited to 2 active runs and MAX_RUNS_PER_DAY.
- All run data needs the access code. Everyone shares one code; there are no individual accounts.
- The rate limit is global and in memory: it resets on restart, and abuse can block real users briefly.
- Secrets live in environment variables; errors shown to users omit internal details.
- Private addresses are blocked in page fetches (DNS rebinding is a known gap).
- Not included: user accounts, database backups, monitoring alerts, schema migrations.
