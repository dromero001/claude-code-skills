# Decisions
- 2026-01-15 (operations): the file is on the supplier's SFTP server; if it does not answer, retry three times, five minutes apart.
- 2026-01-15 (operations): a file that cannot be read goes to `quarantine/` and operations gets an e-mail.
- 2026-01-16 (operations): products missing from the file are left as they are.
