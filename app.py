"""Simple Flask web app for N-channel JFET transfer curve + self-bias Q-point.

Run:
    python app.py
Then open http://127.0.0.1:5000
"""

from __future__ import annotations

import math
from pathlib import Path

from flask import Flask, render_template, request

from src.jfet_model import shockley_id, transfer_curve, validate_inputs
from src.self_bias import solve_self_bias

app = Flask(__name__)
OUTPUT_DIR = Path(__file__).parent / "outputs"


def fmt(value: float | None, digits: int = 4) -> str:
    if value is None:
        return "-"
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return str(value)
    if abs(value) < 1e-12:
        value = 0.0
    return f"{value:.{digits}g}"


def build_plot_svg(curve: list[dict], qpoint: dict | None, rs_kohm: float, idss_ma: float, vp_v: float) -> str:
    width, height = 760, 460
    ml, mr, mt, mb = 45, 75, 30, 60
    pw, ph = width - ml - mr, height - mt - mb

    x_min = min(vp_v, -1.0)
    x_max = 0.5
    y_max = max(idss_ma * 1.15, 1.0)
    y_min = 0.0

    def sx(vgs: float) -> float:
        return ml + (vgs - x_min) / (x_max - x_min) * pw

    def sy(id_ma: float) -> float:
        return mt + (y_max - id_ma) / (y_max - y_min) * ph

    x_ticks = []
    t = math.floor(x_min * 2) / 2
    while t <= x_max + 1e-9:
        x_ticks.append(round(t, 10))
        t += 0.5
    y_step = 1.0
    if y_max > 20:
        y_step = 2.0
    if y_max <= 5:
        y_step = 0.5
    y_ticks = []
    t = 0.0
    while t <= y_max + 1e-9:
        y_ticks.append(round(t, 10))
        t += y_step

    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="JFET transfer curve and self-bias load line">')
    parts.append(f'<rect width="{width}" height="{height}" fill="#fbfcfe"/>')
    parts.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="#fff" stroke="#c9d7e2"/>')

    for xv in x_ticks:
        x = sx(xv)
        parts.append(f'<line x1="{x:.2f}" y1="{mt}" x2="{x:.2f}" y2="{mt+ph}" stroke="#edf2f6" stroke-width="1"/>')
    for yv in y_ticks:
        y = sy(yv)
        parts.append(f'<line x1="{ml}" y1="{y:.2f}" x2="{ml+pw}" y2="{y:.2f}" stroke="#edf2f6" stroke-width="1"/>')

    x0 = sx(0)
    y0 = sy(0)
    parts.append(f'<line x1="{ml}" y1="{y0:.2f}" x2="{ml+pw}" y2="{y0:.2f}" stroke="#607d8f" stroke-width="1.5"/>')
    parts.append(f'<line x1="{x0:.2f}" y1="{mt}" x2="{x0:.2f}" y2="{mt+ph}" stroke="#607d8f" stroke-width="1.5"/>')

    for xv in x_ticks:
        x = sx(xv)
        parts.append(f'<line x1="{x:.2f}" y1="{y0:.2f}" x2="{x:.2f}" y2="{y0+5:.2f}" stroke="#607d8f"/>')
        parts.append(f'<text x="{x:.2f}" y="{y0+22:.2f}" text-anchor="middle" font-size="12" fill="#35546a">{xv:g}</text>')
    for yv in y_ticks:
        y = sy(yv)
        parts.append(f'<line x1="{ml+pw}" y1="{y:.2f}" x2="{ml+pw+5}" y2="{y:.2f}" stroke="#607d8f"/>')
        parts.append(f'<text x="{ml+pw+9}" y="{y+4:.2f}" text-anchor="start" font-size="12" fill="#35546a">{yv:g}</text>')

    parts.append(f'<text x="{ml+pw/2:.2f}" y="{height-12}" text-anchor="middle" font-size="14" fill="#17344b">VGS (V)</text>')
    parts.append(f'<text x="{width-10}" y="{mt+ph/2:.2f}" transform="rotate(90 {width-10} {mt+ph/2:.2f})" text-anchor="middle" font-size="14" fill="#17344b">ID (mA)</text>')
    parts.append(f'<text x="{ml}" y="20" font-size="15" font-weight="700" fill="#17344b">N-channel JFET: Transfer Curve + Self-Bias Load Line</text>')

    pts = []
    for p in curve:
        if p["id_ma"] is None:
            continue
        x = sx(p["vgs_v"])
        y = sy(p["id_ma"])
        pts.append(f"{x:.2f},{y:.2f}")
    if pts:
        parts.append(f'<polyline fill="none" stroke="#07766e" stroke-width="3" points="{" ".join(pts)}"/>')

    if rs_kohm > 0:
        x1, y1 = 0.0, 0.0
        vgs_end = x_min
        id_end = -vgs_end / rs_kohm
        if id_end > y_max:
            id_end = y_max
            vgs_end = -id_end * rs_kohm
        parts.append(f'<line x1="{sx(x1):.2f}" y1="{sy(y1):.2f}" x2="{sx(vgs_end):.2f}" y2="{sy(id_end):.2f}" stroke="#1f6fb2" stroke-width="2.5" stroke-dasharray="7 5"/>')
        parts.append(f'<text x="{sx(vgs_end)+8:.2f}" y="{max(sy(id_end)-8, mt+14):.2f}" font-size="12" fill="#1f6fb2">Load line: ID = -VGS/RS</text>')

    if qpoint and qpoint.get("ok") and qpoint.get("idq_ma") is not None:
        qx = sx(qpoint["vgsq_v"])
        qy = sy(qpoint["idq_ma"])
        parts.append(f'<line x1="{qx:.2f}" y1="{sy(0):.2f}" x2="{qx:.2f}" y2="{qy:.2f}" stroke="#a65a2c" stroke-dasharray="4 4"/>')
        parts.append(f'<line x1="{sx(x_min):.2f}" y1="{qy:.2f}" x2="{qx:.2f}" y2="{qy:.2f}" stroke="#a65a2c" stroke-dasharray="4 4"/>')
        color = "#a65a2c" if qpoint.get("status") == "VALID" else "#c0392b"
        parts.append(f'<circle cx="{qx:.2f}" cy="{qy:.2f}" r="6" fill="{color}" stroke="#fff" stroke-width="2"/>')
        label = f"Q ({qpoint['vgsq_v']:.3g} V, {qpoint['idq_ma']:.3g} mA)"
        lx = min(qx + 10, ml + pw - 180)
        ly = max(qy - 10, mt + 20)
        parts.append(f'<text x="{lx:.2f}" y="{ly:.2f}" font-size="13" font-weight="700" fill="{color}">{label}</text>')

    ly = mt + 18
    lx = ml + pw - 220
    parts.append(f'<rect x="{lx-8}" y="{ly-12}" width="220" height="62" rx="6" fill="#fff" stroke="#d6e3ec"/>')
    parts.append(f'<line x1="{lx}" y1="{ly}" x2="{lx+28}" y2="{ly}" stroke="#07766e" stroke-width="3"/>')
    parts.append(f'<text x="{lx+35}" y="{ly+4}" font-size="12" fill="#17344b">Shockley transfer curve</text>')
    parts.append(f'<line x1="{lx}" y1="{ly+20}" x2="{lx+28}" y2="{ly+20}" stroke="#1f6fb2" stroke-width="2.5" stroke-dasharray="7 5"/>')
    parts.append(f'<text x="{lx+35}" y="{ly+24}" font-size="12" fill="#17344b">Self-bias load line</text>')
    parts.append(f'<circle cx="{lx+14}" cy="{ly+40}" r="5" fill="#a65a2c"/>')
    parts.append(f'<text x="{lx+35}" y="{ly+44}" font-size="12" fill="#17344b">Q-point</text>')

    parts.append('</svg>')
    return "\n".join(parts)


