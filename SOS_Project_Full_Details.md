# SOS EMERGENCY SYSTEM: COMPLETE PROJECT DOCUMENTATION

## 1. Project Overview
The **SOS Emergency System** is an advanced, AI-integrated personal safety platform designed to provide immediate assistance during life-threatening situations. Unlike traditional emergency apps that rely solely on manual button presses, this system leverages **Google Gemini AI** for voice-activated danger detection, **SocketIO** for real-time location streaming, and a **Geofenced Volunteer Network** to ensure help arrives from the closest possible source.

---

## 2. Core Features

### 🚨 Multi-Mode SOS Triggering
-   **Manual SOS**: A high-visibility pulsing button for immediate activation.
-   **Voice-Activated (AI)**: Continuously monitors audio for distress keywords (e.g., "Help", "Bachao") or sounds of struggle (screams) using Gemini 2.0 Flash.
-   **Guardian Timer**: A proactive safety check-in. If a user doesn't check in within a set time, a full SOS is automatically triggered after a 1-minute grace period.

### 📍 Real-Time Tracking & Alerting
-   **Automated Alerts**: Dispatches SMS (via Fast2SMS) and rich HTML Emails (via Flask-Mail) to all emergency contacts instantly.
-   **Live Tracking Room**: Responders receive a secure, UUID-protected link to view the victim’s movement on a real-time map.
-   **Medical Briefing**: Alerts include the victim's blood group, medical conditions, and current address to assist first responders.

### 🛡️ Evidence & Security
-   **Automated Evidence Capture**: Automatically records audio/video chunks and uploads them to the server during an active SOS.
-   **OTP-Based Auth**: Secure login and signup using 4-digit Email OTPs.
-   **Rate Limiting**: Protection against brute-force attacks on login and AI endpoints.

### 🤝 Volunteer Network (Good Samaritan Mode)
-   Uses the **Haversine Formula** to identify active users within a 500-meter radius of the victim.
-   Notifies volunteers with a "Directions" button to provide immediate local assistance.

### 🤖 AI-Powered SOS Chatbot
-   A bilingual (Hinglish/English) chatbot powered by Gemini 1.5 Flash that provides first-aid instructions, emergency procedures, and emotional support.

---

## 3. Technical Stack

### Backend
-   **Framework**: Flask (Python 3.10+)
-   **Real-time Communication**: Socket.IO (Bidirectional WebSocket)
-   **Database**: SQLite with SQLAlchemy ORM
-   **Security**: PBKDF2 Password Hashing, Flask-Limiter, UUIDv4 for tracking tokens.

### Frontend
-   **Logic**: Vanilla JavaScript (ES6+)
-   **Styling**: Modern CSS3 (Glassmorphism, Dark Mode, Responsive Design)
-   **APIs**: Geolocation API, MediaRecorder API (Audio/Video), Google Maps JavaScript API.

### AI & Integration
-   **LLM**: Google Gemini 1.5 Flash (Chatbot) & Gemini 2.0 Flash (Audio analysis)
-   **Communication**: Fast2SMS API (SMS Gateway), Gmail SMTP (Email Service)

---

## 4. System Architecture

### Data Flow (SOS Event)
1.  **Trigger**: User triggers SOS (Manual/Voice/Timer).
2.  **Data Retrieval**: System pulls user profile (Medical data) and Emergency Contacts from the DB.
3.  **Broadcast**: 
    -   **SMS**: Sent to phone numbers via Fast2SMS.
    -   **Email**: Rich HTML "Responder Briefing" sent via SMTP.
    -   **Volunteers**: SocketIO event emitted to all users within 500m.
4.  **Live Sync**: Device streams GPS coordinates every 5 seconds via SocketIO.
5.  **Evidence**: MediaRecorder captures 5s chunks and POSTs them to `/upload_evidence`.

---

## 5. Database Schema (Key Entities)

| Entity | Description |
| :--- | :--- |
| **User** | Credentials, Profile (Blood group, Med details), Tracking Token, Volunteer Status. |
| **Contact** | Emergency contact name, phone, and email linked to a User ID. |
| **SafetyTimer** | Expiry time, status (active/triggered), and host URL for Guardian Timer. |
| **Evidence** | Mappings of recorded filenames to specific emergency sessions. |

---

## 6. Setup & Installation

### Prerequisites
-   Python 3.10+
-   Google Gemini API Key
-   Fast2SMS API Key (Optional for SMS)
-   Gmail App Password (for SMTP)

### Steps
1.  **Clone & Install**:
    ```bash
    git clone <repo_url>
    cd sos-emergency-system
    pip install -r requirements.txt
    ```
2.  **Environment Variables (`.env`)**:
    ```env
    SECRET_KEY=your_secret_key
    GEMINI_API_KEY=your_gemini_key
    MAIL_USERNAME=your_email@gmail.com
    MAIL_PASSWORD=your_app_password
    FAST2SMS_API_KEY=your_sms_key
    ```
3.  **Initialize DB**:
    ```bash
    python migrate.py
    ```
4.  **Run Server**:
    ```bash
    python app.py
    ```
    *Access at `http://localhost:5000`*

---

## 7. Future Roadmap
1.  **Wearable Integration**: Direct triggers from Apple Watch/WearOS.
2.  **Police/Hospital Dashboard**: Direct API integration with local law enforcement dispatch.
3.  **Offline P2P Alerts**: Using Bluetooth Mesh networking for alerts when internet is unavailable.
4.  **Predictive AI**: Analyzing user movement patterns to predict potential danger before it happens.

---

**Developed with ❤️ for Human Safety.**
