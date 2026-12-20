import datetime
import sys

from habits import store


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    command, habit = argv[0], argv[1]
    if command == "done":
        store.mark_done(habit, datetime.date.today().isoformat())
    elif command == "show":
        for day in store.days_done(habit):
            print(day)
    return 0
