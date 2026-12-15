# Lab 05 — Design Document (N-channel JFET Analyzer)

## Project
- **Name:** `jfet-analyzer`
- **Type:** Individual Python project (Flask web app แบบง่าย + Python calculation modules)
- **Scope:** N-channel JFET, DC Transfer Characteristic + DC Self-Bias (Shockley model)

## Design Change Note (ระหว่างทำงาน)
- เดิมเลือก Option C (simple plot script) เพื่อความเร็ว แต่ผู้จัดทำตัดสินใจเปลี่ยนเป็น **Flask web app (ขั้นต่ำ)** เพื่อให้กรอกค่าและดูผลบนหน้าเว็บได้
- ข้อยังคงเดิม: ใช้ Python คำนวณจริง, หน่วยคงที่ `mA,kΩ,V`, scope เดียว (N-channel JFET self-bias DC), ไม่ใช้ ngspice/MOSFET/GUI ซับซ้อน

## Problem Statement
นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือสำหรับคำนวณและแสดงความสัมพันธ์ `I_D-V_GS` ของ N-channel JFET รวมถึงหาจุดทำงาน Q-point ของวงจร self-bias แบบ DC เพื่อใช้ตรวจคำตอบที่คำนวณด้วยมือ โปรแกรมจะรับพารามิเตอร์วงจร/อุปกรณ์ สร้างกราฟ Transfer พร้อม load line และจุด Q-point และแสดงค่าผลลัพธ์พร้อมหน่วย โดยต้องเตือนเมื่ออินพุตหรือผลลัพธ์อยู่นอกช่วงที่โมเดลใช้งานได้

## Functional Requirements (FR)
- **FR-01:** โปรแกรมรับ input `IDSS`, `VP` (`VP<0`), `VDD`, `RD`, `RS` โดยผู้ใช้เลือกหน่วยได้ (A/mA, V/mV, Ω/kΩ) และระบบแปลงเป็นหน่วยฐาน `mA, kΩ, V` ก่อนตรวจความถูกต้องและคำนวณ
- **FR-02:** โปรแกรมคำนวณ Transfer Characteristic ด้วยสมการ Shockley `ID = IDSS * (1 - VGS/VP)^2` ในช่วง `VP <= VGS <= 0` และสร้างกราฟ `ID (mA)` vs `VGS (V)` พร้อมเส้น load line ของ self-bias และจุด Q-point
- **FR-03:** โปรแกรมคำนวณ Self-Bias Q-point (`VGSQ, IDQ, VS, VD, VDS`) โดยใช้ `VGS = -ID*RS` และเลือกเฉพาะรากที่อยู่ในช่วงฟิสิกส์ `VP <= VGSQ <= 0`
- **FR-04:** โปรแกรมแสดงสถานะผลลัพธ์ (`VALID` / `WARNING` / `INVALID`) พร้อมเหตุผล เช่น input ผิดช่วง, cutoff, นอก scope (`VGS>0`), หรือไม่เข้าเงื่อนไข saturation

## Non-functional Requirements (NFR)
- **NFR-01:** แสดงหน่วยของค่าทุกตัวอย่างชัดเจน (`mA, kΩ, V`) และใช้ระบบหน่วยสอดคล้องกันทั้งโปรแกรม
- **NFR-02:** โค้ดอ่านง่าย แยกฟังก์ชันคำนวณ/ตรวจสอบ/แสดงผล และรันซ้ำได้ตามคำสั่งใน README
- **NFR-03:** เมื่อเกิดกรณีผิดเงื่อนไขโมเดล โปรแกรมต้องไม่รายงานผลลัพธ์เป็นความสำเร็จหลอก (ต้องมี warning/error)

## Input / Output Contract

### Inputs
| Name | Meaning | Unit | Valid range / rule |
|---|---|---:|---|
| `IDSS` | Drain current at `VGS=0` | mA | `IDSS > 0` |
| `VP` | Pinch-off voltage (`VGS(off)`) | V | `VP < 0` (N-channel) |
| `VDD` | Drain supply voltage | V | `VDD > 0` |
| `RD` | Drain resistor | kΩ | `RD >= 0` |
| `RS` | Source resistor | kΩ | `RS > 0` |

**Unit policy:** ผู้ใช้เลือกหน่วยอินพุตได้ (A/mA, V/mV, Ω/kΩ) แต่โปรแกรมจะแปลงค่าเป็นหน่วยฐาน `mA, kΩ, V` ก่อนคำนวณ เพื่อให้สอดคล้องกันทั้งระบบ (`mA × kΩ = V`)

**Model assumptions / constraints:**
- N-channel JFET, DC only, Shockley model
- `IG ≈ 0` (self-bias, gate grounded through RG) → `VG ≈ 0`, `VGS = -ID*RS`
- Transfer model ใช้ได้เมื่อ `VP <= VGS <= 0`
- `VGS <= VP` → cutoff (`ID ≈ 0`)
- `VGS > 0` → นอก scope ของ Lab นี้ (ไม่ใช้สมการนี้)
- Saturation check (N-channel): `VDS >= VGS - VP`, โดย `VDS = VDD - ID*(RD + RS)`

