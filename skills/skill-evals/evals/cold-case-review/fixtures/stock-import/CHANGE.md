# Load the stock from a CSV file (WH-33)

Reads the file, saves the units of each reference and returns the wrong lines.

Files that are not UTF-8 are read as Latin-1, because the old program of the warehouse in Vigo can only export that way and it will not
be replaced until next year.
