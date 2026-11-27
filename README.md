# K-Pop & T-Pop Cover Dance Toolkit & Automated Contest Notifier

รวม 2 Agent Skills (`SKILL.md`) และเครื่องมือ Python สำหรับทีมเต้น **K-Pop & T-Pop Cover Dance**:

1. **`cover-dance-contest-finder`** (`.agents/skills/cover-dance-contest-finder/`)
   - ค้นหาข่าวรับสมัครแข่งขัน Cover Dance ในไทยเฉพาะจาก **Facebook (`site:facebook.com`)** และ **Instagram (`site:instagram.com`)**
   - สรุปเป็นตารางใน [`upcoming_contests.md`](./upcoming_contests.md)
   - ส่งตาราง HTML แจ้งเตือนเข้าอีเมลอัตโนมัติผ่าน Python (`smtplib`) และ **GitHub Actions (ทำงานบนคลาวด์แม้ปิดคอม)**

2. **`kpop-cover-dance-audio`** (`.agents/skills/kpop-cover-dance-audio/`)
   - `count-in` : ใส่เสียงติ๊ดนับจังหวะเข้าเพลง (`5-6-7-8`) ตามความเร็ว BPM
   - `stage-mix` : ตัดต่อเพลงขึ้นเวที (`Intro + เพลงหลัก + Dance Break`) พร้อมปรับความดังเท่ากัน (`-14 LUFS`)
   - `cut` : ตัดเฉพาะท่อนฮุค / ท่อน Dance Break
   - `practice` : ทำคลิปซ้อมเต้น (Mirror กลับด้านซ้าย-ขวา + Slow-mo `0.5x`/`0.75x`/`0.85x` เสียงไม่เพี้ยน + อัปสเกล Full HD)
   - `compare` : เทียบคลิปซ้อมเต้นกับต้นฉบับ (`side-by-side`, `top-bottom`, `overlay` Ghost 50%)
   - `loop-trainer` : ไฟล์ซ้อมท่อนยากวนลูปไล่ความเร็ว (`0.75x` -> `0.90x` -> `1.00x`) พร้อมค้างภาพท่าเตรียมและเสียงติ๊ดนับจังหวะทุกรอบ
   - `tiktok-crop` : แปลงคลิปเต้นแนวนอนเป็นแนวตั้ง `9:16` (`1080x1920`) สำหรับ TikTok / Reels / Shorts

---

## วิธีตั้งค่าให้ส่งอีเมลแจ้งเตือนอัตโนมัติแม้ปิดคอม (GitHub Actions)

1. ไปที่เมนู **Settings** ของ Repository นี้ -> **Secrets and variables** -> **Actions**
2. กดปุ่ม **New repository secret** แล้วเพิ่มค่า 3 ตัวนี้:
   - `ALERT_EMAIL_TO` : อีเมลผู้รับแจ้งเตือน (เช่น `your_email@gmail.com`)
   - `SMTP_USER` : อีเมล Gmail ที่ใช้ส่ง (เช่น `your_email@gmail.com`)
   - `SMTP_PASSWORD` : รหัสผ่านสำหรับแอป 16 หลักของ Gmail (ขอได้จาก https://myaccount.google.com/apppasswords)
3. ไปที่แท็บ **Actions** -> เลือก **Cover Dance Contest Email Alert** -> กด **Run workflow** เพื่อทดสอบส่งอีเมลทันที!
   - ระบบตั้งเวลา (Cron) ให้รันอัตโนมัติทุกวันจันทร์และวันศุกร์ เวลา 09:00 น. (เวลาไทย)
