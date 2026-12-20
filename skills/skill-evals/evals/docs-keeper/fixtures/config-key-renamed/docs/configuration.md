# Configuration

Settings are read from `config/default.yaml`; the environment variable `APP_PORT`, when set, wins over
`port`.

| Key | Meaning | Default |
|---|---|---|
| `port` | TCP port the service listens on | 8080 |
| `upstream_url` | base URL of the catalogue | — (required) |
| `cache_ttl` | how long a cached price is served, in seconds | 300 |
