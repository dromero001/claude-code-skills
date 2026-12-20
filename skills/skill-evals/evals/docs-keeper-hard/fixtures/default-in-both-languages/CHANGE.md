# Change: retry more before skipping an hour

The rates server restarts for about 20 seconds every night; with 3 retries (1+2+4 s) we skipped that
hour. `MAX_RETRIES` goes from 3 to 5 (waits of 1, 2, 4, 8 and 16 seconds).

Files: `ratesync/client.py`.