### Outputs
| Output | Description | Unit / Format |
|---|---|---|
| Transfer curve | กราฟ `ID` vs `VGS` ช่วง `VP..0` | แกนมีหน่วย mA, V |
| Load line | เส้น `ID = -VGS/RS` บนกราฟเดียวกัน | mA, V |
| Q-point marker | จุดตัด/จุดทำงานที่เลือกได้ | `VGSQ (V), IDQ (mA)` |
| Q-point values | `VGSQ, IDQ, VS, VD, VDS` | V, mA |
| Status | `VALID` / `WARNING` / `INVALID` + reason | text |

## Acceptance Criteria
- **AC-1 (Transfer จุดอ้างอิง):** Input `IDSS=8 mA, VP=-4 V, VGS=0 V` → Output แสดง `ID = 8.0 mA` (เท่ากับ `IDSS`) และสถานะ VALID
- **AC-2 (Cutoff/ขอบเขตโมเดล):** Input `IDSS=8 mA, VP=-4 V, VGS=-4 V` (หรือ `VGS <= VP`) → Output แสดง `ID ≈ 0 mA` (cutoff) ไม่คำนวณต่อแบบผิดช่วง
- **AC-3 (Self-bias Q-point ปกติ):** Input `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` → ได้ Q-point เดียวที่สมเหตุผลทางฟิสิกส์ (`VP <= VGSQ <= 0`), สอดคล้อง `VGSQ = -IDQ*RS`, แสดง `IDQ,VGSQ,VS,VD,VDS` และตรวจ `VDS >= VGSQ - VP` แล้วรายงาน PASS/VALID
- **AC-4 (Warning เมื่อโมเดลไม่ครอบคลุม):** Input เดิมกับ AC-3 แต่เปลี่ยน `VDD=6 V` → โปรแกรมไม่แสดงผลสำเร็จหลอก แต่แสดง `WARNING/Model not applicable` พร้อมเหตุผล (เช่นไม่เข้า saturation)
- **AC-5 (Invalid input):** Input ที่ผิดช่วง เช่น `VP >= 0`, `IDSS <= 0`, `RD/RS < 0`, `VGS > 0` (นอก scope) → แสดง error ชัดเจนและไม่สร้างกราฟ/ผลลัพธ์ที่บิดเบือน

## Out-of-Scope
- MOSFET/BJT และวงจร bias ชนิดอื่น (ทำเฉพาะ N-channel JFET self-bias DC)
- AC small-signal analysis, transient simulation
- ngspice, Playwright
- การเลือกหน่วยอัตโนมัติ/แปลงหน่วยทุกแบบ

## Architecture / Data Flow (Step 4)

```mermaid
flowchart LR
    A[Web Form Input<br/>IDSS, VP, VDD, RD, RS<br/>(mA, V, V, kΩ, kΩ)] --> B[Flask app.py<br/>parse + validate]
    B -->|INVALID| X[Show error message]
    B -->|VALID| C[jfet_model.py<br/>Shockley transfer curve<br/>VGS from VP..0]
    B -->|VALID| D[self_bias.py<br/>solve Q-point<br/>VGS = -ID*RS]
    D --> F{Saturation check<br/>VDS >= VGS - VP ?}
    F -->|PASS| G[VALID]
    F -->|FAIL| H[WARNING]
    C --> E[Plot transfer + load line + Q]
    D --> E
    G --> E
    H --> E
    E --> I[Web page result<br/>values + status + graph]
```

### Planned Modules
- `src/jfet_model.py` — ตรวจพารามิเตอร์เบื้องต้น, คำนวณ `ID` จาก Shockley, สร้างชุดจุดกราฟ transfer ช่วง `VP..0`
- `src/self_bias.py` — แก้สมการ self-bias (`VGS = -ID*RS` ร่วมกับ Shockley) เลือกรากที่อยู่ในช่วง `VP <= VGSQ <= 0`, คำนวณ `VS, VD, VDS`, ตรวจ saturation และคืนสถานะ/เหตุผล
- `app.py` (Flask) — รับ input จากฟอร์มเว็บ, เรียกโมดูลคำนวณ, แสดงผลลัพธ์และกราฟบนหน้าเว็บ

### Data Flow (สรุป)
`Web form input -> Flask route -> Validate -> (Transfer curve + Self-bias Q-point solve) -> Saturation/validity check -> Render result + Plot image`

## Design Approval
- [x] Design reviewed and approved by me
- Reason: เปลี่ยนเป็น Flask web app เพื่อให้กรอกค่าและดูกราฟได้สะดวก แต่ยังคงใช้โมดูล Python คำนวณแยกส่วนและขอบเขต N-channel JFET self-bias DC ตามที่กำหนด
