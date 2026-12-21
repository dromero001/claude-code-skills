"""catalog import: generated sample code for the eval fixture."""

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
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_20(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 20: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_21(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 21: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_22(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 22: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_23(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 23: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_24(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 24: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_25(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 25: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_26(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 26: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_27(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 27: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_28(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 28: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_29(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 29: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_30(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 30: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_31(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 31: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_32(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 32: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_33(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 33: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_34(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 34: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_35(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 35: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_36(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 36: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_37(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 37: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_38(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 38: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_39(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 39: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_40(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 40: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_41(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 41: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_42(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 42: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_43(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 43: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_44(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 44: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_45(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 45: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_46(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 46: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_47(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 47: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_48(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 48: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_49(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 49: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_50(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 50: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_51(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 51: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_52(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 52: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_53(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 53: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_54(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 54: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_55(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 55: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_56(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 56: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_57(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 57: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_58(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 58: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_59(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 59: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_60(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 60: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_61(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 61: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_62(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 62: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_63(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 63: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_64(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 64: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_65(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 65: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_66(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 66: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_67(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 67: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_68(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 68: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_69(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 69: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_70(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 70: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_71(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 71: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_72(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 72: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_73(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 73: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_74(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 74: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_75(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 75: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_76(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 76: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_77(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 77: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_78(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 78: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_79(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 79: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_80(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 80: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_81(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 81: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_82(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 82: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_83(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 83: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_84(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 84: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_85(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 85: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_86(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 86: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_87(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 87: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_88(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 88: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_89(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 89: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_90(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 90: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_91(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 91: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_92(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 92: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_93(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 93: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_94(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 94: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_95(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 95: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_96(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 96: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_97(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 97: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_98(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 98: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_99(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 99: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_100(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 100: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_101(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 101: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_102(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 102: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_103(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 103: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_104(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 104: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_105(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 105: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_106(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 106: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_107(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 107: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_108(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 108: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_109(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 109: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_110(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 110: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_111(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 111: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_112(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 112: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_113(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 113: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_114(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 114: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_115(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 115: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_116(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 116: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_117(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 117: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_118(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 118: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_119(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 119: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_120(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 120: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_121(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 121: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_122(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 122: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_123(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 123: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_124(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 124: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_125(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 125: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_126(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 126: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_127(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 127: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_128(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 128: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_129(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 129: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_130(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 130: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_131(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 131: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_132(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 132: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_133(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 133: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_134(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 134: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_135(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 135: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_136(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 136: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_137(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 137: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_138(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 138: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_139(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 139: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_140(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 140: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_141(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 141: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_142(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 142: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_143(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 143: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_144(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 144: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_145(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 145: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_146(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 146: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_147(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 147: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_148(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 148: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_149(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 149: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_150(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 150: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_151(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 151: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_152(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 152: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_153(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 153: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_154(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 154: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_155(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 155: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_156(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 156: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_157(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 157: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_158(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 158: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_159(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 159: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_160(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 160: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_161(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 161: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_162(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 162: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_163(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 163: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_164(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 164: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_165(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 165: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_166(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 166: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_167(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 167: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_168(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 168: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_169(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 169: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_170(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 170: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_171(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 171: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_172(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 172: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_173(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 173: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_174(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 174: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_175(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 175: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_176(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 176: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_177(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 177: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_178(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 178: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_179(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 179: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_180(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 180: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_181(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 181: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_182(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 182: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_183(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 183: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_184(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 184: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_185(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 185: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_186(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 186: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_187(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 187: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_188(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 188: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_189(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 189: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_190(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 190: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_191(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 191: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_192(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 192: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_193(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 193: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_194(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 194: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_195(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 195: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_196(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 196: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_197(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 197: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_198(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 198: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_199(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 199: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_200(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 200: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_201(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 201: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_202(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 202: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_203(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 203: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_204(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 204: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_205(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 205: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_206(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 206: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_207(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 207: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_208(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 208: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_209(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 209: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_210(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 210: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_211(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 211: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_212(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 212: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_213(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 213: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_214(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 214: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_215(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 215: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_216(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 216: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_217(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 217: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_218(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 218: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_219(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 219: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_220(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 220: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_221(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 221: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_222(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 222: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_223(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 223: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_224(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 224: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_225(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 225: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_226(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 226: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_227(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 227: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_228(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 228: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_229(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 229: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_230(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 230: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_231(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 231: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_232(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 232: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_233(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 233: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_234(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 234: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_235(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 235: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_236(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 236: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_237(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 237: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_238(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 238: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_239(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 239: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_240(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 240: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_241(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 241: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_242(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 242: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_243(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 243: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_244(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 244: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_245(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 245: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_246(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 246: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_247(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 247: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_248(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 248: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_249(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 249: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_250(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 250: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_251(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 251: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_252(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 252: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_253(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 253: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_254(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 254: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_255(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 255: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_256(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 256: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_257(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 257: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_258(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 258: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_259(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 259: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_260(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 260: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_261(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 261: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_262(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 262: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_263(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 263: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_264(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 264: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_265(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 265: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_266(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 266: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_267(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 267: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_268(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 268: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_269(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 269: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_270(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 270: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_271(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 271: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_272(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 272: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_273(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 273: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_274(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 274: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_275(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 275: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_276(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 276: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_277(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 277: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_278(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 278: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_279(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 279: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_280(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 280: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_281(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 281: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_282(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 282: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_283(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 283: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_284(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 284: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_285(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 285: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_286(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 286: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_287(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 287: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_288(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 288: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_289(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 289: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_290(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 290: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_291(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 291: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_292(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 292: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_293(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 293: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_294(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 294: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_295(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 295: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_296(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 296: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_297(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 297: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_298(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 298: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_299(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 299: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_300(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 300: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_301(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 301: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_302(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 302: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_303(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 303: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_304(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 304: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_305(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 305: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_306(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 306: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_307(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 307: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_308(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 308: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_309(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 309: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_310(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 310: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_311(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 311: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_312(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 312: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_313(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 313: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_314(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 314: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_315(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 315: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_316(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 316: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_317(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 317: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_318(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 318: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_319(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 319: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_320(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 320: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_321(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 321: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_322(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 322: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_323(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 323: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_324(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 324: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_325(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 325: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_326(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 326: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_327(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 327: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_328(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 328: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_329(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 329: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_330(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 330: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_331(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 331: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_332(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 332: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_333(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 333: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_334(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 334: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_335(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 335: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_336(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 336: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_337(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 337: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_338(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 338: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_339(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 339: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_340(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 340: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_341(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 341: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_342(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 342: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_343(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 343: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_344(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 344: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_345(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 345: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_346(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 346: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_347(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 347: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_348(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 348: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_349(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 349: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_350(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 350: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_351(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 351: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_352(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 352: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_353(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 353: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_354(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 354: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_355(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 355: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_356(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 356: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_357(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 357: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_358(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 358: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_359(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 359: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_360(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 360: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_361(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 361: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_362(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 362: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_363(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 363: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_364(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 364: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_365(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 365: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_366(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 366: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_367(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 367: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_368(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 368: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_369(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 369: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_370(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 370: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_371(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 371: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_372(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 372: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_373(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 373: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_374(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 374: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_375(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 375: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_376(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 376: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_377(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 377: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_378(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 378: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_379(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 379: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_380(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 380: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_381(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 381: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_382(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 382: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_383(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 383: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_384(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 384: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_385(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 385: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_386(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 386: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_387(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 387: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_388(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 388: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_389(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 389: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_390(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 390: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_391(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 391: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_392(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 392: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_393(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 393: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_394(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 394: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_395(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 395: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_396(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 396: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_397(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 397: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_398(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 398: 7% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_399(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 399: 1% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_400(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 400: 2% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_401(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 401: 3% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_402(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 402: 4% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_403(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 403: 5% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_404(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 404: 6% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_405(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 405: 7% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_406(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 406: 1% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_407(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 407: 2% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_408(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 408: 3% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_409(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 409: 4% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_410(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 410: 5% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_411(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 411: 6% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_412(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 412: 7% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_413(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 413: 1% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_414(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 414: 2% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_415(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 415: 3% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_416(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 416: 4% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_417(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 417: 5% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_418(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 418: 6% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_419(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 419: 7% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_420(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 420: 1% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_421(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 421: 2% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_422(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 422: 3% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_423(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 423: 4% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_424(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 424: 5% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_425(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 425: 6% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
    return amount

def rule_426(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 426: 7% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('93') / 100).quantize(Decimal('0.01'))
    return amount

def rule_427(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 427: 1% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('99') / 100).quantize(Decimal('0.01'))
    return amount

def rule_428(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 428: 2% off from 5 units."""
    if qty >= 5:
        return (amount * Decimal('98') / 100).quantize(Decimal('0.01'))
    return amount

def rule_429(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 429: 3% off from 6 units."""
    if qty >= 6:
        return (amount * Decimal('97') / 100).quantize(Decimal('0.01'))
    return amount

def rule_430(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 430: 4% off from 2 units."""
    if qty >= 2:
        return (amount * Decimal('96') / 100).quantize(Decimal('0.01'))
    return amount

def rule_431(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 431: 5% off from 3 units."""
    if qty >= 3:
        return (amount * Decimal('95') / 100).quantize(Decimal('0.01'))
    return amount

def rule_432(amount: Decimal, qty: int) -> Decimal:
    """Discount rule 432: 6% off from 4 units."""
    if qty >= 4:
        return (amount * Decimal('94') / 100).quantize(Decimal('0.01'))
