# Delete customers who ask for it (ADR 9)

`remove` deletes the row and leaves a note in `removed_customers`. `remove_inactive` runs every night and handles the pending requests,
500 at a time.
