# SOS Emergency System - Project Summary

## 1. Project Overview
The SOS Emergency System is an advanced web application designed to ensure user safety by providing immediate assistance during emergencies and alerting designated contacts. It integrates advanced artificial intelligence and community support features for a comprehensive safety solution.

## 2. Key Features

### 🚨 Hybrid SOS Triggering
- **Manual Click:** Instant SOS activation via the user dashboard.
- **Guardian Timer (Safety Check-in):** Automatically triggers an SOS if the user fails to check in before the timer expires.
- **AI Voice Analysis (Gemini):** Automatically detects distress voice patterns and screams to trigger an SOS.

### 📍 Precision Alerts & Tracking
- **Multi-Channel Notifications:** Sends alerts via SMS (using Fast2SMS) and Email (with professional templates).
- **Live Tracking:** Real-time updates of the user's live location using Socket.IO.
- **Secure Tokens:** Tracking links are secured with unique cryptographic tokens.

### 👥 Volunteer Responder Network
- **Hyper-local Help:** Alerts volunteers present within a 500m radius of the emergency.
- **Socket.IO Rooms:** Volunteers receive instant pop-up alerts on their dashboards.

### 🤖 AI Emergency Assistant
- **First Aid Tips:** Provides immediate, situation-specific advice using Google Gemini 1.5 Flash.
- **Bilingual Support:** Users can interact with the assistant in both English and Hindi.

### 📹 Evidence & Data
- **Auto Recording:** Automatically captures audio and video, uploading it securely to the server.
- **Medical Dashboard:** Responders get access to the user's critical medical information like blood group and pre-existing conditions.

## 3. Technology Stack
- **Backend:** Python (Flask Framework)
- **Database:** SQLite (SQLAlchemy)
- **Real-time Engine:** Flask-SocketIO (WebSockets)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Communications:** Flask-Mail (Email), Fast2SMS API (SMS)
- **AI Capabilities:** Google Gemini (1.5 Flash & 2.0 Flash)
- **Security:** Flask-Limiter (Rate limiting), Bcrypt (Password Hashing)

## 4. System Workflow
1. User signs up and adds emergency contacts.
2. SOS is triggered via Manual Button, Guardian Timer expiry, or AI Audio Detection.
3. The system broadcasts alerts:
   - Sends SMS and Emails to emergency contacts.
   - Notifies volunteers within a 500m radius.
   - Starts evidence recording (audio/video).
   - Opens a live tracking feed.
4. User/Responders can consult the AI Assistant for First Aid and situation guidance.
