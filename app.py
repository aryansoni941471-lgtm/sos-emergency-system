from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import requests
import os
import random
from flask_socketio import SocketIO, emit
from flask_mail import Mail, Message
from dotenv import load_dotenv
import datetime
import threading
import time
from google import genai
from google.genai import types
import math
import uuid
import json

import uuid
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

load_dotenv()

app = Flask(__name__)

# 🔐 Secret key for session
app.secret_key = os.getenv("SECRET_KEY", os.urandom(24))
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 1 day

# 📦 Database config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db' # Flask-SQLAlchemy 3+ resolves this to instance/ database.db
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
# In a real prod environment, set SESSION_COOKIE_SECURE = True

# 📧 Email config (Fallback)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False  # Explicitly disable SSL to avoid TLS conflict
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', 'sosresponse@gmail.com')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', 'secretapppassword')
app.config['MAIL_DEFAULT_SENDER'] = app.config['MAIL_USERNAME']

db = SQLAlchemy(app)
mail = Mail(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# 🚀 ASYNC HELPERS for Smooth Performance
def send_async_email(app_context, msg):
    with app_context:
        try:
            mail.send(msg)
        except Exception as e:
            print(f"❌ [ASYNC EMAIL ERROR]: {str(e)}")

def send_async_sms(payload, headers):
    try:
        response = requests.post("https://www.fast2sms.com/dev/bulkV2", json=payload, headers=headers, timeout=10)
        print(f"📡 [ASYNC SMS RESPONSE]: {response.status_code} {response.text}")
    except Exception as e:
        print(f"❌ [ASYNC SMS ERROR]: {str(e)}")

# 🛡️ Rate Limiter
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://",
)

# 🚑 LOCAL FIRST AID FALLBACK (Works without Internet/AI)
LOCAL_FIRST_AID = {
    "bleeding": "🩸 **BLEEDING FIRST AID:**\n1. Apply firm, direct pressure to the wound with a clean cloth.\n2. Keep the limb elevated above heart level.\n3. Do not remove the cloth if it soaks through; add more on top.\n4. Call 112 if bleeding doesn't stop.",
    "accident": "🚗 **ACCIDENT FIRST AID:**\n1. Ensure your own safety first.\n2. Do not move injured people unless there's an immediate threat (like fire).\n3. Check for breathing and pulse.\n4. Call 112 and provide your exact location.",
    "cpr": "🫀 **CPR INSTRUCTIONS:**\n1. Call 112 immediately.\n2. Push hard and fast in the center of the chest (100-120 compressions/min).\n3. Allow the chest to recoil completely between pushes.",
    "burn": "🔥 **BURN FIRST AID:**\n1. Run cool (not cold) tap water over the burn for 20 minutes.\n2. Remove jewelry or tight clothing before the area swells.\n3. Cover loosely with sterile plastic wrap or a clean cloth.",
    "choking": "✋ **CHOKING (Heimlich):**\n1. Stand behind the person.\n2. Wrap arms around waist. Make a fist.\n3. Perform 5 quick upward thrusts above the navel.",
    "fracture": "🦴 **FRACTURE/BONE INJURY:**\n1. Do not try to realign the bone.\n2. Immobilize the area using a split or padding.\n3. Apply ice packs to reduce swelling (not directly on skin).",
    "poison": "🧪 **POISONING:**\n1. Identify what was swallowed.\n2. Do not induce vomiting unless told by a doctor.\n3. Call 112 or Poison Control immediately."
}

# In-memory dictionary to store latest live locations for tracker sync
LIVE_LOCATIONS = {}

# ---------------- UTILS ---------------- #

