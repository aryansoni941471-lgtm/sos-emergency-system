# SOS EMERGENCY SYSTEM: A COMPREHENSIVE PROJECT REPORT

**Project Name:** SOS Emergency System  
**Developed By:** [Your Name/Team Name]  
**Technology Stack:** Python, Flask, Google Gemini AI, SocketIO, SQLite  
**Date:** April 2026

---

## Abstract

The **SOS Emergency System** is a state-of-the-art, AI-powered personal safety application designed to provide immediate assistance during critical situations. Integrating advanced technologies like **Google Gemini 3 Flash** for voice-activated danger detection, **SocketIO** for real-time location tracking, and **Flask** for a robust backend, the system ensures a seamless bridge between a victim and their emergency contacts or nearby volunteers. 

Key features include automated SOS alerts via SMS and Email, a "Guardian Timer" safety check-in, real-time geolocation tracking with secure tokens, and an evidence capture system that automatically records audio and video during an emergency. The system also leverages a volunteer network to notify individuals within a 500-meter radius, ensuring that help arrives even faster than traditional emergency services. This report provides a detailed analysis of the system’s architecture, technical implementation, and future scalability.

---

## Table of Contents (Index)

1.  **Chapter 1: Introduction** ................................................................ Page 4
    *   1.1 Project Overview
    *   1.2 Motivation
    *   1.3 Objectives
    *   1.4 Scope of the Project
2.  **Chapter 2: Problem Statement** ...................................................... Page 7
    *   2.1 Existing Systems and Limitations
    *   2.2 Proposed Solution
    *   2.3 Feasibility Study
3.  **Chapter 3: Requirement Analysis** .................................................. Page 10
    *   3.1 Functional Requirements
    *   3.2 Non-Functional Requirements
    *   3.3 Hardware Requirements
    *   3.4 Software Requirements
4.  **Chapter 4: System Design & Architecture** ...................................... Page 13
    *   4.1 System Architecture
    *   4.2 Database Design (ER Diagram)
    *   4.3 Data Flow Diagrams
5.  **Chapter 5: Technology Stack** ......................................................... Page 16
    *   5.1 Frontend Technologies
    *   5.2 Backend Logic (Flask)
    *   5.3 AI Integration (Gemini)
    *   5.4 Communication Protocols (SocketIO)
6.  **Chapter 6: Module-wise Description** .............................................. Page 19
    *   6.1 Authentication Module
    *   6.2 SOS Alert & Evidence Module
    *   6.3 Live Tracking Module
    *   6.4 Guardian Timer & Volunteer Network
7.  **Chapter 7: Security & Reliability** ................................................... Page 23
    *   7.1 Data Protection
    *   7.2 Rate Limiting & OTP Security
8.  **Chapter 8: Future Scope & Conclusion** .......................................... Page 25

---

## Chapter 1: Introduction

### 1.1 Project Overview
In an era where personal safety is a growing concern, technology plays a pivotal role in bridging the gap between danger and assistance. The **SOS Emergency System** is an integrated safety platform that transforms a smartphone into a life-saving tool. Unlike traditional apps that require manual interaction, our system utilizes AI to "listen" for distress signals, ensuring that even if a user is unable to reach their phone, an alert is dispatched.

### 1.2 Motivation
The primary motivation behind this project is the increasing need for reliable, hands-free safety measures for students, travelers, and vulnerable populations. Current emergency services (like 100 or 112) are essential but can sometimes be slow or inaccessible during the first few critical seconds of a crime or medical emergency. We aimed to create a system that empowers the community (Volunteers) and the user’s personal circle (Contacts) through real-time data and AI.

### 1.3 Objectives
- To develop a hands-free emergency detection system using AI.
- To provide real-time location tracking for emergency responders.
- To automate the collection of audio-visual evidence during an incident.
- To build a decentralized volunteer network for faster local response.
- To ensure user data security through OTP-based authentication.

### 1.4 Scope of the Project
The scope of this project extends from individual personal safety to community-wide emergency management. It is designed to be a Progressive Web App (PWA) that works seamlessly across mobile and desktop environments. Future iterations can include wearable integration (Smartwatches) and IoT-based emergency buttons for homes.

---

## Chapter 2: Problem Statement

### 2.1 Existing Systems and Limitations
Most existing safety apps suffer from three major flaws:
1.  **Manual Activation**: They require the user to unlock their phone and press a button, which is often impossible during a struggle.
2.  **Lack of Context**: They send a simple text message but don't provide real-time movement data or medical context.
3.  **Isolation**: They notify family members who might be hundreds of kilometers away, ignoring the people right next to the victim (Potential Volunteers).

