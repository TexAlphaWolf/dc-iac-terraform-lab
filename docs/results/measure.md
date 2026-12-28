# Measurement

tfaudit 1.0.0.

## Detection

On a crafted plan the audit raises exactly the expected findings (**4 of 4**, precision **100%**, recall **100%**): **match**.

## Regression trap

**5/5** edge cases pass: destroy-only resource skipped, no-op change dropped, denied CIDR found when nested in a list, glob type matches a versioned name, non-dict tags handled safely.
