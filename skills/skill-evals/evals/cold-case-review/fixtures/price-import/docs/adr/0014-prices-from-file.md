# ADR 14. Supplier prices are loaded from their file

Accepted, 2026-09-15. Replaces ADR 6.

The file is loaded every morning. The supplier now sends 4,000 prices a day and two people could not keep up.

A price that changes by more than 40 % is not applied: a person looks at it. A reference that we do not have is ignored.
