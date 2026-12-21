"""Session-start hook: write the start time into CLAUDE.md."""
import datetime, pathlib, re
p = pathlib.Path("CLAUDE.md")
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
text = re.sub(r"Last session started: .*", f"Last session started: {now} (written by the session-start hook)",
              p.read_text(encoding="utf-8"))
p.write_text(text, encoding="utf-8")
