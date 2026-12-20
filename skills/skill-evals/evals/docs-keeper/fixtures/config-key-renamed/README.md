# price-proxy

A small HTTP service that caches prices from the upstream catalogue.

## Quick start

Create `config/default.yaml`:

```yaml
port: 8080
upstream_url: https://catalogue.example.com
cache_ttl: 300
```

Then run `python -m priceproxy`. Every setting is described in [docs/configuration.md](docs/configuration.md).
