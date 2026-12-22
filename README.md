# FET Bias & Q-Point Analyzer (Lab 06)

ต่อยอดจาก Lab 5 (JFET self-bias) เป็นเว็บแอปสำหรับวิเคราะห์ DC bias และหาจุดทำงาน Q-point ของทรานซิสเตอร์ FET 3 ตระกูล (N-channel) ตามโจทย์ ENG29 2121 Lab 06

## ครอบคลุมเคส EE01–EE09
- **JFET (Shockley)**: EE01 Fixed Bias, EE02 Self-Bias, EE03 Voltage-Divider Bias
- **d-MOSFET (Shockley, VGS ได้ทั้งลบ/ศูนย์/บวกตามโมเดล)**: EE04 Fixed, EE05 Self-Bias, EE06 Voltage-Divider
- **e-MOSFET (Square-law)**: EE07 Fixed Bias, EE08 Voltage-Divider, EE09 Drain-to-Gate Feedback

## สิ่งที่เว็บแสดง
- คำนวณ IDQ, VGSQ, VDSQ และ VG, VS, VD จาก input ปัจจุบันจริง (หน่วย: V, kΩ, mA, mA/V²)
- สมการที่ใช้ + การตรวจ Operating Region (Saturation / Cutoff / Warning)
- กราฟ **Transfer Characteristic + Bias Relation** พร้อมจุดตัด Q
- กราฟ **DC Drain Load Line (VDS–ID)** พร้อมจุด Q และเส้นขอบเขต saturation โดยประมาณ
- Schematic อ้างอิงตามวงจรที่เลือก (DC ideal)

## วิธีรัน (ง่ายที่สุด)
ไม่ต้องติดตั้ง dependency เพิ่ม (เว็บเป็น static HTML/JS):
1. เปิดไฟล์ index.html ด้วย browser (ดับเบิลคลิก)
2. หรือรัน local server แล้วเปิด http://localhost:8000:
   - python -m http.server 8000 (ในโฟลเดอร์โปรเจกต์)

> หมายเหตุ: โค้ด Lab 5 เดิม (Flask + Python model) ยังคงอยู่ใน pp.py, src/, 	emplates/ เพื่อรักษาประวัติการต่อยอดจาก Lab 5

## ตัวอย่างค่าอ้างอิง (จากใบงาน)
- EE02 JFET Self: VDD=15,RD=2,RS=1,IDSS=8,VP=-4  -> IDQ~2mA, VGSQ~-2V, VDSQ~9V
- EE03 JFET Divider: VDD=15,RD=1,RS=1,IDSS=8,VP=-4,R1=400,R2=100
- EE04 d-MOSFET Fixed: VDD=15,RD=0.5,RS=0,IDSS=8,VP=-4,VG=+1
- EE06 d-MOSFET Divider: VDD=15,RD=0.5,RS=0.2,IDSS=8,VP=-4,R1=400,R2=100
- EE07 e-MOSFET Fixed: VDD=15,RD=2,RS=0,VT=2,K=1,VG=+4 -> IDQ=4mA, VGSQ=4V, VDSQ=7V (ถ้า VG<VT => Cutoff)
- EE08 e-MOSFET Divider: VDD=15,RD=2,RS=0.5,VT=2,K=0.5,R1=200,R2=100
- EE09 e-MOSFET Feedback: VDD=12,RD=2,RS=0,VT=2,K=1 -> IDQ=4mA, VGSQ=VDSQ=4V

## Model notes
- JFET/d-MOSFET: ID = IDSS(1 - VGS/VP)^2 (ตรวจ physical root และช่วงใช้งาน)
- e-MOSFET: ID = K(VGS-VT)^2 เมื่อ VGS > VT มิฉะนั้น Cutoff
- Saturation check: JFET/d-MOSFET VDS >= VGS-VP, e-MOSFET VDS >= VGS-VT
- DC ideal: IG ≈ 0, ใช้ mA·kΩ = V

## หลักฐานและเครื่องมือช่วยตรวจในเว็บ
- **ตารางหลักฐานอัตโนมัติ (-section 6):** รัน EE01–EE09 จากค่าตั้งต้นอ้างอิง พร้อมตรวจ `Equation Residual = |ID_model(VGSQ) − IDQ|` และ `KVL Residual = |VDD − IDQ(RD+RS) − VDSQ|` (ควรเป็น 0) รวมถึงสถานะ `VALID / CUTOFF / WARNING`
- **ปุ่ม Export:** ดาวน์โหลดตารางหลักฐานเป็น CSV, ดาวน์โหลดกราฟ Transfer/Bias และ Drain Load Line เป็น SVG, คัดลอกสรุปผลเคสปัจจุบัน
- **Parameter Sensitivity Sweep (section 7):** เลือกพารามิเตอร์ (RS, VG, VDD, RD, R2, VT, K, VP, IDSS) แล้วสแกนช่วงค่าเพื่อดูทิศทางการเปลี่ยนของ `IDQ, VGSQ, VDSQ` และจุดที่สถานะเปลี่ยน
- **ปุ่มตัวอย่างข้อจำกัดโมเดล:** `Low VDD → Region fail`, `VG ≤ VT → Cutoff`, `JFET VGS > 0`, `เพิ่ม RS`
- **Self-test ใน browser console (DevTools):** ตรวจเคสอ้างอิง EE02/EE07/EE09, cutoff และ low-VDD warning
