# Proposal
1. A daily job downloads the CSV from the supplier's SFTP server.
2. Three retries, five minutes apart, when the server does not answer.
3. New SKUs are inserted, existing ones updated.
4. Rejected rows go to a report file with row number and reason.
5. An unreadable file moves to `quarantine/` and an e-mail goes to operations.
6. Products that are not in the file stay unchanged.
