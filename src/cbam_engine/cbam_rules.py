"""EU CBAM (Regulation (EU) 2023/956) phase-in schedule and EU ETS benchmarks."""

from __future__ import annotations

CBAM_PHASE_IN: dict[int, float] = {
    2026: 0.025,
    2027: 0.050,
    2028: 0.100,
    2029: 0.225,
    2030: 0.485,
    2031: 0.610,
    2032: 0.735,
    2033: 0.860,
    2034: 1.000,
}

# Reference EU ETS free-allocation benchmark values (tCO2e per tonne of product)
EU_ETS_BENCHMARKS: dict[str, float] = {
    "bof_hot_metal": 1.328,
    "eaf_carbon_steel": 0.215,
    "eaf_high_alloy": 0.268,
    "cement_clinker": 0.693,
    "aluminum_primary": 1.464,
}


def chargeable_emissions_per_tonne(
    embedded_intensity: float,
    year: int,
    eu_benchmark: float,
    method: str = "benchmark_adjusted",
) -> float:
    """Compute chargeable CBAM embedded emissions (tCO2e/t) after EU ETS free allocation.

    Under `benchmark_adjusted` (Regulation (EU) 2023/956 Art. 31), imported goods receive
    the same declining free allocation shield (`(1 - phase_in) * eu_benchmark`) as EU plants.
    Under `linear_phase_in`, the full embedded intensity is scaled directly by `phase_in`.
    """
    if embedded_intensity < 0 or eu_benchmark < 0:
        raise ValueError("embedded_intensity and eu_benchmark must be non-negative.")
    if year not in CBAM_PHASE_IN:
        raise ValueError(f"Unsupported CBAM year {year}; expected one of {sorted(CBAM_PHASE_IN)}.")

    phase_in = CBAM_PHASE_IN[year]
    if method == "benchmark_adjusted":
        free_alloc = (1.0 - phase_in) * eu_benchmark
        return max(0.0, float(embedded_intensity - free_alloc))
    if method == "linear_phase_in":
        return max(0.0, float(embedded_intensity * phase_in))
    raise ValueError(f"Unknown CBAM allocation method: {method!r}")
