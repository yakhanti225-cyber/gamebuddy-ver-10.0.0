# Frostfall — Shader & VFX, Batch 01

โฟลเดอร์แยกเดี่ยว (standalone) ไม่เกี่ยวกับโค้ดแอป GameBuddy ใน repo นี้

## ดูบนมือถือ
เปิด `preview/index.html` (ไฟล์เดียว ทำงานออฟไลน์)
- ลากเพื่อหมุนกล้อง, สองนิ้วเพื่อซูม
- แท็บ VFX: เล่นซ้ำ, slow motion, หยุด/ทีละเฟรม, แสง, พื้นหลัง, อากาศ, เปิดปิด layer, เทียบระดับคุณภาพ, มุมมองผู้เล่นอื่น
- แท็บ Shader: เทียบ A|B และปรับพารามิเตอร์
- แท็บ Texture: ดูแผนที่ที่สร้าง

**พรีวิวเป็น WebGL ไม่ใช่ผลเรนเดอร์ของ Unreal** ตัวละครเป็นหุ่นแทน ตัวเลข FPS/CPU คือของเบราว์เซอร์เครื่องที่เปิด ไม่ใช่ของเกม

## สถานะจริง
| รายการ | สถานะ |
|---|---|
| Master shader | 12 จาก 60 มีโค้ด; อีก 48 อยู่ในแคตตาล็อก |
| VFX | 24 จาก 300 มีข้อมูล + พรีวิว; อีก 276 เป็นรายการวางแผน |
| HLSL | ตรวจไวยากรณ์/ชนิดข้อมูลด้วย glslang ผ่าน — **ยังไม่ได้คอมไพล์ใน Unreal** |
| สคริปต์นำเข้า Python | ตรวจ syntax ผ่าน — **ยังไม่เคยรันใน Unreal** |
| C++ | **ยังไม่ได้คอมไพล์** |
| Niagara | เป็น spec (JSON) เท่านั้น **ยังไม่มีไฟล์ .uasset** |
| ประสิทธิภาพ | **ยังไม่ได้ทดสอบ** (10/30/50/100 ตัวละคร) ไม่รับประกัน FPS |
| Animation 420 / Material 375 | ไม่มีรายการใน repo — ช่องใน manifest เป็น `UNMAPPED` |

## นำเข้า Unreal (เมื่อมีคอมพิวเตอร์) — สมมติ UE 5.4 ขึ้นไป
1. สำรองโปรเจกต์ หรือใช้ branch ใหม่
2. เปิดปลั๊กอิน Python Editor Script, Niagara
3. รัน `py "<path>/frostfall/unreal/Python/ff_import.py"` (ข้าม asset ที่มีอยู่แล้ว)
4. อ่าน `Saved/frostfall_import_report.txt` ทำรายการ `MANUAL:` และดู compile log ของทุก material
5. คัดลอก `unreal/Source/*` เข้าโมดูลเกม เพิ่ม `Niagara` ใน Build.cs แล้วคอมไพล์
6. สร้าง Niagara System ตาม `specs/niagara/*.json` แล้วเรียกผ่าน `PlayCue` จาก GameplayCue หรือ event ของเกม; ผูกจังหวะกับ Anim Notify
7. รวม `unreal/Config/FrostfallScalability.ini` เข้า DefaultScalability.ini

## ตัวเลือกเทคโนโลยี (ยังไม่วัดผล)
| เทคโนโลยี | ข้อเสนอ |
|---|---|
| Lumen | เปิดตั้งแต่ High; Low/Medium ใช้แสงแบบ baked หรือ sky light |
| Virtual Shadow Maps | เปิดตั้งแต่ High |
| Nanite | สิ่งแวดล้อมนิ่ง/หิน/สถาปัตยกรรม; ประเมินพืช masked และ WPO แยก |
| Substrate | ปิดใน Batch 01 (ใช้ shading model เดิม) จนกว่าจะรู้เวอร์ชันโปรเจกต์ |

## การวัดผลที่ต้องทำ
Unreal Insights, `stat gpu`, GPU Visualizer, Shader Complexity, Niagara Debugger ที่ 10/30/50/100 ตัวละคร บันทึก Frame / GPU / CPU time และ VRAM

## สร้างใหม่จากต้นทาง
```
python3 tools/build_textures.py      # FF_TEX_SIZE=1024 ได้
python3 tools/build_meshes.py
python3 tools/build_materials.py     # ต้องมี glslangValidator
python3 tools/build_manifests.py
python3 tools/build_preview.py
node tools/test_preview.js <โฟลเดอร์ภาพ>   # ต้องมี playwright
```

## ที่มาและสิทธิ์
Texture, sprite, mesh สร้างด้วยสคริปต์ใน `tools/` โค้ด shader เขียนสำหรับโปรเจกต์นี้ ไม่ใช้ AI image generation และไม่ใช้ asset ของเกมหรือร้านค้าอื่น
