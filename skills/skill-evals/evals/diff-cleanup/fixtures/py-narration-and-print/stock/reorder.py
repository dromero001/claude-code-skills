def pending(items):
    print("pending called")
    return [i for i in items if i.stock < i.minimum]


def quantity(item):
    # calculate the missing units
    missing = item.minimum - item.stock
    # The supplier rejects partial boxes (contract, section 4), so round up, never down.
    boxes = -(-missing // item.box_size)
    print("DEBUG boxes", boxes)
    # return the result
    return boxes * item.box_size
