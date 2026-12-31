"""Schedule a single numerical hair sample ahead of the Blender pose.

A Hair instance owns one mutable buffer of projected strand positions. The
future only returns offsets and counts. Calling pose on a stale future after
seeking would otherwise copy positions from a different time.
"""


def prepare_at(pending, executor, hair, time):
    """Drain stale writers before asking any style to fill its buffer again."""
    for key in list(pending):
        style, tick = key
        if tick != time or style not in hair:
            pending.pop(key).result()
    return [
        pending.pop((style, time), None) or executor.submit(style.prepare, time) for style in hair
    ]


def prefetch(pending, executor, hair, time):
    """Start only after pose() has copied this frame's positions to Blender."""
    if pending:
        raise ValueError("Collect the preceding hair sample first")
    for style in hair:
        pending[style, time] = executor.submit(style.prepare, time)