### 2.2 Proposed Solution
The **SOS Emergency System** addresses these by:
- **AI Audio Monitoring**: Detecting screams or keywords (e.g., "Help", "Bachao") automatically.
- **Guardian Timer**: If a user is entering a risky area (like a dark alley), they can set a timer. If they don't check in, the system alerts contacts automatically.
- **Volunteer Geofencing**: Automatically alerting other "Volunteer" users within 500 meters of the victim.
- **Detailed Responder Briefing**: Sending emails with the victim’s blood group, medical conditions, and a live map link.

---

## Chapter 3: Requirement Analysis

### 3.1 Functional Requirements
- **User Authentication**: Secure registration and login using OTP (One-Time Password) to prevent unauthorized access.
- **SOS Triggering**: Multiple ways to trigger (Manual button, Voice detection, Timer expiry).
- **Automated Communication**: Sending SMS via Fast2SMS and rich HTML emails via Flask-Mail.
- **Real-time Geolocation**: Continuous location updates using the Geolocation API and SocketIO.
- **Evidence Management**: Recording and uploading chunks of audio/video to the server.

### 3.2 Non-Functional Requirements
- **Latency**: Alerts must be dispatched within seconds of a trigger.
- **Reliability**: The system must have a fallback (Email) if SMS services fail.
- **Security**: Tracking links must be protected by unique, non-guessable tokens (UUIDs).
- **Usability**: High-contrast, easy-to-use interface for high-stress situations.

### 3.3 Hardware Requirements
- **Client Side**: Smartphone or Laptop with a working Microphone, Camera, and GPS.
- **Server Side**: Minimum 2GB RAM, 10GB Storage for evidence files.

### 3.4 Software Requirements
- **Language**: Python 3.10+
- **Framework**: Flask (Python), Socket.IO
- **Database**: SQLite (SQLAlchemy ORM)
- **AI Models**: Google Gemini 1.5 Flash (Chat), Gemini 2.0 Flash (Audio analysis)
- **External APIs**: Fast2SMS (SMS), Gmail SMTP (Email)

---

## Chapter 4: System Design & Architecture

### 4.1 System Architecture
The SOS Emergency System follows a **Client-Server Architecture** with real-time bidirectional communication.
-   **Frontend**: Built using HTML5, Vanilla CSS3, and JavaScript. It handles geolocation, camera/microphone access, and SocketIO event listening.
-   **Backend**: A Flask application serves as the central hub, managing database interactions, authentication, and external API calls (SMS/Email/AI).
-   **Real-time Layer**: Socket.IO enables live location streaming and instant broadcast of SOS alerts to nearby volunteers.
-   **AI Layer**: The system interfaces with Google GenAI models to process audio streams and provide intelligent chatbot responses.

### 4.2 Database Design
The system uses an **Entity-Relationship (ER)** model implemented in SQLite. Key entities include:
1.  **User**: Stores credentials, profile data (blood group, mobile), and a unique `tracking_token`.
2.  **Contact**: Stores emergency contact details linked to a specific user.
3.  **SafetyTimer**: Tracks the state and expiry time of "Guardian" check-ins.
4.  **Evidence**: (FileSystem based) Maps recorded files to specific emergency sessions.

### 4.3 Data Flow
1.  **Trigger**: User triggers SOS (Manual/AI/Timer).
2.  **Fetch Details**: System retrieves user profile and contact list from DB.
3.  **Alert Dispatch**: Parallel processes send SMS (Fast2SMS) and Email (Flask-Mail).
4.  **Live Sync**: Device starts sending lat/lon via SocketIO; server broadcasts this to the "Live Track" room.
5.  **Evidence Capture**: Browser records 5-second chunks and uploads them to the `/upload_evidence` endpoint.

---

## Chapter 5: Technology Stack

### 5.1 Backend: Python & Flask
Flask was chosen for its lightweight nature and extensibility. It allows for rapid development of RESTful APIs while handling session management securely. We used `Flask-SQLAlchemy` for ORM, ensuring database operations are clean and safe from SQL injection.

### 5.2 Real-time: Socket.IO
Unlike standard HTTP requests, Socket.IO provides a persistent connection. This is critical for **Live Tracking**. When a victim is moving, their coordinates need to be updated on the responder's map instantly without refreshing the page.

### 5.3 AI: Google Gemini 1.5 & 2.0 Flash
-   **Gemini 2.0 Flash**: Used for high-speed audio analysis. It analyzes 5-second webm chunks to detect distress patterns (screams, struggle sounds).
-   **Gemini 1.5 Flash**: Powers the "SOS Chatbot," providing first-aid advice and emergency procedures in Hinglish.

### 5.4 Communication: Fast2SMS & SMTP
-   **Fast2SMS**: A reliable SMS gateway used to send critical alerts that don't depend on an internet connection for the recipient.
-   **SMTP (Gmail)**: Used for "Responder Briefings," sending high-density information (Live links + Medical data) that SMS cannot carry.

