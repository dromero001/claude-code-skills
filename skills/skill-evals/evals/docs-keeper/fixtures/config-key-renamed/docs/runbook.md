# Runbook

## Restarting
`systemctl restart price-proxy`. The cache is in memory and starts empty.

## Upstream down
Cached prices keep being served until they expire; after that requests fail with 502.
