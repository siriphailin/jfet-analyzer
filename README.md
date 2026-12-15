# JFET Analyzer (Lab 05)

โปรเจกต์เดี่ยวรายวิชา ENG29 2121 (Lab 05) สำหรับวิเคราะห์ **N-channel JFET (DC)** แบบ:
- Transfer Characteristic (Shockley model): `ID = IDSS * (1 - VGS/VP)^2`
- Self-Bias Q-point (DC)

เวอร์ชันนี้เป็น **Flask web app แบบง่าย** (Python คำนวณจริง) แสดงกราฟ Transfer + Self-Bias load line + จุด Q-point และผลลัพธ์พร้อมสถานะเตือน

## Scope
- N-channel JFET เท่านั้น
- DC analysis เท่านั้น (Transfer + Self-bias)
- รองรับการเลือกหน่วยอินพุต (A/mA, V/mV, Ω/kΩ) โดยระบบจะแปลงเป็นหน่วยฐาน `mA, kΩ, V` ก่อนคำนวณ
- ไม่ใช้ MOSFET / AC analysis / ngspice

## Model Assumptions
- `VP = VGS(off) < 0`
- Shockley ใช้ช่วง `VP <= VGS <= 0`
- `VGS <= VP` => cutoff (`ID ~ 0`)
- `VGS > 0` => นอก scope ของโมเดลนี้
- Self-bias: `IG ≈ 0`, `VG ≈ 0`, `VGS = -ID*RS`
- Saturation check (N-channel): `VDS >= VGS - VP`

## Project Structure
```text
jfet-analyzer/
├── app.py
├── requirements.txt
├── README.md
├── src/
│   ├── jfet_model.py      # Shockley transfer + validation
│   └── self_bias.py       # self-bias Q-point solver + saturation check
├── templates/
│   └── index.html         # web UI
├── docs/
│   ├── ideas.md
│   ├── design.md
│   └── validation.md
└── outputs/
    └── transfer_curve.svg # generated plot
```

## Setup
ต้องมี Python 3.10+ (แนะนำ)

```bash
python -m pip install -r requirements.txt
```

## Run
```bash
python app.py
```

แล้วเปิดเบราว์เซอร์ไปที่: `http://127.0.0.1:5001/`

## Example Input (J4)
- `IDSS = 8 mA`
- `VP = -4 V`
- `VDD = 15 V`
- `RD = 2 kΩ`
- `RS = 1 kΩ`

## Example Output (จากการรันจริง)
- `VGSQ = -2 V`
- `IDQ = 2 mA`
- `VS = 2 V`
- `VD = 11 V`
- `VDS = 9 V`
- Saturation check: `VDS (9 V) >= VGS-VP (2 V)` => PASS
- Status: `VALID`

กรณีเตือน (J5): เปลี่ยน `VDD = 6 V` (ค่าอื่นเหมือนเดิม) จะได้ `VDS = 0 V < 2 V` => `WARNING/Model not applicable`

## Notes
- กราฟถูกสร้างเป็น SVG (`outputs/transfer_curve.svg`) เพื่อไม่ต้องพึ่ง matplotlib
- ถ้าอินพุตผิดช่วง (เช่น `VP >= 0`, `IDSS <= 0`) โปรแกรมจะแสดง error และไม่แสดงผลสำเร็จหลอก
