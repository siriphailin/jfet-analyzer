"""Self-bias DC analysis for N-channel JFET.

Units policy (fixed): VDD in V, RD/RS in kOhm, IDSS in mA, VP in V.
With mA*kOhm = V, voltage calculations are consistent.
"""

from __future__ import annotations

import math

from .jfet_model import validate_inputs


def solve_self_bias(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> dict:
    v = validate_inputs(idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm)
    if not v.ok:
        return {
            "ok": False,
            "status": v.status,
            "message": v.message,
        }

    # Quadratic from Shockley + self-bias:
    # ID = IDSS*(1 - VGS/VP)^2, VGS = -ID*RS
    # => ID = IDSS*(1 + ID*RS/VP)^2
    # => IDSS*(RS/VP)^2 * ID^2 + (2*IDSS*RS/VP - 1)*ID + IDSS = 0
    a = idss_ma * (rs_kohm / vp_v) ** 2
    b = 2 * idss_ma * (rs_kohm / vp_v) - 1
    c = idss_ma

    if abs(a) < 1e-15:
        return {
            "ok": False,
            "status": "INVALID",
            "message": "Cannot solve Q-point (degenerate equation). Check RS/VP values.",
        }

    disc = b * b - 4 * a * c
    if disc < 0:
        return {
            "ok": False,
            "status": "INVALID",
            "message": f"No real root found (discriminant={disc:.6g}). Check parameters.",
        }

    sqrt_disc = math.sqrt(disc)
    roots = [(-b + sqrt_disc) / (2 * a), (-b - sqrt_disc) / (2 * a)]

    # Select physically valid root: 0 <= ID <= IDSS and VP <= VGS <= 0
    candidates = []
    for id_ma in roots:
        vgs_v = -id_ma * rs_kohm
        if id_ma >= -1e-9 and id_ma <= idss_ma + 1e-9 and vgs_v >= vp_v - 1e-9 and vgs_v <= 1e-9:
            # clamp tiny numerical noise
            id_ma = min(max(id_ma, 0.0), idss_ma)
            vgs_v = -id_ma * rs_kohm
            if vgs_v > 0:
                vgs_v = 0.0
            if vgs_v < vp_v:
                vgs_v = vp_v
            candidates.append((id_ma, vgs_v))

    if not candidates:
        return {
            "ok": False,
            "status": "WARNING",
            "message": "No physically valid Q-point found in range VP <= VGS <= 0. Model not applicable for these parameters.",
            "roots_debug": [{"id_ma": r, "vgs_v": -r * rs_kohm} for r in roots],
        }

    # If two candidates (unlikely for this physical setup), choose one closest to mid-range
    if len(candidates) == 2:
        # prefer root with smaller |VGS| magnitude deviation? usually only one is physical; pick the one inside range best
        candidates.sort(key=lambda x: abs(x[1] - (vp_v / 2)))
    idq_ma, vgsq_v = candidates[0]

    vs_v = idq_ma * rs_kohm          # mA*kOhm = V
    vd_v = vdd_v - idq_ma * rd_kohm   # V - mA*kOhm = V
    vds_v = vd_v - vs_v               # = VDD - IDQ*(RD+RS)

    # Saturation condition for N-channel JFET: VDS >= VGS - VP
    saturation_limit_v = vgsq_v - vp_v  # this is VGS - VP (positive when in normal region)
    in_saturation = vds_v >= saturation_limit_v - 1e-9

    reasons = []
    status = "VALID"
    ok = True
    if not in_saturation:
        status = "WARNING"
        ok = True  # computed, but not reliable as saturation operating point
        reasons.append(
            f"Not in saturation: VDS={vds_v:.4g} V < VGS-VP={saturation_limit_v:.4g} V. "
            "Shockley/saturation model not applicable; Q-point is not reliable."
        )
    if vds_v < 0:
        status = "WARNING"
        reasons.append(f"VDS is negative ({vds_v:.4g} V); check VDD/RD/RS values.")

    if not reasons:
        reasons.append("Q-point is physically valid and satisfies saturation condition.")

    return {
        "ok": ok,
        "status": status,
        "message": " ".join(reasons),
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vs_v": vs_v,
        "vd_v": vd_v,
        "vds_v": vds_v,
        "vds_sat_limit_v": saturation_limit_v,
        "in_saturation": in_saturation,
        "inputs": {
            "idss_ma": idss_ma,
            "vp_v": vp_v,
            "vdd_v": vdd_v,
            "rd_kohm": rd_kohm,
            "rs_kohm": rs_kohm,
        },
        "roots_debug": [{"id_ma": r, "vgs_v": -r * rs_kohm} for r in roots],
    }
