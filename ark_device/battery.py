"""Convert a single-cell LiPo/Li-ion voltage to an approximate charge percentage."""

# Resting-voltage curve of a typical 3.7 V cell (voltage, percent). Under load the voltage sags,
# so treat the result as a rough estimate and measure your own cell if accuracy matters.
CURVE = [(3.30, 0), (3.50, 5), (3.60, 15), (3.70, 35), (3.80, 55), (3.90, 70), (4.00, 82), (4.10, 93), (4.20, 100)]


def lipo_percent(voltage):
    """Linear interpolation on CURVE. Values outside the range are clamped to 0 or 100."""
    if voltage <= CURVE[0][0]:
        return 0
    if voltage >= CURVE[-1][0]:
        return 100
    for (v0, p0), (v1, p1) in zip(CURVE, CURVE[1:]):
        if v0 <= voltage <= v1:
            return int(round(p0 + (p1 - p0) * (voltage - v0) / (v1 - v0)))
