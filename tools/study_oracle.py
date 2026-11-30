"""Independent integer reference for Phase II formats."""
from itertools import product
from integer_oracle import map_index, ties_away


def signed_limits(width):
    return (-2 ** (width - 1), 2 ** (width - 1) - 1)


def oracle(image, kernel, fmt, border):
    depth, cbits, fraction, pbits, abits, rounding, policy = fmt
    peak, scale = 2 ** depth - 1, 2 ** fraction
    height, width = len(image), len(image[0])
    kh, kw = len(kernel), len(kernel[0])
    coordinates = list(product(range(kh), range(kw)))

    def clip(value, bounds):
        low, high = bounds
        return min(max(value, low), high)

    coefficients = [[clip(ties_away(w * scale), signed_limits(cbits))
                     for w in row] for row in kernel]
    codes = [[ties_away(clip(v, (0, 1)) * peak) for v in row] for row in image]
    products = [peak * w for row in coefficients for w in row]
    stats = dict.fromkeys(("taps", "products", "accumulators", "outputs",
                          "affected", "product_min", "product_max",
                          "prefix_min", "prefix_max"), 0)
    stats["product_range"] = [min(0, *products), max(0, *products)]
    stats["prefix_range"] = [sum(min(0, w) for w in products),
                             sum(max(0, w) for w in products)]
    prange, arange = signed_limits(pbits), signed_limits(abits)
    output = [[0] * width for _ in range(height)]
    for y, x in product(range(height), range(width)):
        total, affected = 0, False
        for ky, kx in coordinates:
            sy = map_index(y + ky - kh // 2, height, border)
            sx = map_index(x + kx - kw // 2, width, border)
            if sy is None or sx is None:
                continue
            raw = codes[sy][sx] * coefficients[ky][kx]
            term = clip(raw, prange)
            total += term
            stats["taps"] += 1
            stats["products"] += raw != term
            stats["product_min"] = min(stats["product_min"], raw)
            stats["product_max"] = max(stats["product_max"], raw)
            stats["prefix_min"] = min(stats["prefix_min"], total)
            stats["prefix_max"] = max(stats["prefix_max"], total)
            accumulated = clip(total, arange) if policy == "tap" else total
            stats["accumulators"] += total != accumulated
            affected |= raw != term or total != accumulated
            total = accumulated
        if policy == "end":
            accumulated = clip(total, arange)
            stats["accumulators"] += total != accumulated
            affected |= total != accumulated
            total = accumulated
        quotient, remainder = divmod(abs(total), scale)
        magnitude = quotient + (rounding == "nearest" and 2 * remainder >= scale)
        scaled = magnitude if total >= 0 else -magnitude
        result = clip(scaled, (0, peak))
        stats["outputs"] += result != scaled
        stats["affected"] += affected or result != scaled
        output[y][x] = result
    return output, coefficients, stats
