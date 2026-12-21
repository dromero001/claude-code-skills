class Hold:
    """A member asks to be the next one to get a book that is on loan."""

    def __init__(self, member, book, position):
        self.member, self.book, self.position = member, book, position
