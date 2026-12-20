# splitbill

Splits a restaurant bill between people. Amounts are in euros with cents.

```python
from splitbill import share
share(100.00, people=3)   # Decimal('33.33') each; the first person pays 33.34
```

How rounding works is explained in [docs/rounding.md](docs/rounding.md).
