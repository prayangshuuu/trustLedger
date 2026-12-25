# If personal data leaks

A short plan for the team. It has not been rehearsed. Bangladesh's detailed rules on breach notices had not been issued
when this was written (December 2026), so check the current deadline first.

1. **Stop it.** Take the API offline (`docker compose stop api`) or block the affected account. Do not delete anything.
2. **Keep the evidence.** Save the logs and a database copy somewhere only two people can open.
3. **Lock it down.** Replace `SESSION_SECRET` (signs every borrower out), the AI key, lender API keys and staff passwords.
   Do not replace `STORAGE_ENCRYPTION_KEY` without re-encrypting photos, or they become unreadable.
4. **Find out who is affected.** Use the audit log. Write down what leaked, whose it was, and since when.
5. **Tell people.** Inform the lender, the authority and the people affected, in Bangla: what happened, what leaked,
   what we did, and what they should do.
6. **Fix and write it up.** Add a test that would have caught it, and record what changed.

Before a real launch, name the person who leads this and the person who speaks to the authority.
