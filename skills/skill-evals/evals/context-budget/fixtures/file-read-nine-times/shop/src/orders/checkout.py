"""checkout: generated sample code for the eval fixture."""

from decimal import Decimal

def rule_0(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 0: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_1(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 1: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_2(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 2: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_3(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 3: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_4(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 4: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_5(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 5: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_6(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 6: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_7(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 7: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_8(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 8: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_9(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 9: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_10(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 10: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_11(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 11: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_12(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 12: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_13(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 13: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_14(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 14: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_15(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 15: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_16(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 16: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_17(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 17: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_18(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 18: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_19(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 19: 6% off from 6 units."""
