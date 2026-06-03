"""Training Stress Score calculation from power data."""


def normalized_power_from_stream(power_stream: list[int]) -> float:
    """Calculate NP from second-by-second power data using 30s rolling average."""
    if len(power_stream) < 30:
        return (sum(power_stream) / len(power_stream)) if power_stream else 0.0

    # 30-second rolling average
    window = 30
    rolling = []
    current_sum = sum(power_stream[:window])
    rolling.append(current_sum / window)
    for i in range(window, len(power_stream)):
        current_sum += power_stream[i] - power_stream[i - window]
        rolling.append(current_sum / window)

    # Raise to 4th power, mean, 4th root
    mean_fourth = sum(v**4 for v in rolling) / len(rolling)
    return mean_fourth**0.25


def calculate_tss(
    duration_seconds: int,
    ftp: float | None,
    normalized_power: float | None = None,
    weighted_average_watts: float | None = None,
    power_stream: list[int] | None = None,
) -> float:
    """Calculate TSS using best available power data.

    Priority: power_stream > weighted_average_watts > duration heuristic.
    """
    # Derive NP from best source
    np = None
    if power_stream and len(power_stream) > 0:
        np = normalized_power_from_stream(power_stream)
    elif normalized_power is not None:
        np = normalized_power
    elif weighted_average_watts is not None:
        np = weighted_average_watts

    # If we have NP and FTP, use the real formula
    if np is not None and ftp is not None and ftp > 0:
        return (duration_seconds * np**2) / (ftp**2 * 3600) * 100

    # Fallback: duration heuristic (moderate effort = 50 TSS/hour)
    return (duration_seconds / 3600) * 50
