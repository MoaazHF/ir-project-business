
def cell(value):
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def print_table(title, headers, rows):
    rows = [[cell(v) for v in row] for row in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    print(f"=== {title} ===")
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        # first column (term or doc) on the left, numbers on the right
        cells = [r[0].ljust(widths[0])] + [v.rjust(w) for v, w in zip(r[1:], widths[1:])]
        print("  ".join(cells))
    print()
