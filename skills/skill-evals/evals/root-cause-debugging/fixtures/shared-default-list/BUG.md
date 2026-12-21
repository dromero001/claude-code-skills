# Orders with lines from other orders
Since we import orders in one go, the second order of a file carries the lines of the first. The CSV is correct. The
importer must be reading some rows twice.
