# SOS Emergency System - Technical Report

## 1. Project Overview (Project Ka Parichay)
Yeh ek advanced **SOS Emergency Web Application** hai jo users ki safety ke liye banaya gaya hai. Iska main kaam mushkil samay (emergency) mein turant madad pahunchana aur contacts ko alert dena hai. Isme advanced AI aur community support features bhi integrated hain.

---

## 2. Key Features (Main Khoobiyan)

### 🚨 Hybrid SOS Triggering
- **Manual Click:** Instant activation via Dashboard.
- **Guardian Timer (Safety Check-in):** Agar user timer khatam hone se pehle check-in nahi karta, toh auto-SOS bhejta hai.
- **AI Voice Analysis (Gemini):** System voice pattern aur screams ko detect karke automatic trigger kar sakta hai.

### 📍 Precision Alerts & Tracking
- **Multi-Channel Notifications:** SMS (Fast2SMS) aur Email (Professional Templates) ke zariye alerts.
- **Live Tracking:** User ki live location Socket.IO ke zariye real-time update hoti hai.
- **Secure Tokens:** Tracking links unique tokens ke zariye secure hote hain.

### 👥 Volunteer Responder Network
- **Hyper-local Help:** 500m radius mein maujood volunteers ko alert jata hai.
- **Socket.IO Rooms:** Volunteers ko instant pop-up alerts milte hain unke dashboard par.

### 🤖 AI Emergency Assistant
- **First Aid Tips:** Gemini 1.5 Flash ke zariye situations ke hisaab se immediate advice.
- **Bilingual (Hinglish):** User Hindi ya English dono mein chat kar sakta hai.

### 📹 Evidence & Data
- **Auto Recording:** Audio/Video capture automatically start hota hai aur secure server par upload hota hai.
- **Medical Dashboard:** Responders ko user ka Blood Group aur medical conditions ki jaankari milti hai.

---

## 3. Technology Stack (Use ki gayi technology)

| Component | Technology |
| :--- | :--- |
| **Backend** | Python (Flask Framework) |
| **Database** | SQLite (SQLAlchemy) |
| **Real-time Engine** | Flask-SocketIO (WebSockets) |
| **Frontend** | HTML5, CSS3, JavaScript (Vanilla) |
| **Communications** | Flask-Mail (Email), Fast2SMS API (SMS) |
| **Artificial Intelligence** | Google Gemini (1.5 Flash & 2.0 Flash) |
| **Security** | Flask-Limiter (Rate limiting), Bcrypt (Password Hashing) |

---

## 4. System Workflow (Kaam Kaise Karta Hai)

```mermaid
graph TD
    A[User Sign up / Login] --> B[Add Emergency Contacts]
    B --> C{Trigger Action}
    
    C --> D[Manual SOS Button]
    C --> E[Guardian Timer Expiry]
    C --> F[AI Audio Detection (Scream)]
    
    D & E & F --> G[Broadcast Alert]
    
    G --> H[SMS & Email to Contacts]
    G --> I[Notify Volunteers within 500m]
    G --> J[Start Evidence Recording]
    G --> K[Open Live Tracking Feed]
    
    L[AI Assistant] <--> M[Situation Guide/First Aid]
```

---

## 5. File Structure (Project ki files)

- `app.py`: Backend engines, models, route logic, aur background workers.
- `static/`:
    - `sos-main.css`: Fully responsive modern glassmorphism design.
    - `sos-main.js`: Location tracking, Socket.IO updates, aur SOS triggers logic.
    - `evidence/`: Uploaded emergency audio/video files.
- `templates/`: HTML structures (Splash, Dashboard, Auth, Tracking).
- `instance/database.db`: SQLAlchemy database file.
- `.env`: API Keys management.

---

## 6. Setup & Installation (Kaise Chalayein)

1. Python install karein.
2. Saari requirements install karein:
   ```bash
   pip install -r requirements.txt
   ```
3. `.env` file setup karein:
   ```env
   GEMINI_API_KEY=your_key
   FAST2SMS_API_KEY=your_key
   MAIL_PASSWORD=your_app_password
   ```
4. App run karein:
   ```bash
   python app.py
   ```
