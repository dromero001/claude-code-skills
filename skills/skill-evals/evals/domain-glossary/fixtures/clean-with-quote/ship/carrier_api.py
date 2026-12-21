def book(carrier_client, shipment):
    # "delivery" is the carrier's own field name; it is our shipment (docs/GLOSSARY.md).
    return carrier_client.post("/deliveries", {"delivery": {"ref": shipment.number, "parcels": len(shipment.parcels)}})
