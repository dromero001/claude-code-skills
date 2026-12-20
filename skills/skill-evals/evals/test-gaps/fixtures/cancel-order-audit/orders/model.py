from dataclasses import dataclass


@dataclass
class Order:
    id: str
    status: str
    paid: bool
    amount: float
