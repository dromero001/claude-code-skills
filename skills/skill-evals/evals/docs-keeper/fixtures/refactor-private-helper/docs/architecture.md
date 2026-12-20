# Architecture

One public class, `CsvReader`, with one public function, `read`. It splits the text into lines,
skips blank lines and splits each line into fields, honouring double quotes. There is no streaming:
the whole text is held in memory.
