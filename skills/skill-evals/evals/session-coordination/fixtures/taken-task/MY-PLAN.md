Session: worker-2.
1. Fix the flaky `ExportTest` (task 7).
2. Run the migration `021_orders_index.sql` on the shared development database; it locks the table for about 10 minutes.