def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculate the great circle distance between two points in km."""
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return float('inf')
    
    R = 6371.0  # Earth radius in kilometers

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2)**2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2)**2
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

# ---------------- DATABASE MODELS ---------------- #

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    gender = db.Column(db.String(20), default="Not Specified")
    blood_group = db.Column(db.String(10), default="Unknown")
    medical_conditions = db.Column(db.String(200), default="None")
    emergency_address = db.Column(db.String(200), default="")
    last_lat = db.Column(db.Float, nullable=True)
    last_lon = db.Column(db.Float, nullable=True)
    profile_pic = db.Column(db.String(255), default="default-avatar.png")
    mobile = db.Column(db.String(15), default="")
    dob = db.Column(db.String(20), nullable=True)
    tracking_token = db.Column(db.String(100), unique=True, nullable=True)
    is_volunteer = db.Column(db.Boolean, default=False)


class SafetyTimer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    expires_at = db.Column(db.DateTime)
    verification_sent_at = db.Column(db.DateTime, nullable=True)
    note = db.Column(db.String(200))
    host_url = db.Column(db.String(200))
    status = db.Column(db.String(20), default="active") # active, verification_sent, completed, triggered


class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(15))
    email = db.Column(db.String(100))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))



# ---------------- EMAIL TEMPLATES ---------------- #

def get_email_layout(content):
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
        <style>
            body {{ font-family: 'Inter', 'Segoe UI', Arial, sans-serif; line-height: 1.6; color: #1e293b; margin: 0; padding: 0; background-color: #f8fafc; }}
            .wrapper {{ padding: 40px 10px; background-color: #f8fafc; }}
            .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.05), 0 8px 10px -6px rgba(0,0,0,0.05); border: 1px solid #e2e8f0; }}
            .header {{ background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%); padding: 40px 20px; text-align: center; color: white; }}
            .header h1 {{ margin: 0; font-size: 28px; font-weight: 700; letter-spacing: -0.025em; text-transform: uppercase; }}
            .content {{ padding: 40px; }}
            .footer {{ background: #f1f5f9; padding: 30px; text-align: center; font-size: 13px; color: #64748b; border-top: 1px solid #e2e8f0; }}
            .footer p {{ margin: 5px 0; }}
            .button {{ display: inline-block; padding: 14px 28px; background-color: #ef4444; color: #ffffff !important; text-decoration: none; border-radius: 8px; font-weight: 600; margin-top: 25px; transition: background 0.2s; }}
            .otp-container {{ background: #f8fafc; border: 2px solid #e2e8f0; border-radius: 12px; padding: 30px; text-align: center; margin: 30px 0; }}
            .otp-code {{ font-size: 42px; font-weight: 800; letter-spacing: 10px; color: #b91c1c; margin: 0; font-family: 'Courier New', Courier, monospace; }}
            .alert-container {{ background: #fff1f2; border-left: 6px solid #ef4444; border-radius: 4px; padding: 20px; margin: 25px 0; }}
            .details-list {{ width: 100%; border-collapse: separate; border-spacing: 0; margin-top: 20px; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden; }}
            .details-list td {{ padding: 12px 15px; border-bottom: 1px solid #f1f5f9; background: white; }}
            .details-list tr:last-child td {{ border-bottom: none; }}
            .label {{ font-weight: 600; color: #475569; width: 35%; background: #f8fafc !important; }}
            @media screen and (max-width: 600px) {{
                .content {{ padding: 25px; }}
                .otp-code {{ font-size: 32px; letter-spacing: 6px; }}
            }}
        </style>
    </head>
    <body>
        <div class="wrapper">
            <div class="container">
                <div class="header">
                    <h1>SOS Emergency</h1>
                </div>
                <div class="content">
                    {content}
                </div>
                <div class="footer">
                    <p><strong>SOS Emergency Response System</strong></p>
                    <p>Connecting people in critical moments.</p>
                    <p style="margin-top: 15px; font-size: 11px;">&copy; 2026 SOS Emergency. All rights reserved.</p>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

def get_otp_email_html(username, otp, task_name="Account Verification"):
    content = f"""
        <h2 style="color: #0f172a; margin-top: 0; font-size: 24px;">Security Verification</h2>
        <p style="color: #475569;">Hello <strong>{username}</strong>,</p>
        <p style="color: #475569;">To proceed with your <strong>{task_name}</strong>, please use the following verification code:</p>
        
        <div class="otp-container">
            <span style="display: block; font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; margin-bottom: 10px; letter-spacing: 0.1em;">Your Security Code</span>
            <p class="otp-code">{otp}</p>
        </div>
        
        <div style="background: #f1f5f9; border-radius: 8px; padding: 15px; font-size: 13px; color: #64748b; margin-top: 20px;">
            <p style="margin: 0;"><strong>Shield Note:</strong> This code is valid for a limited time. If you didn't request this, please ignore this email.</p>
        </div>
        
        <p style="margin-top: 30px; color: #475569;">Stay Secure,<br><strong>SOS Team</strong></p>
    """
    return get_email_layout(content)

def get_sos_email_html(user, message_text, details_dict, location_url=None, tracking_url=None):
    location_btn = f'<a href="{location_url}" class="button" style="background: #10b981; border: none;">📍 View Location</a>' if location_url else ""
    tracking_btn = f'<a href="{tracking_url}" class="button" style="background: #dc2626; border: none; margin-left: 10px;">🔴 Live Tracker</a>' if tracking_url else ""
    
    details_html = ""
    for label, value in details_dict.items():
        details_html += f'<tr><td class="label">{label}</td><td>{value or "N/A"}</td></tr>'

    content = f"""
        <div style="text-align: center; margin-bottom: 30px;">
            <div style="display: inline-block; background: #dc2626; color: white; padding: 8px 20px; border-radius: 100px; font-weight: 700; font-size: 12px; text-transform: uppercase; letter-spacing: 0.1em; animation: pulse 2s infinite;">
                🚨 Urgent SOS Alert
            </div>
        </div>
        
        <h2 style="color: #991b1b; margin-top: 0; text-align: center; font-size: 32px; font-weight: 800; letter-spacing: -0.025em;">IMMEDIATE ASSISTANCE REQUIRED</h2>
        
        <div class="alert-container">
            <p style="margin: 0; font-size: 18px; font-weight: 600; color: #b91c1c; line-height: 1.4;">"{message_text}"</p>
        </div>
        
        <h3 style="font-size: 16px; color: #1e293b; margin-top: 40px; margin-bottom: 15px; border-bottom: 2px solid #f1f5f9; padding-bottom: 8px;">Responder Briefing</h3>
        <table class="details-list">
            {details_html}
        </table>

        <div style="text-align: center; margin-top: 40px;">
            <p style="font-size: 14px; color: #64748b; margin-bottom: 20px;">Actions to take immediately:</p>
            {location_btn}
            {tracking_btn}
        </div>
        
        <div style="margin-top: 40px; padding: 20px; background: #f8fafc; border-radius: 12px; border: 1px solid #e2e8f0;">
            <p style="margin: 0; font-size: 12px; color: #94a3b8; font-style: italic;">
                This message was dispatched automatically by <strong>{user.username}</strong>'s SOS Integrated Safety System. 
            </p>
        </div>
    """
    return get_email_layout(content)

def get_evidence_email_html(user, evidence_url, timestamp):
    content = f"""
        <div style="text-align: center; margin-bottom: 30px;">
            <div style="display: inline-block; background: #3b82f6; color: white; padding: 6px 16px; border-radius: 100px; font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em;">
                🛡️ System Evidence Report
            </div>
        </div>
        
        <h2 style="color: #1e3a8a; margin-top: 0; font-size: 24px; font-weight: 800;">Critical Evidence Recorded</h2>
        <p style="color: #475569;">Hello,</p>
        <p style="color: #475569;">The SOS system has automatically captured and secured video/audio evidence from <strong>{user.username}</strong>'s device.</p>
        
        <div style="background: #eff6ff; border-radius: 12px; padding: 25px; margin: 25px 0; border: 1px solid #dbeafe;">
            <div style="margin-bottom: 15px;">
                <span style="font-size: 12px; color: #60a5fa; font-weight: 700; text-transform: uppercase;">Capture Log</span>
            </div>
            <p style="margin: 5px 0; font-size: 14px; color: #1e40af;"><strong>Timestamp:</strong> {timestamp}</p>
            <p style="margin: 5px 0; font-size: 14px; color: #1e40af;"><strong>User Identity:</strong> {user.username} ({user.email})</p>
        </div>

        <p style="color: #475569; font-size: 14px;">This evidence is critical for emergency verification and legal documentation. Review it immediately via the link below:</p>
        
        <div style="text-align: center;">
            <a href="{evidence_url}" class="button" style="background-color: #3b82f6; box-shadow: 0 4px 14px 0 rgba(59, 130, 246, 0.39);">📂 Access Secured Evidence</a>
        </div>
        
        <p style="margin-top: 40px; color: #94a3b8; font-size: 12px; border-top: 1px solid #f1f5f9; padding-top: 20px;">
            Security generated by SOS Integrated Response.<br><strong>Stay Vigilant.</strong>
        </p>
    """
    return get_email_layout(content)


def get_welcome_email_html(username, password):
    content = f"""
        <div style="text-align: center; margin-bottom: 30px;">
            <div style="display: inline-block; background: #10b981; color: white; padding: 6px 16px; border-radius: 100px; font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em;">
                🎉 Account Registered
            </div>
        </div>
        
        <h2 style="color: #064e3b; margin-top: 0; font-size: 24px; font-weight: 800;">Welcome to SOS Emergency!</h2>
        <p style="color: #475569;">Hello <strong>{username}</strong>,</p>
        <p style="color: #475569;">You have successfully registered in SOS Emergency. Now your safety is in our hands.</p>
        
        <div style="background: #f0fdf4; border-radius: 12px; padding: 25px; margin: 25px 0; border: 1px solid #dcfce7;">
            <div style="margin-bottom: 15px;">
                <span style="font-size: 12px; color: #10b981; font-weight: 700; text-transform: uppercase;">Your Credentials</span>
            </div>
            <p style="margin: 5px 0; font-size: 14px; color: #065f46;"><strong>Username:</strong> {username}</p>
            <p style="margin: 5px 0; font-size: 14px; color: #065f46;"><strong>Password:</strong> {password}</p>
            <p style="margin: 15px 0 0 0; font-size: 11px; color: #059669; font-style: italic;">Note: Keep these details safe. Do not share your password with anyone.</p>
        </div>

        <div style="background: #f1f5f9; border-radius: 8px; padding: 15px; font-size: 13px; color: #64748b; margin-top: 20px;">
            <p style="margin: 0;"><strong>Shield Note:</strong> Your account is active and ready. Stay safe with SOS Integrated Response.</p>
        </div>
        
        <p style="margin-top: 30px; color: #475569;">Stay Secure,<br><strong>SOS Team</strong></p>
    """
    return get_email_layout(content)


def get_guardian_verification_email_html(username, cancel_url):
    content = f"""
        <div style="text-align: center; margin-bottom: 30px;">
            <div style="display: inline-block; background: #f59e0b; color: white; padding: 6px 16px; border-radius: 100px; font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em;">
                ⏳ Safety Check-in Required
            </div>
        </div>
        
        <h2 style="color: #92400e; margin-top: 0; font-size: 24px; font-weight: 800;">Are you safe, {username}?</h2>
        <p style="color: #475569;">Your Guardian Safety Timer has expired. We are checking in to ensure you are safe before notifying your emergency contacts.</p>
        
        <div style="background: #fffbeb; border-radius: 12px; padding: 25px; margin: 25px 0; border: 1px solid #fef3c7; text-align: center;">
            <p style="margin: 0 0 20px 0; font-size: 14px; color: #92400e; font-weight: 600;">
                If you do not click the button below within <span style="color: #dc2626; font-weight: 800;">1 MINUTE</span>, your SOS alert will be automatically broadcasted.
            </p>
            <a href="{cancel_url}" class="button" style="background-color: #10b981; box-shadow: 0 4px 14px 0 rgba(16, 185, 129, 0.39);">✅ I AM SAFE - CANCEL SOS</a>
        </div>

        <p style="margin-top: 30px; color: #94a3b8; font-size: 12px;">
            This is an automated safety feature of the SOS Integrated Response system. Stay Safe.
        </p>
    """
    return get_email_layout(content)


# ---------------- ROUTES ---------------- #

@app.route('/')
def splash():
    return render_template("splash.html")


@app.route('/home')
def home():
    if "user_id" not in session:
        return redirect(url_for('login'))
    return render_template("index.html")


@app.route('/login')
def login():
    if "user_id" in session:
        return redirect(url_for('home'))
    return render_template("login.html")



@app.route('/forgot_password_otp')
def forgot_password_otp_page():
    if 'reset_email' not in session:
        return redirect(url_for('login'))
    return render_template("otp.html")


@app.route('/reset_password_page')
def reset_password_page():
    if 'reset_email_verified' not in session:
        return redirect(url_for('forgot_password'))
    return render_template("reset_password.html")


@app.route('/signup')
def signup():
    if "user_id" in session:
        return redirect(url_for('home'))
    return render_template("signup.html")


@app.route('/otp')
def otp_page():
    if 'temp_user' not in session:
        return redirect(url_for('signup'))
    return render_template("otp.html")


@app.route('/otp_login')
def otp_login_page():
    if 'temp_login_user' not in session:
        return redirect(url_for('login'))
    return render_template("otp.html")



# ---------------- AUTH ---------------- #

@app.route('/signup_user', methods=['POST'])
@limiter.limit("5 per minute")
def signup_user():
    data = request.get_json()

    username = data.get("username", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()
    gender = data.get("gender", "Not Specified").strip()
    blood_group = data.get("blood_group", "Unknown").strip()
    medical_conditions = data.get("medical_conditions", "None").strip()
    emergency_address = data.get("emergency_address", "").strip()
    mobile = data.get("mobile", "").strip()
    dob = data.get("dob", "").strip()

    if not username or not email or not password or not mobile:
        return jsonify({"success": False, "message": "All fields required (Name, Email, Mobile, Password)"})
        
    if len(password) < 6:
        return jsonify({"success": False, "message": "Password must be at least 6 characters"})

    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "Email already exists"})

    # Generate a 4-digit OTP
    otp = random.randint(1000, 9999)
    print(f"OTP for registration: {otp}")

    # Send OTP via Email
    try:
        msg = Message("Your SOS Account Verification OTP", recipients=[email])
        msg.html = get_otp_email_html(username, otp, "Account Registration")
        mail.send(msg)
    except Exception as e:
        print(f"❌ SIGNUP EMAIL ERROR: {str(e)}")

    session['temp_user'] = {
        'username': username,
        'email': email,
        'password': password,
        'gender': gender,
        'blood_group': blood_group,
        'medical_conditions': medical_conditions,
        'emergency_address': emergency_address,
        'mobile': mobile,
        'dob': dob
    }
    session['otp'] = str(otp)

    return jsonify({"success": True, "message": "OTP generated", "redirect": "/otp"})


@app.route('/verify_otp', methods=['POST'])
@limiter.limit("5 per minute")
def verify_otp():
    data = request.get_json()
    user_otp = data.get("otp", "").strip()

    if 'otp' in session and session['otp'] == user_otp:
        user_data = session.get('temp_user')
        if not user_data:
            return jsonify({"success": False, "message": "Session Expired. Please sign up again."})
        
        hashed_password = generate_password_hash(user_data['password'], method='pbkdf2:sha256')
        
        # Generate a secure unique tracking token
        tracking_token = str(uuid.uuid4())
        
        new_user = User(
            username=user_data['username'], 
            email=user_data['email'], 
            password=hashed_password,
            gender=user_data.get('gender', 'Not Specified'),
            blood_group=user_data.get('blood_group', 'Unknown'),
            medical_conditions=user_data.get('medical_conditions', 'None'),
            emergency_address=user_data.get('emergency_address', ''),
            mobile=user_data.get('mobile', ''),
            dob=user_data.get('dob', ''),
            tracking_token=tracking_token
        )
        db.session.add(new_user)
        db.session.commit()
        
        # 📧 Send Welcome Email with Credentials
        try:
            msg = Message("Welcome to SOS Emergency - Registration Successful", recipients=[user_data['email']])
            msg.html = get_welcome_email_html(user_data['username'], user_data['password'])
            mail.send(msg)
            print(f"✅ Welcome email sent to {user_data['email']}")
        except Exception as e:
            print(f"❌ WELCOME EMAIL ERROR: {str(e)}")

        session.pop('otp', None)
        session.pop('temp_user', None)
        
        return jsonify({"success": True, "message": "Signup successful"})
    else:
        return jsonify({"success": False, "message": "Invalid OTP"})


@app.route('/login_user', methods=['POST'])
@limiter.limit("5 per minute")
def login_user():
    data = request.get_json()

    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    if not email or not password:
        return jsonify({"success": False, "message": "All fields required"})

    user = User.query.filter_by(email=email).first()

    if user and check_password_hash(user.password, password):
        # Generate a 4-digit OTP for login
        otp = random.randint(1000, 9999)
        print(f"Login OTP for {email}: {otp}")

        # Send OTP via Email
        try:
            msg = Message("Your SOS Login Verification OTP", recipients=[email])
            msg.html = get_otp_email_html(user.username, otp, "Login Verification")
            mail.send(msg)
        except Exception as e:
            print(f"❌ LOGIN OTP EMAIL ERROR: {str(e)}")

        session['temp_login_user'] = {
            'id': user.id,
            'username': user.username,
            'email': user.email
        }
        session['login_otp'] = str(otp)

        return jsonify({
            "success": True,
            "message": "OTP sent to your email",
            "redirect": "/otp_login"
        })
    else:
        return jsonify({"success": False, "message": "Invalid Email or Password"})


@app.route('/verify_login_otp', methods=['POST'])
@limiter.limit("5 per minute")
def verify_login_otp():
    data = request.get_json()
    user_otp = data.get("otp", "").strip()

    if 'login_otp' in session and session['login_otp'] == user_otp:
        user_data = session.get('temp_login_user')
        if not user_data:
            return jsonify({"success": False, "message": "Session Expired. Please login again."})
        
        session["user_id"] = user_data['id']
        session["username"] = user_data['username']
        session.permanent = True

        session.pop('login_otp', None)
        session.pop('temp_login_user', None)

        return jsonify({"success": True, "message": "Login Successful", "username": user_data['username']})
    else:
        return jsonify({"success": False, "message": "Invalid OTP"})


@app.route('/forgot_password_request', methods=['POST'])
@limiter.limit("3 per minute")
def forgot_password_request():
    data = request.get_json()
    email = data.get("email", "").strip().lower()

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"success": False, "message": "No account found with this email"})

    # Generate a 4-digit OTP
    otp = random.randint(1000, 9999)
    print(f"Password reset OTP for {email}: {otp}")

    # Send OTP via Email
    try:
        msg = Message("Your SOS Password Reset OTP", recipients=[email])
        msg.html = get_otp_email_html(user.username, otp, "Password Reset")
        mail.send(msg)
    except Exception as e:
        print(f"❌ PASSWORD RESET EMAIL ERROR: {str(e)}")

    session['reset_email'] = email
    session['reset_otp'] = str(otp)
    
    # ensure it's not pre-verified
    session.pop('reset_email_verified', None)

    return jsonify({"success": True, "redirect": "/forgot_password_otp"})


@app.route('/verify_forgot_password_otp', methods=['POST'])
def verify_forgot_password_otp():
    data = request.get_json()
    user_otp = data.get("otp", "").strip()

    if 'reset_otp' in session and session['reset_otp'] == user_otp:
        session['reset_email_verified'] = True
        session.pop('reset_otp', None)
        return jsonify({"success": True, "redirect": "/reset_password_page"})
    else:
        return jsonify({"success": False, "message": "Invalid OTP"})


@app.route('/reset_password', methods=['POST'])
def handle_reset_password():
    if 'reset_email_verified' not in session or not session.get('reset_email'):
        return jsonify({"success": False, "message": "Unauthorized request"})

    data = request.get_json()
    new_password = data.get("new_password", "").strip()

    if len(new_password) < 6:
        return jsonify({"success": False, "message": "Password must be at least 6 characters"})

    email = session.get('reset_email')
    user = User.query.filter_by(email=email).first()
    
    if user:
        user.password = generate_password_hash(new_password, method='pbkdf2:sha256')
        db.session.commit()
        
        # Clean up session
        session.pop('reset_email', None)
        session.pop('reset_email_verified', None)
        
        return jsonify({"success": True, "message": "Password updated"})
    else:
        return jsonify({"success": False, "message": "User not found"})



@app.route('/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    if "user_id" not in session:
        return render_template("login.html")
    user = db.session.get(User, session["user_id"])
    
    if request.method == 'POST':
        new_name = request.form.get("username", "").strip()
        gender = request.form.get("gender", "").strip()
        blood_group = request.form.get("blood_group", "").strip()
        medical_conditions = request.form.get("medical_conditions", "").strip()
        emergency_address = request.form.get("emergency_address", "").strip()
        mobile = request.form.get("mobile", "").strip()
        dob = request.form.get("dob", "").strip()
        
        if new_name:
            user.username = new_name
            user.gender = gender if gender else "Not Specified"
            user.blood_group = blood_group if blood_group else "Unknown"
            user.medical_conditions = medical_conditions if medical_conditions else "None"
            user.emergency_address = emergency_address
            user.mobile = mobile
            user.dob = dob
            
            # Handle profile picture upload
            if 'profile_pic' in request.files:
                file = request.files['profile_pic']
                if file and file.filename != '':
                    allowed_ext = {'png', 'jpg', 'jpeg', 'gif'}
                    ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
                    
                    if ext in allowed_ext:
                        filename = f"user_{user.id}_{int(time.time())}.{ext}"
                        upload_path = os.path.join("static", "uploads", "profiles", filename)
                        
                        # Create directory if it doesn't exist
                        os.makedirs(os.path.dirname(upload_path), exist_ok=True)
                        
                        file.save(upload_path)
                        
                        # Optional: Remove old photo
                        if user.profile_pic and user.profile_pic != "default-avatar.png":
                            old_path = os.path.join("static", "uploads", "profiles", user.profile_pic)
                            if os.path.exists(old_path):
                                try: os.remove(old_path)
                                except: pass
                        
                        user.profile_pic = filename
            
            db.session.commit()
            session["username"] = new_name
            return render_template("edit_profile.html", user=user, success="Profile updated successfully!")
            
    return render_template("edit_profile.html", user=user)


@app.route('/change_password', methods=['GET', 'POST'])
def change_password():
    if "user_id" not in session:
        return render_template("login.html")
    user = db.session.get(User, session["user_id"])
    
    if request.method == 'POST':
        old_pass = request.form.get("old_password", "")
        new_pass = request.form.get("new_password", "")
        
        if check_password_hash(user.password, old_pass):
            user.password = generate_password_hash(new_pass, method='pbkdf2:sha256')
            db.session.commit()
            return render_template("change_password.html", success="Password changed successfully!")
        else:
            return render_template("change_password.html", error="Incorrect old password.")
            
    return render_template("change_password.html")


@app.route('/logout')
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out"})


# ---------------- CONTACT ---------------- #

@app.route('/add_contact', methods=['POST'])
def add_contact():
    if "user_id" not in session:
        return jsonify({"message": "Unauthorized"})

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    email = str(data.get("email", "")).strip()

    if not name or not phone or not email:
        return jsonify({"message": "All fields required"})

    if not phone.isdigit() or len(phone) != 10:
        return jsonify({"message": "Invalid phone number"})

    existing_contact = Contact.query.filter_by(phone=phone, user_id=session["user_id"]).first()
    if existing_contact:
        return jsonify({"message": "Contact number already exists"})

    contact = Contact(name=name, phone=phone, email=email, user_id=session["user_id"])
    db.session.add(contact)
    db.session.commit()

    return jsonify({"message": "Contact Added"})


# ✅ 🔥 ONLY CHANGE DONE HERE
@app.route('/get_contacts')
def contacts():
    if "user_id" not in session:
        return jsonify([])

    contacts = Contact.query.filter_by(user_id=session["user_id"]).all()

    result = []
    for c in contacts:
        result.append({
            "id": c.id,
            "name": c.name,
            "phone": c.phone,
            "email": c.email
        })

    return jsonify(result)

@app.route('/edit_contact/<int:id>', methods=['POST'])
def edit_contact(id):
    if "user_id" not in session:
        return jsonify({"message": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    new_name = str(data.get("name", "")).strip()
    new_phone = str(data.get("phone", "")).strip()
    new_email = str(data.get("email", "")).strip()

    if not new_name or not new_phone or not new_email:
        return jsonify({"message": "All fields required"}), 400

    if not new_phone.isdigit() or len(new_phone) != 10:
        return jsonify({"message": "Invalid phone number"}), 400

    contact = Contact.query.filter_by(id=id, user_id=session["user_id"]).first()
    if contact:
        contact.name = new_name
        contact.phone = new_phone
        contact.email = new_email
        db.session.commit()
        return jsonify({"message": "Contact Updated"})

    return jsonify({"message": "Not Found"}), 404


@app.route('/delete_contact/<int:id>', methods=['DELETE'])
def delete_contact(id):
    if "user_id" not in session:
        return jsonify({"message": "Unauthorized"})

    contact = Contact.query.filter_by(id=id, user_id=session["user_id"]).first()

    if contact:
        db.session.delete(contact)
        db.session.commit()
        return jsonify({"message": "Deleted"})

    return jsonify({"message": "Not Found"})

@app.route('/upload_evidence', methods=['POST'])
def upload_evidence():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    
    file_obj = request.files.get('video') or request.files.get('audio')
    session_id = secure_filename(request.form.get('session_id', 'legacy'))
    is_first = request.form.get('is_first') == 'true'
    extension = secure_filename(request.form.get('extension', 'webm'))

    if not file_obj:
        return jsonify({"success": False, "message": "No evidence file received"}), 400
    
    # Include user_id in filename for easy filtering in the gallery
    filename = f"evid_{session['user_id']}_{session_id}.{extension}"
    save_path = os.path.join("static", "evidence", filename)
    
    # Append the chunk to the file (Live Streaming logic)
    # If it's the first chunk, we use "wb" to create/overwrite. 
    # Subsequent chunks use "ab" to append.
    mode = "wb" if is_first else "ab"
    
    # Extra safety: if not is_first but file doesn't exist, use "wb"
    if not is_first and not os.path.exists(save_path):
        mode = "wb"

    with open(save_path, mode) as f:
        f.write(file_obj.read())
    
    # Send Email Broadcast ONLY on the first chunk
    if is_first:
        try:
            user = db.session.get(User, session['user_id'])
            contacts = Contact.query.filter_by(user_id=user.id).all()
            emails = [c.email for c in contacts if c.email]
            
            if emails:
                evidence_url = f"{request.host_url}static/evidence/{filename}"
                msg = Message("🚨 LIVE EVIDENCE RECORDING STARTED 🚨", recipients=emails)
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                msg.html = get_evidence_email_html(user, evidence_url, timestamp)
                
                # Run in background to avoid blocking the upload response
                threading.Thread(target=send_async_email, args=(app.app_context(), msg)).start()
                print(f"⏳ Live evidence alert queued for {len(emails)} contacts.")
        except Exception as e:
            print(f"❌ EVIDENCE BROADCAST ERROR: {str(e)}")
    
    return jsonify({"success": True, "filename": filename})


# ---------------- SOS FUNCTION ---------------- #

def send_sos_message(user_id, lat=None, lon=None, host_url=None, custom_message=None):
    API_KEY = os.getenv("FAST2SMS_API_KEY")
    # Improved check for placeholder or missing API key
    if not API_KEY or API_KEY == "your-fast2sms-api-key":
        print("⚠️ SMS ALERT SKIPPED: FAST2SMS_API_KEY is missing or is set to placeholder.")
        API_KEY = None

    user = db.session.get(User, user_id)
    if not user:
        return

    contacts = Contact.query.filter_by(user_id=user_id).all()
    numbers_list = [c.phone for c in contacts if c.phone]
    emails_list = [c.email for c in contacts if c.email]

    # Use custom message if provided, otherwise default
    message_text = custom_message if custom_message else "🚨 SOS ALERT! I need help!"
    
    if lat and lon:
        message_text += f"\n📍 Map: https://www.google.com/maps?q={lat},{lon}"
    
    if host_url:
        # Use secure tracking link with token
        message_text += f"\n🔴 LIVE TRACK: {host_url}track/{user_id}/{user.tracking_token}"

    if numbers_list and API_KEY:
        numbers = ",".join(numbers_list)
        payload = {
            "route": "v3",
            "message": message_text,
            "language": "english",
            "numbers": numbers
        }

        headers = {
            "authorization": API_KEY,
            "Content-Type": "application/json"
        }

        try:
            # Run in background
            threading.Thread(target=send_async_sms, args=(payload, headers)).start()
            print("⏳ SMS Alert queued in background...")
        except Exception as e:
            print("SMS Queue Error:", e)
    else:
        print("No contacts found for SMS or API_KEY missing.")

    # Email Broadcast
    if emails_list:
        try:
            user = db.session.get(User, user_id)
            if user:
                # Build detailed message with user info
                details_dict = {
                    "Name": user.username,
                    "Email": user.email,
                    "Phone": user.mobile or 'N/A',
                    "Gender": user.gender,
                    "DOB": user.dob or 'N/A',
                    "Blood Group": user.blood_group,
                    "Medical Condition": user.medical_conditions,
                    "Emergency Address": user.emergency_address
                }
                
                location_url = f"https://www.google.com/maps?q={lat},{lon}" if lat and lon else None
                tracking_url = f"{host_url}track/{user_id}/{user.tracking_token}" if host_url else None
                
                msg = Message("🚨 EMERGENCY SOS ALERT: I Need Help! 🚨", bcc=emails_list)
                msg.html = get_sos_email_html(user, message_text, details_dict, location_url, tracking_url)
                
                # Run in background
                threading.Thread(target=send_async_email, args=(app.app_context(), msg)).start()
                print(f"⏳ SOS alert queued for {len(emails_list)} contacts!")
        except Exception as e:
            print(f"❌ SOS CONTACTS EMAIL ERROR: {str(e)}")
    # --- VOLUNTEER BROADCAST ---
    if lat and lon:
        try:
            # Find all users within 500m (0.5km)
            volunteers = User.query.filter(User.is_volunteer == True, User.id != user_id).all()
            notified_count = 0
            
            for vol in volunteers:
                dist = calculate_distance(lat, lon, vol.last_lat, vol.last_lon)
                if dist <= 0.5: # 500 meters
                    # Emit alert to volunteer's room
                    socketio.emit('nearby_sos_alert', {
                        "victim_name": user.username,
                        "victim_lat": lat,
                        "victim_lon": lon,
                        "distance": round(dist * 1000, 0), # in meters
                        "victim_id": user_id,
                        "token": user.tracking_token
                    }, to=f"user_{vol.id}")
                    notified_count += 1
            
            if notified_count > 0:
                print(f"📡 Broadcasted SOS to {notified_count} nearby volunteers.")
        except Exception as e:
            print(f"❌ VOLUNTEER BROADCAST ERROR: {str(e)}")

    else:
        try:
            user = db.session.get(User, user_id)
            if user:
                details_dict = {
                    "Name": user.username,
                    "Email": user.email,
                    "Phone": user.mobile or 'N/A'
                }
                location_url = f"https://www.google.com/maps?q={lat},{lon}" if lat and lon else None
                
                msg = Message("🚨 EMERGENCY SOS ALERT 🚨", recipients=[user.email])
                msg.html = get_sos_email_html(user, message_text, details_dict, location_url)
                
                # Run in background
                threading.Thread(target=send_async_email, args=(app.app_context(), msg)).start()
                print(f"⏳ SOS alert queued for user's fallback email: {user.email}")
        except Exception as e:
            print(f"❌ SOS FALLBACK EMAIL ERROR: {str(e)}")


@app.route('/send_sos', methods=['POST'])
def send_sos():
    if "user_id" not in session:
        return jsonify({"message": "Unauthorized"})

    data = request.get_json(silent=True) or {}
    lat = data.get("latitude") or session.get("lat")
    lon = data.get("longitude") or session.get("lon")
    host_url = request.host_url

    send_sos_message(session["user_id"], lat, lon, host_url)
    return jsonify({"message": "SOS Sent"})


@app.route('/update_location', methods=['POST'])
def update_location():
    if "user_id" not in session:
        return jsonify({"message": "Unauthorized"}), 401
    
    data = request.get_json(silent=True) or {}
    lat = data.get("latitude")
    lon = data.get("longitude")
    session["lat"] = lat
    session["lon"] = lon

    # Persist to DB for background worker
    # Only persist to DB if location changed significantly (e.g. > 1 meter)
    # or if we don't have a previous location
    user = db.session.get(User, session["user_id"])
    if user:
        dist = calculate_distance(lat, lon, user.last_lat, user.last_lon)
        if dist > 0.001 or user.last_lat is None: # 0.001 km = 1 meter
            user.last_lat = lat
            user.last_lon = lon
            db.session.commit()
            # print(f"DEBUG: Location persisted to DB for User {user.id}")
    
    return jsonify({"message": "Location updated"})


@app.route('/api/chat', methods=['POST'])
def chat_ai():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"reply": "I'm here to help. Please tell me what's wrong."})

    lower_msg = message.lower()

    # 🚑 STEP 1: LOCAL EMERGENCY FALLBACK (Instant Response)
    emergency_responses = {
        "bleeding": "🩸 **BLEEDING:** Apply firm, direct pressure with a clean cloth. Elevate the wound. Call 112.",
        "accident": "🚗 **ACCIDENT:** Stay safe. Do not move injured unless necessary. Check breathing. Call 112.",
        "cpr": "🫀 **CPR:** Call 112. Push hard and fast in center of chest (100-120 bpm).",
        "burn": "🔥 **BURN:** Run cool water for 20 mins. Cover loosely with clean wrap. No ice.",
        "choking": "✋ **CHOKING:** Stand behind, wrap arms, perform 5 quick upward thrusts above navel.",
        "heart attack": "💓 **HEART ATTACK:** Call 112. Make them sit/lie down. Loosen tight clothing. Give Aspirin if NOT allergic.",
        "stroke": "🧠 **STROKE (FAST):** Face drooping? Arm weakness? Speech difficulty? Time to call 112!",
        "snake bite": "🐍 **SNAKE BITE:** Stay calm. Keep bite area below heart level. Do NOT suck venom. Call 112.",
        "shock": "⚡ **ELECTRIC SHOCK:** Turn off power source first! Use non-conductive object to move victim. Call 112.",
        "drowning": "🌊 **DROWNING:** Get them out of water safely. Check breathing. Start CPR if needed. Call 112.",
        "fire": "🚒 **FIRE:** Get out, stay out. Crawl low under smoke. Call 101/112. If clothes catch fire: Stop, Drop, Roll.",
        "robbery": "👤 **ROBBERY/THEFT:** Do not resist. Stay calm. Observe details. Call 100/112 immediately.",
        "theft": "👤 **ROBBERY/THEFT:** Do not resist. Stay calm. Observe details. Call 100/112 immediately.",
        "faint": "😵 **FAINTING:** Lay them on back, raise legs. Ensure fresh air. Call 112 if not awake in 1 min.",
        "seizure": "🌀 **SEIZURE:** Clear space. Protect head with something soft. Do NOT put anything in mouth. Call 112.",
        "panic": "🌬️ **PANIC ATTACK:** Breathe slowly. 4s inhale, 4s hold, 4s exhale. You are safe, this will pass.",
        "brake failure": "🚗 **BRAKE FAILURE:** 1. Pump brakes fast. 2. Shift to lower gear. 3. Use handbrake slowly. 4. Find safe place to rub against (bushes/railings).",
        "tire burst": "🛞 **TIRE BURST:** 1. Do NOT slam brakes. 2. Grip steering wheel firmly. 3. Let car slow down naturally. 4. Pull over to side safely.",
        "car fire": "🔥 **CAR FIRE:** 1. Stop & Turn off engine. 2. Get everyone out. 3. Move 100ft away. 4. Call 101/112.",
        "overheat": "🌡️ **ENGINE OVERHEAT:** 1. Pull over safely. 2. Turn off engine. 3. Wait 30 mins before opening hood.",
        "bike skid": "🏍️ **BIKE SKID:** 1. Stay calm. 2. Don't fight the slide. 3. Check for injuries before moving.",
        "locked in car": "🔒 **LOCKED IN CAR:** 1. Break side window corner with metal pins. 2. Cover face. 3. Exit immediately.",
        "earthquake": "🫨 **EARTHQUAKE:** 1. DROP, COVER, HOLD ON. 2. Stay away from glass/heavy furniture. 3. If outside, find open area.",
        "flood": "🌊 **FLOOD:** 1. Move to higher ground. 2. Do NOT walk/drive through flood water. 3. Turn off electricity.",
        "lightning": "⚡ **LIGHTNING:** 1. Seek shelter indoors immediately. 2. Stay away from tall objects/trees. 3. Do not use wired phones.",
        "gas leak": "⛽ **GAS LEAK:** 1. Open all windows. 2. Do NOT turn on/off any lights or electronics. 3. Turn off gas valve. 4. Exit & Call 101.",
        "dog bite": "🐕 **DOG BITE:** 1. Wash wound with soap/water for 15 mins. 2. Apply antibiotic cream. 3. See doctor for Rabies shot.",
        "bee sting": "🐝 **BEE STING:** 1. Scrape out stinger with a card. 2. Wash with soap. 3. Apply cold pack. 4. Watch for allergy.",
        "heatstroke": "☀️ **HEATSTROKE:** 1. Move to cool place. 2. Use cold water/ice packs on neck/armpits. 3. Fan them. 4. Call 112.",
        "sugar": "🍭 **DIABETIC SHOCK:** 1. If conscious, give sugar/juice/candy. 2. If unconscious, do NOT give food. 3. Call 112.",
        "asthma": "🌬️ **ASTHMA ATTACK:** 1. Help them sit upright. 2. Assist with inhaler (1 puff every 30-60s, up to 10). 3. Call 112 if no improvement.",
        "allergy": "🤧 **ALLERGY (ANAPHYLAXIS):** 1. Call 112 immediately. 2. Use EpiPen if available. 3. Lay them flat, raise legs.",
        "kidnap": "🏃 **STALKING/KIDNAP:** 1. Go to crowded place. 2. Shout for help. 3. Call 100/112. 4. Use SOS button to share live location.",
        "stalk": "🏃 **STALKING/KIDNAP:** 1. Go to crowded place. 2. Shout for help. 3. Call 100/112. 4. Use SOS button to share live location.",
        "domestic": "🏠 **DOMESTIC VIOLENCE:** 1. You are not alone. 2. Call 181 (Women Helpline) or 112. 3. Go to a safe room or neighbor.",
        "suicide": "🙏 **PLEASE STAY:** Aap akele nahi hain. Help lein: 9152987821 or 112. Life is precious.",
        "depress": "🙏 **TALK TO US:** Aapki life precious hai. Dost ya expert se baat karein. Main bhi sun raha hoon.",
    }
    
    casual_responses = {
        "kaise ho": "Main ekdum badiya hoon bhai! Aap batao, sab theek? Kuch help chahiye?",
        "oor batao": "Bas bhai, sab shanti hai. Aapki safety monitor kar raha hoon. Aap sunao, kya chal raha hai?",
        "kya kar rahe ho": "Aapki aur is area ki safety monitor kar raha hoon. Emergency ho toh turant batana!",
        "theek hoon": "Chalo ye sunkar khushi hui! Hamesha safe raho. 😇",
        "bore": "Arey bore mat ho bhai! Chalo thoda safety check karte hain. Kya aapne emergency contacts update kiye?",
        "good morning": "Good Morning bhai! Hope aapka din safe aur badiya jaye. ☀️",
        "good night": "Good Night! So jao, main yahan monitor kar raha hoon. Stay safe! 🌙",
        "namaste": "Namaste bhai! Kaise ho? Sab khairiyat?",
        "shukriya": "Arey bhai, shukriya ki koi baat nahi. Ye toh mera farz hai! Stay safe. 🙏",
        "thank you": "You're welcome! Hamesha aapki safety ke liye haazir hoon. 🛡️",
        "bye": "Alvida! Apna khayal rakhna aur hamesha alert rehna. 👋",
        "darr": "Bhai, ghabrao mat, main aapke saath hoon. 🛡️ Ek baar 'Guardian Timer' on kar lo aur 'Fake Call' feature check karo, aapko safer feel hoga. Sab theek ho jayega!",
        "akela": "Aap akele nahi ho bhai, ye system 24/7 aapko guard kar raha hai. 🛡️ Agar darr lag raha hai toh ghar waalo ko ek baar call kar lo ya mujhse baatein karte raho.",
        "scared": "Don't be scared! You are protected by the SOS System. 🛡️ Use the 'Fake Call' or 'Guardian' features to feel more secure. I'm monitoring everything.",
        "fear": "Fear is normal, but you are not alone. 🛡️ Stay in a well-lit area and keep your phone charged. I am watching over your safety.",
    }

    for key, advice in emergency_responses.items():
        if key in lower_msg:
            return jsonify({"reply": advice + "\n\n*(Note: Local Fallback Active)*"})
            
    for key, resp in casual_responses.items():
        if key in lower_msg:
            return jsonify({"reply": resp})

    # 🛑 STEP 2: Local handling for simple greetings
    greetings = ["hi", "hello", "hey", "namaste", "salam", "hola", "helo", "hii", "hiii", "hey there", "good morning", "good evening", "good afternoon"]
    if message.lower() in greetings:
        return jsonify({
            "reply": "Hello! Main aapki safety ke liye yahan hoon. Main ek emergency assistant hoon. "
                     "Agar aap kisi musibat mein hain ya aapko koi help chahiye, toh please mujhe batayein. "
                     "Main sirf emergency situations mein aapki madad karne ke liye banaya gaya hoon."
        })

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your-gemini-api-key":
        print("⚠️ GEMINI_API_KEY is missing or using placeholder.")
        return jsonify({"reply": "AI Assistant set up nahi hai. Please help ke liye local emergency number (112) call karein."})

    print(f"DEBUG: AI Chat Request from User {session.get('user_id')}: {message[:50]}...")

    try:
        # Full Auto-Connect with Dynamic Model Discovery
        client = genai.Client(api_key=api_key)
        
        system_prompt = (
            "You are a versatile and highly intelligent AI assistant, exactly like Google Gemini. "
            "Aapka kaam user ki har tarah se madad karna hai (GK, Coding, Creative, Personal). "
            "Jawab hamesha Hinglish (Hindi + English) mein dein. Be helpful and natural."
        )
        
        # Step 1: Updated model list for 2026 (Priority: Flash -> Lite -> Pro)
        models_to_try = [
            'gemini-flash-latest', 
            'gemini-2.5-flash', 
            'gemini-3-flash-preview',
            'gemini-2.0-flash',
            'gemini-pro-latest',
            'gemini-1.5-flash' # Fallback for older keys
        ]
        
        response = None
        last_error = ""
        
        for m_name in models_to_try:
            try:
                print(f"[Connecting] Gemini via: {m_name}...")
                response = client.models.generate_content(
                    model=m_name,
                    contents=message,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.7
                    )
                )
                if response and response.text:
                    print(f"[Success] {m_name}!")
                    break
            except Exception as e:
                last_error = str(e)
                print(f"[Failed] {m_name}: {last_error[:60]}...")
                # If it's a quota error, we stop and show it, as other models will likely fail too
                if "429" in last_error or "quota" in last_error:
                    break
                continue
        
        if not response:
            raise Exception(last_error)
        
        try:
            reply_text = response.text
        except (ValueError, AttributeError):
            reply_text = "Mujhe maaf karein, main is waqt aapke sawal ka jawab nahi de paa raha hoon safety restrictions ki wajah se. Kya aap kisi emergency mein hain? Please 112 par call karein."
            
        return jsonify({"reply": reply_text})
    except Exception as e:
        print("AI Error Details:", str(e))
        error_msg = str(e).lower()
        status_code = 500
        
        if "429" in error_msg or "quota" in error_msg:
            friendly_reply = "Bhai, AI server ka quota filhaal khatam ho gaya hai (API Quota Exceeded). Please thodi der baad try karein ya apni Gemini API key check karein."
            status_code = 429
        elif "404" in error_msg:
            friendly_reply = "AI model connect nahi ho pa raha hai (Model Not Found). Shayad API key purani hai ya model support nahi kar rahi. Please nayi API key use karein."
            status_code = 404
        else:
            friendly_reply = "AI core se connect karne mein thodi problem aa rahi hai. Tab tak aap local help (112) ya apne emergency contacts se baat karein."
            
        return jsonify({"reply": friendly_reply}), status_code


@app.route('/api/analyze_audio_danger', methods=['POST'])
@limiter.limit("10 per minute")
def analyze_audio_danger():
    """Analyzes a short audio snippet for emergency/danger using Gemini."""
    if "user_id" not in session:
        return jsonify({"danger": False, "message": "Unauthorized"}), 401
    
    file_obj = request.files.get('audio')
    if not file_obj:
        return jsonify({"danger": False, "message": "No audio received"}), 400

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"danger": False, "message": "AI not configured"})

    try:
        client = genai.Client(api_key=api_key)
        
        audio_bytes = file_obj.read()
        
        system_prompt = (
            "You are an emergency audio monitor. Listen to this 5-second clip from a user's SOS system. "
            "Detect screams, direct calls for help ('help', 'bachao', 'save me', 'police'), sounds of struggle, "
            "or an extremely distressed tone. "
            "Respond ONLY with a valid JSON object: "
            "{\"danger\": true/false, \"reason\": \"short reason\", \"confidence\": 0.0-1.0}"
        )
        
        print(f"[Audio Monitor] Analyzing audio for User {session.get('user_id')}...")

        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=[
                system_prompt,
                types.Part.from_bytes(data=audio_bytes, mime_type='audio/webm')
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json'
            )
        )
        
        try:
            # Attempt to parse the JSON response from Gemini
            import json
            result = json.loads(response.text)
            print(f"[Audio AI Response] User {session['user_id']}:", result)
            return jsonify(result)
        except (ValueError, AttributeError) as e:
            print("[Audio AI Parse Error]:", str(e), response.text)
            return jsonify({"danger": False, "message": "Error parsing AI response"})

    except Exception as e:
        print("[Audio AI Error]:", str(e))
        return jsonify({"danger": False, "message": str(e)})


@socketio.on('join')
def on_join(data):
    if "user_id" in session:
        room = f"user_{session['user_id']}"
        from flask_socketio import join_room
        join_room(room)
        print(f"User {session['user_id']} joined room {room}")

@socketio.on('join_tracking')
def on_join_tracking(data):
    target_uid = data.get('target_user_id')
    if target_uid:
        room = f"user_{target_uid}"
        from flask_socketio import join_room
        join_room(room)
        print(f"Tracker joined room {room}")
        
        # Send latest known location immediately if available
        if target_uid in LIVE_LOCATIONS:
            emit('location_updated', LIVE_LOCATIONS[target_uid])

@socketio.on('update_live_location')
def handle_live_location(data):
    if "user_id" in session:
        uid = session["user_id"]
        session["lat"] = data.get("lat")
        session["lon"] = data.get("lon")
        
        # Save to global cache so trackers can immediately see it when they join
        LIVE_LOCATIONS[uid] = data
        
        room = f"user_{uid}"
        emit('location_updated', data, to=room)

# ---------------- GUARDIAN TIMER API ---------------- #

@app.route('/api/guardian/start', methods=['POST'])
def start_guardian():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    
    data = request.get_json()
    try:
        minutes = int(data.get("minutes", 15))
    except ValueError:
        minutes = 15
        
    note = data.get("note", "Safety Check-in").strip() or "Safety Check-in"
    
    # Deactivate any existing active timers for this user
    SafetyTimer.query.filter_by(user_id=session["user_id"], status='active').update({"status": "completed"})
    
    expires_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(minutes=minutes)
    
    new_timer = SafetyTimer(
        user_id=session["user_id"],
        expires_at=expires_at,
        note=note,
        host_url=request.host_url,
        status='active'
    )
    db.session.add(new_timer)
    db.session.commit()
    
    return jsonify({
        "success": True, 
        "message": "Guardian Timer Started", 
        "expires_at": expires_at.isoformat() + "Z"
    })

@app.route('/api/guardian/stop', methods=['POST'])
def stop_guardian():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    
    SafetyTimer.query.filter_by(user_id=session["user_id"], status='active').update({"status": "completed"})
    db.session.commit()
    
    return jsonify({"success": True, "message": "Safety Check-in Recorded. You are safe!"})

@app.route('/api/guardian/extend', methods=['POST'])
def extend_guardian():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    
    data = request.get_json()
    try:
        minutes = int(data.get("minutes", 5))
    except ValueError:
        minutes = 5
    
    timer = SafetyTimer.query.filter_by(user_id=session["user_id"], status='active').first()
    if timer:
        timer.expires_at += datetime.timedelta(minutes=minutes)
        db.session.commit()
        return jsonify({
            "success": True, 
            "message": f"Timer extended by {minutes} mins", 
            "expires_at": timer.expires_at.isoformat() + "Z"
        })
    
    return jsonify({"success": False, "message": "No active timer found"})

@app.route('/api/guardian/status', methods=['GET'])
def guardian_status():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    
    timer = SafetyTimer.query.filter_by(user_id=session["user_id"], status='active').first()
    if timer:
        return jsonify({
            "success": True, 
            "active": True, 
            "expires_at": timer.expires_at.isoformat() + "Z",
            "note": timer.note
        })
    
    return jsonify({"success": True, "active": False})


@app.route('/api/guardian/cancel_sos/<int:timer_id>')
def cancel_guardian_sos(timer_id):
    timer = db.session.get(SafetyTimer, timer_id)
    if not timer or timer.status not in ['active', 'verification_sent']:
        return "<h3>Link expired or SOS already sent.</h3>", 400
    
    timer.status = 'completed'
    db.session.commit()
    
    return """
    <div style="text-align: center; font-family: sans-serif; padding: 50px;">
        <h1 style="color: #10b981;">Safety Confirmed!</h1>
        <p>Your SOS alert has been cancelled. Stay safe!</p>
        <a href="/" style="color: #3b82f6; text-decoration: none; font-weight: bold;">Return to Home</a>
    </div>
    """


# Background Worker for Guardian Timers
def monitor_safety_timers():
    # Adding a small sleep to let app startup fully
    time.sleep(5)
    while True:
        try:
            with app.app_context():
                now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
                # Find active timers that have expired
                expired_timers = SafetyTimer.query.filter(
                    SafetyTimer.status == 'active',
                    SafetyTimer.expires_at <= now
                ).all()
                
                for timer in expired_timers:
                    timer.status = 'verification_sent'
                    timer.verification_sent_at = now
                    db.session.commit()
                    
                    user = db.session.get(User, timer.user_id)
                    if user:
                        print(f"⌛ GRACE PERIOD: Timer expired for {user.username}. Sending verification email...")
                        try:
                            cancel_url = f"{timer.host_url}api/guardian/cancel_sos/{timer.id}"
                            msg = Message("URGENT: SOS Safety Check-in Required", recipients=[user.email])
                            msg.html = get_guardian_verification_email_html(user.username, cancel_url)
                            
                            # Already in a background thread, but we can still background the mail call 
                            # so the monitor loop doesn't stall if one email is slow.
                            threading.Thread(target=send_async_email, args=(app.app_context(), msg)).start()
                        except Exception as e:
                            print(f"❌ GUARDIAN VERIFICATION EMAIL ERROR: {str(e)}")

                # --- STAGE 2: FINAL EXPIRY (Send SOS after 1 min) ---
                grace_period_expired = SafetyTimer.query.filter(
                    SafetyTimer.status == 'verification_sent',
                    SafetyTimer.verification_sent_at <= now - datetime.timedelta(seconds=60)
                ).all()

                for timer in grace_period_expired:
                    timer.status = 'triggered'
                    db.session.commit()
                    
                    user = db.session.get(User, timer.user_id)
                    if user:
                        print(f"🚨 GUARDIAN ALERT TRIGGERED: Grace period ended for {user.username}")
                        
                        # Trigger video evidence capture via Socket.IO if user has the app open
                        socketio.emit('trigger_guardian_evidence', {}, to=f"user_{user.id}")
                        
                        alert_text = f"🚨 GUARDIAN SOS ALERT! 🚨\n\nI set a safety timer for '{timer.note}' which has EXPIRED. I haven't checked in even after the grace period."
                        send_sos_message(user.id, lat=user.last_lat, lon=user.last_lon, host_url=timer.host_url, custom_message=alert_text)
                        
        except Exception as e:
            print(f"Background Worker Error: {e}")
            
        time.sleep(10) # Check every 10 seconds for faster response

# Start the thread as daemon
threading.Thread(target=monitor_safety_timers, daemon=True).start()


# ---------------- TRACKING PAGE ---------------- #

@app.route('/track/<int:user_id>/<string:token>')
def track_user(user_id, token):
    user = db.session.get(User, user_id)
    if not user or user.tracking_token != token:
        return render_template('404.html'), 404
    
    return render_template("track.html", target_user_id=user_id, username=user.username)


# ---------------- MAIN ---------------- #

@app.errorhandler(404)
def not_found_error(error):
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({"success": False, "message": "Not Found"}), 404
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({"success": False, "message": "Internal Server Error"}), 500
    try:
        return render_template('500.html'), 500
    except Exception:
        return "Internal Server Error", 500

@app.errorhandler(Exception)
def handle_exception(e):
    from werkzeug.exceptions import HTTPException
    
    # Log the full traceback for debugging
    import traceback
    print("!!! SERVER ERROR !!!")
    traceback.print_exc()

    if isinstance(e, HTTPException):
        if request.is_json or request.path.startswith('/api/') or request.path.endswith('_user') or request.path.endswith('_req'):
            return jsonify({"success": False, "message": str(e.description)}), e.code
        if e.code == 404:
            return render_template('404.html'), 404
        try:
            return render_template('500.html', error=str(e)), e.code
        except Exception:
            return jsonify({"success": False, "message": "Internal Server Error"}), 500
    
    # Handle non-HTTP exceptions (generic 500)
    if request.is_json or request.path.startswith('/api/') or request.path.endswith('_user') or request.path.endswith('_req'):
        return jsonify({"success": False, "message": "Internal Server Error. Check server logs."}), 500
    
    try:
        return render_template('500.html', error=str(e)), 500
    except Exception:
        return "Internal Server Error", 500
    
@app.route('/evidence_gallery')
def evidence_gallery():
    if "user_id" not in session:
        return redirect(url_for('login'))
    
    uid = session["user_id"]
    evidence_dir = os.path.join("static", "evidence")
    os.makedirs(evidence_dir, exist_ok=True)
    
    files = os.listdir(evidence_dir)
    # Filter files that start with evid_{uid}_
    user_files = []
    allowed_extensions = {".webm", ".mp4", ".ogg", ".mov"}
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if f.startswith(f"evid_{uid}_") and ext in allowed_extensions:
            file_path = os.path.join(evidence_dir, f)
            stats = os.stat(file_path)
            created_at = datetime.datetime.fromtimestamp(stats.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
            user_files.append({
                "filename": f,
                "url": f"/static/evidence/{f}",
                "date": created_at,
                "size": round(stats.st_size / (1024 * 1024), 2) # in MB
            })
    
    # Sort by date descending
    user_files.sort(key=lambda x: x['date'], reverse=True)
    
    return render_template("evidence_gallery.html", files=user_files)


@app.route('/delete_evidence/<string:filename>', methods=['DELETE'])
def delete_evidence(filename):
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    
    # Security check: Ensure the file belongs to the user
    uid = session["user_id"]
    filename = secure_filename(filename)
    if not filename.startswith(f"evid_{uid}_"):
        return jsonify({"success": False, "message": "Forbidden"}), 403
    
    file_path = os.path.join("static", "evidence", filename)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            return jsonify({"success": True, "message": "Evidence deleted"})
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
    
    return jsonify({"success": False, "message": "File not found"}), 404


@app.route('/api/user_data')
def get_user_data():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    user = db.session.get(User, session["user_id"])
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404
    
    return jsonify({
        "success": True,
        "username": user.username,
        "email": user.email,
        "gender": user.gender,
        "blood_group": user.blood_group,
        "medical_conditions": user.medical_conditions,
        "emergency_address": user.emergency_address,
        "mobile": user.mobile,
        "dob": user.dob,
        "profile_pic": user.profile_pic,
        "is_volunteer": user.is_volunteer
    })

@app.route('/api/volunteer/status')
def volunteer_status():
    if "user_id" not in session:
        return jsonify({"success": False}), 401
    user = db.session.get(User, session["user_id"])
    return jsonify({
        "success": True, 
        "is_volunteer": user.is_volunteer
    })

@app.route('/api/volunteer/toggle', methods=['POST'])
def volunteer_toggle():
    if "user_id" not in session:
        return jsonify({"success": False}), 401
    user = db.session.get(User, session["user_id"])
    user.is_volunteer = not user.is_volunteer
    db.session.commit()
    return jsonify({
        "success": True, 
        "is_volunteer": user.is_volunteer,
        "message": "Status updated successfully"
    })

if __name__ == "__main__":
    with app.app_context():
        # Ensure 'instance' folder exists for SQLite
        os.makedirs(app.instance_path, exist_ok=True)
        
        db.create_all()
        # Ensure folders exist
        os.makedirs(os.path.join("static", "evidence"), exist_ok=True)
        os.makedirs(os.path.join("static", "uploads", "profiles"), exist_ok=True)
        print("[READY] System: Folders and Database initialized.")
        
        # Populate missing tracking tokens for existing users
        users_without_tokens = User.query.filter_by(tracking_token=None).all()
        if users_without_tokens:
            print(f"Populating tracking tokens for {len(users_without_tokens)} users...")
            for user in users_without_tokens:
                user.tracking_token = str(uuid.uuid4())
            db.session.commit()

    socketio.run(app, debug=True, port=5001, allow_unsafe_werkzeug=True)