def to_internal(value: float, unit: str) -> float:
    """Convert user input to internal units: mA, V, kOhm."""
    if unit == "A":
        return value * 1000.0  # A -> mA
    if unit == "mA":
        return value
    if unit == "ohm":
        return value / 1000.0  # ohm -> kOhm
    if unit == "kohm":
        return value
    if unit == "mV":
        return value / 1000.0  # mV -> V
    if unit == "V":
        return value
    return value


@app.route("/", methods=["GET", "POST"])
def index():
    defaults = {
        "idss": "8",
        "idss_unit": "mA",
        "vp": "-4",
        "vp_unit": "V",
        "vgs": "0",
        "vgs_unit": "V",
        "vdd": "15",
        "vdd_unit": "V",
        "rd": "2",
        "rd_unit": "kohm",
        "rs": "1",
        "rs_unit": "kohm",
    }
    form = {**defaults}
    result = None
    error = None
    plot_svg = None

    vgs_test = None
    if request.method == "POST":
        for k in defaults:
            form[k] = request.form.get(k, defaults[k]).strip()
        try:
            idss_in = float(form["idss"])
            vp_in = float(form["vp"])
            vgs_in = float(form["vgs"])
            vdd_in = float(form["vdd"])
            rd_in = float(form["rd"])
            rs_in = float(form["rs"])
        except ValueError:
            error = "Invalid numeric input. Please enter numbers only."
        else:
            idss_ma = to_internal(idss_in, form["idss_unit"])
            vp_v = to_internal(vp_in, form["vp_unit"])
            vgs_v = to_internal(vgs_in, form["vgs_unit"])
            vdd_v = to_internal(vdd_in, form["vdd_unit"])
            rd_kohm = to_internal(rd_in, form["rd_unit"])
            rs_kohm = to_internal(rs_in, form["rs_unit"])

            # Transfer test point (for J1/J3 style checks)
            if idss_ma > 0 and vp_v < 0:
                vgs_test = shockley_id(idss_ma, vp_v, vgs_v)
                vgs_test["vgs_v"] = vgs_v
            else:
                vgs_test = {
                    "vgs_v": vgs_v,
                    "id_ma": None,
                    "status": "INVALID",
                    "message": "Cannot compute transfer test point because IDSS/VP is invalid.",
                }

            validation = validate_inputs(idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm)
            if not validation.ok:
                error = validation.message
                if idss_ma > 0 and vp_v < 0:
                    curve = transfer_curve(idss_ma, vp_v)
                    plot_svg = build_plot_svg(curve, None, max(rs_kohm, 0.0001), idss_ma, vp_v)
            else:
                curve = transfer_curve(idss_ma, vp_v)
                q = solve_self_bias(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
                plot_svg = build_plot_svg(curve, q, rs_kohm, idss_ma, vp_v)

                OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                (OUTPUT_DIR / "transfer_curve.svg").write_text(plot_svg, encoding="utf-8")

                result = {
                    "status": q.get("status"),
                    "message": q.get("message"),
                    "idq_ma": fmt(q.get("idq_ma")),
                    "vgsq_v": fmt(q.get("vgsq_v")),
                    "vs_v": fmt(q.get("vs_v")),
                    "vd_v": fmt(q.get("vd_v")),
                    "vds_v": fmt(q.get("vds_v")),
                    "vds_sat_limit_v": fmt(q.get("vds_sat_limit_v")),
                    "in_saturation": q.get("in_saturation"),
                    "idss_ma": fmt(idss_ma),
                    "vp_v": fmt(vp_v),
                    "vdd_v": fmt(vdd_v),
                    "rd_kohm": fmt(rd_kohm),
                    "rs_kohm": fmt(rs_kohm),
                    "roots_debug": q.get("roots_debug", []),
                }
                sample_vgs = [0, -0.5, -1.0, -1.5, -2.0, -2.5, -3.0, -3.5, -4.0]
                sample_rows = []
                for vgs in sample_vgs:
                    if vgs < vp_v - 1e-9:
                        continue
                    if vgs <= vp_v:
                        id_ma = 0.0
                        note = "Cutoff"
                    elif vgs > 0:
                        id_ma = None
                        note = "Out of scope"
                    else:
                        id_ma = idss_ma * (1 - (vgs / vp_v)) ** 2
                        note = "Shockley"
                        if vgs == 0:
                            id_ma = idss_ma
                    sample_rows.append({"vgs_v": fmt(vgs), "id_ma": fmt(id_ma), "note": note})
                result["sample_rows"] = sample_rows
    else:
        idss_ma = float(defaults["idss"])
        vp_v = float(defaults["vp"])
        vgs_v = float(defaults["vgs"])
        vdd_v = float(defaults["vdd"])
        rd_kohm = float(defaults["rd"])
        rs_kohm = float(defaults["rs"])
        vgs_test = shockley_id(idss_ma, vp_v, vgs_v)
        vgs_test["vgs_v"] = vgs_v
        curve = transfer_curve(idss_ma, vp_v)
        q = solve_self_bias(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
        plot_svg = build_plot_svg(curve, q, rs_kohm, idss_ma, vp_v)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        (OUTPUT_DIR / "transfer_curve.svg").write_text(plot_svg, encoding="utf-8")
        result = {
            "status": q.get("status"),
            "message": q.get("message"),
            "idq_ma": fmt(q.get("idq_ma")),
            "vgsq_v": fmt(q.get("vgsq_v")),
            "vs_v": fmt(q.get("vs_v")),
            "vd_v": fmt(q.get("vd_v")),
            "vds_v": fmt(q.get("vds_v")),
            "vds_sat_limit_v": fmt(q.get("vds_sat_limit_v")),
            "in_saturation": q.get("in_saturation"),
            "idss_ma": fmt(idss_ma),
            "vp_v": fmt(vp_v),
            "vdd_v": fmt(vdd_v),
            "rd_kohm": fmt(rd_kohm),
            "rs_kohm": fmt(rs_kohm),
            "roots_debug": q.get("roots_debug", []),
            "sample_rows": [
                {"vgs_v": fmt(vgs), "id_ma": fmt(idss_ma * (1 - (vgs / vp_v)) ** 2 if vgs > vp_v else 0.0), "note": "Shockley" if vgs > vp_v else "Cutoff"}
                for vgs in [0, -0.5, -1.0, -1.5, -2.0, -2.5, -3.0, -3.5, -4.0] if vgs >= vp_v - 1e-9
            ],
        }

    return render_template("index.html", form=form, result=result, error=error, plot_svg=plot_svg, vgs_test=vgs_test)


if __name__ == "__main__":
    app.run(debug=False)
