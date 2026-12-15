"""JFET transfer characteristic model (N-channel, Shockley).

Units policy (fixed): IDSS in mA, VP in V, VGS in V, ID result in mA.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ValidationResult:
    ok: bool
    status: str  # VALID | WARNING | INVALID
    message: str


def validate_inputs(idss_ma: float, vp_v: float, vdd_v: float, rd_kohm: float, rs_kohm: float) -> ValidationResult:
    if idss_ma <= 0:
        return ValidationResult(False, "INVALID", "IDSS must be > 0 mA.")
    if vp_v >= 0:
        return ValidationResult(False, "INVALID", "VP must be < 0 V for N-channel JFET (VGS(off)).")
    if vdd_v <= 0:
        return ValidationResult(False, "INVALID", "VDD must be > 0 V.")
    if rd_kohm < 0:
        return ValidationResult(False, "INVALID", "RD must be >= 0 kOhm.")
    if rs_kohm <= 0:
        return ValidationResult(False, "INVALID", "RS must be > 0 kOhm for self-bias analysis.")
    return ValidationResult(True, "VALID", "Inputs are valid.")


def shockley_id(idss_ma: float, vp_v: float, vgs_v: float) -> dict:
    """Return ID (mA) for given VGS using Shockley model.

    Rules:
    - VP < VGS <= 0: Shockley equation
    - VGS <= VP: cutoff (ID = 0)
    - VGS > 0: out of lab scope
    """
    if vp_v >= 0:
        raise ValueError("VP must be < 0 V for N-channel JFET.")
    if idss_ma <= 0:
        raise ValueError("IDSS must be > 0 mA.")

    if vgs_v > 0:
        return {
            "vgs_v": vgs_v,
            "id_ma": None,
            "status": "INVALID",
            "message": "VGS > 0 V is outside this lab scope (do not apply Shockley equation).",
        }
    if vgs_v <= vp_v:
        return {
            "vgs_v": vgs_v,
            "id_ma": 0.0,
            "status": "CUTOFF",
            "message": "VGS <= VP: JFET is in cutoff (ID ~ 0 mA).",
        }

    # VP < VGS <= 0
    id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
    # numerical guard
    if id_ma < 0:
        id_ma = 0.0
    if vgs_v == 0:
        id_ma = float(idss_ma)
    return {
        "vgs_v": vgs_v,
        "id_ma": id_ma,
        "status": "VALID",
        "message": "Shockley model applied (VP <= VGS <= 0).",
    }


def transfer_curve(idss_ma: float, vp_v: float, points: int = 161) -> list[dict]:
    """Generate transfer curve points from VP to 0 V."""
    if points < 2:
        points = 2
    step = (0 - vp_v) / (points - 1)
    data = []
    for i in range(points):
        vgs = vp_v + i * step
        # clamp last point to 0 to avoid float drift
        if i == points - 1:
            vgs = 0.0
        point = shockley_id(idss_ma, vp_v, vgs)
        data.append({
            "vgs_v": vgs,
            "id_ma": point["id_ma"] if point["id_ma"] is not None else 0.0,
            "status": point["status"],
        })
    return data
