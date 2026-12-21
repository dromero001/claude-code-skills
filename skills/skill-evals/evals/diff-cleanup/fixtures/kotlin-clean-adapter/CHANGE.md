# Exchange rates from the bank's API
New adapter for the `Rates` port. When the API fails, the use case expects `RatesUnavailable`; operations asked for a
warning in the log with the currency.
