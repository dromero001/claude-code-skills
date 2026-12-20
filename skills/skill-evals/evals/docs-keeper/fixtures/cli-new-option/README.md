# csvtool

Column statistics (count, minimum, maximum, mean) for a CSV file, from the command line.
Python 3.10+, standard library only.

> 🇪🇸 [LEEME.md](LEEME.md)

## Usage

```console
$ python -m csvtool sales.csv --column amount
count: 4
min: 3.5
max: 20.0
mean: 9.875
```

| Option | Meaning |
|---|---|
| `--column NAME` | column to summarise (required) |
| `--json` | print the result as JSON |

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md).
