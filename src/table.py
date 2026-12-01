"""Shared output helper: prints aligned tables (cover sheet item 8 — results presentation)."""


def cell(value):
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def print_table(title, headers, rows):
    rows = [[cell(v) for v in row] for row in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    line = "  ".join
    print(f"=== {title} ===")
    print(line(h.ljust(w) for h, w in zip(headers, widths)))
    print(line("-" * w for w in widths))
    for r in rows:
        print(line([r[0].ljust(widths[0])] + [v.rjust(w) for v, w in zip(r[1:], widths[1:])]))
    print()
