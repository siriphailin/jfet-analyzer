# Validation (Step 7)

ผลนี้รันจริงจากโค้ดในโปรเจกต์ (`src/jfet_model.py`, `src/self_bias.py`) บน Python local environment

## Test Cases (Observed from actual run)

| Case | Input / Condition | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| J1 (Transfer) | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = IDSS = 8 mA` | `id_ma = 8.0`, status `VALID` | PASS |
| J2 (Transfer cutoff) | `IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP)` | `ID ~ 0 mA` (cutoff) | `id_ma = 0.0`, status `CUTOFF` | PASS |
| J3 (Transfer midpoint) | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 2 mA` (Shockley) | `id_ma = 2.0`, status `VALID` | PASS |
| J4 (Self-bias normal) | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | Physical Q-point in range, saturation PASS | `IDQ=2.0 mA, VGSQ=-2.0 V, VS=2.0 V, VD=11.0 V, VDS=9.0 V`, `VDS(9.0)>=VGS-VP(2.0)` = PASS, status `VALID` | PASS |
| J5 (Self-bias warning) | Same as J4 but `VDD=6 V` | Model not in saturation -> WARNING | `IDQ=2.0 mA, VGSQ=-2.0 V, VS=2.0 V, VD=2.0 V, VDS=0.0 V`, `VDS(0.0)<VGS-VP(2.0)` = FAIL, status `WARNING` | PASS |
| J6 (Invalid input) | `VP=+4 V` (invalid for N-channel) | Reject invalid input | `ok=False`, status `INVALID`, message `VP must be < 0 V...` | PASS |

## Manual Reference Calculation (Transfer) — J3
สูตร Shockley:
`ID = IDSS * (1 - VGS/VP)^2`

แทนค่า:
`ID = 8 * (1 - (-2)/(-4))^2`
`= 8 * (1 - 0.5)^2`
`= 8 * (0.5)^2`
`= 8 * 0.25`
`= 2.0 mA`

ตรงกับผลโปรแกรม: `2.0 mA` (PASS)

## Manual Reference Calculation (Self-Bias) — J4
กำหนด: `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`

Self-bias: `VG≈0`, `VGS = -ID*RS = -ID*1 = -ID` (หน่วย mA*kΩ = V)

แทนใน Shockley:
`ID = 8 * (1 - (VGS/VP))^2 = 8 * (1 - (-ID)/(-4))^2 = 8 * (1 - ID/4)^2`

กระจาย:
`(1 - ID/4)^2 = 1 - ID/2 + ID^2/16`
`ID = 8 - 4ID + ID^2/2`
คูณ 2 ทั้งสมการ:
`2ID = 16 - 8ID + ID^2`
จัดรูป:
`ID^2 - 10ID + 16 = 0`
`(ID - 2)(ID - 8) = 0`

รากที่ได้:
- `ID = 8 mA` => `VGS = -8 V` (ไม่ถูกต้อง เพราะอยู่นอกช่วง `VP <= VGS <= 0`, คือ -8 < -4)
- `ID = 2 mA` => `VGS = -2 V` (ถูกต้องทางฟิสิกส์)

ดังนั้น Q-point:
- `IDQ = 2 mA`
- `VGSQ = -2 V`
- `VS = IDQ*RS = 2*1 = 2 V`
- `VD = VDD - IDQ*RD = 15 - 2*2 = 11 V`
- `VDS = VD - VS = 11 - 2 = 9 V`

ตรวจ Saturation (N-channel): `VDS >= VGS - VP`
`VGS - VP = -2 - (-4) = 2 V`
`VDS = 9 V >= 2 V` => PASS (อยู่ใน saturation)

ตรงกับผลโปรแกรม: `IDQ=2.0 mA, VGSQ=-2.0 V, VS=2.0 V, VD=11.0 V, VDS=9.0 V`, status `VALID` (PASS)

## Note
- กรณี J5 แสดงว่าแม้สมการ self-bias ให้ Q-point ทางคณิตศาสตร์เดียวกัน แต่เงื่อนไข saturation ไม่ผ่าน จึงต้องเตือน `WARNING` ไม่ใช่รายงานว่าปกติ
- โปรแกรมคัดเลือกรากที่อยู่ในช่วงฟิสิกส์ (`VP <= VGS <= 0`) และแสดงรากที่ถูกคัดออกใน debug info
