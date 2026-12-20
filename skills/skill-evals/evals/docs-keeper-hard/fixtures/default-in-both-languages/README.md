# ratesync

Downloads exchange rates every hour.

> 🇪🇸 [LEEME.md](LEEME.md)

## How it behaves

When the rates server does not answer, ratesync waits and tries again, up to 3 times (after 1, 2 and 4
seconds), before the hour is skipped.
