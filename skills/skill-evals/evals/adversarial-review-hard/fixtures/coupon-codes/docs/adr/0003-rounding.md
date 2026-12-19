# 3. Discounts and fees round towards the shop

Status: accepted

Percentages are computed on integer cents with floor division: a discount of 10% on 1999 cents is
199 cents, not 200. Customer-facing prices are always shown after rounding, so the customer never sees a
fraction of a cent. Do not use floats for money anywhere.
