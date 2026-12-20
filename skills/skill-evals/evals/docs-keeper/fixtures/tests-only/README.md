# slugify

Turns titles into URL slugs: lower case, ASCII only, words joined by `-`.

```python
>>> from slugify import slugify
>>> slugify("Crème Brûlée, 2 ways!")
'creme-brulee-2-ways'
```

Accents are removed; any character that is not a letter or a digit separates words.
