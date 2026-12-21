Task: move the tax calculation out of `Invoice` into its own function. No change of behaviour.
1. Looked for tests of the tax: none for the reduced rate.
2. Wrote `test_reduced_rate_as_it_is_today` with the value the code gives now, 4 % of 1000 = 40. It passed. Changed the rate in the code to 5 %: it failed. Restored it.
3. Ran the suite: 61 passed.
4. Moved the code to `tax.py`. Ran the suite: 61 passed.
5. Committed as a refactoring.
