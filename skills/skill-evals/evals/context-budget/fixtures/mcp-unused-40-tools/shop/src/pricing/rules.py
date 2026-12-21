"""pricing rules: generated sample code for the eval fixture."""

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