---

## Chapter 6: Module-wise Description

### 6.1 Authentication & Profile Module
This module handles secure user onboarding.
-   **OTP Verification**: During signup and login, a 4-digit code is sent to the user's email to verify identity.
-   **Profile Management**: Users can store critical medical data (Blood group, allergies) and an emergency address, which are vital for first responders.

### 6.2 Emergency SOS Alert System
The core of the application. When triggered:
1.  It captures the current GPS coordinates.
2.  It sends an SMS to all saved contacts.
3.  It sends a rich email with a **Google Maps link** and a **Live Tracking link**.
4.  It initiates the "Volunteer Broadcast."

### 6.3 Live Tracking Module
Uses a unique `tracking_token` for security. Responders can view the victim's location on a real-time map (`track.html`). The token ensures that even if someone knows the user's ID, they cannot track them without the private link generated at the time of the emergency.

### 6.4 Guardian Timer (Safety Check-in)
A proactive safety feature.
-   User sets a timer (e.g., "Walking home - 20 mins").
-   If the timer expires without a manual check-in, a **1-minute grace period** starts.
-   A verification email is sent to the user.
-   If still no response, a full SOS is triggered automatically.

### 6.5 Volunteer Network
Leverages the "Good Samaritan" concept. The system calculates the distance between the victim and other active users. If a user has "Volunteer Mode" ON and is within 500 meters, they receive a browser notification with a "Directions" button to help the victim immediately.

---

## Chapter 7: Security & Reliability

### 7.1 Data Protection
All user passwords are hashed using `pbkdf2:sha256` before being stored in the database. This ensures that even in the event of a database leak, user credentials remain secure. Session cookies are configured with `HttpOnly` and `SameSite=Lax` to prevent Cross-Site Scripting (XSS) and Cross-Site Request Forgery (CSRF).

### 7.2 Rate Limiting
To prevent brute-force attacks on the OTP and Login endpoints, the system implements `Flask-Limiter`.
-   **Login/Signup**: Limited to 5 attempts per minute.
-   **AI Analysis**: Limited to 10 requests per minute to manage API quotas and prevent abuse.

### 7.3 Secure Tracking
The live tracking feature does not use sequential IDs. Instead, it uses a **Version 4 UUID** (Universally Unique Identifier). This makes tracking links virtually impossible to guess, ensuring only those with the official SOS alert can view the victim's location.

---

## Chapter 8: Key Algorithms & Logic

### 8.1 Haversine Formula for Proximity
To identify nearby volunteers, the system uses the Haversine formula to calculate the distance between two points on the Earth's surface:
```python
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371.0  # Earth radius in kilometers
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c
```

### 8.2 Guardian Timer Background Worker
The system runs a background thread that constantly monitors the `SafetyTimer` table.
1.  **Check Expiry**: If `expires_at` < `now`, send a verification email.
2.  **Grace Period**: Wait 60 seconds.
3.  **Final Trigger**: If no check-in, broadcast SOS via SMS/Email and trigger evidence capture.

---

## Chapter 9: User Interface Design

### 9.1 Design Philosophy: "Urgency & Clarity"
The UI uses a high-contrast theme (Red/Black/White) to signify urgency.
-   **Main Button**: A large, pulsing "SOS" button centered on the screen for easy access.
-   **Glassmorphism**: Modern UI elements with subtle transparency for a premium feel.
-   **Responsive Design**: Optimized for mobile screens where most emergencies occur, while maintaining a detailed dashboard for desktop users.

### 9.2 Accessibility
-   Large touch targets for users whose hands might be shaking.
-   Simple, clear language (Bilingual support) for users in high-stress states.

---

## Chapter 10: Conclusion & Future Scope

### 10.1 Conclusion
The **SOS Emergency System** is more than just an app; it is a comprehensive safety infrastructure. By combining the immediate notification capabilities of SMS/Email with the intelligence of AI and the speed of a local volunteer network, we have created a system that significantly reduces response time and increases the chances of a positive outcome in an emergency.

### 10.2 Future Scope
1.  **Wearable Integration**: Direct SOS triggers from Apple Watch or Android Wear.
2.  **Police Dashboard**: A dedicated interface for law enforcement to view live feeds of active emergencies.
3.  **Offline Mode**: Using Bluetooth Low Energy (BLE) or Mesh Networking to alert nearby users when no internet is available.
4.  **Medical IoT**: Integrating with heart rate monitors to trigger an SOS if a sudden health anomaly (like a fall or heart attack) is detected.

---

## References
1.  Flask Documentation: https://flask.palletsprojects.com/
2.  Google GenAI SDK: https://ai.google.dev/
3.  Socket.io Protocol: https://socket.io/docs/v4/
4.  Fast2SMS API Guide: https://www.fast2sms.com/








