/* ============================================
   SOS EMERGENCY SYSTEM - MASTER JS
   Refined for High Reliability & UX
   ============================================ */

/* --- 1. GLOBAL UTILITIES (Toasts, Themes) --- */
let mediaRecorder;
let audioChunks = [];
let socket;
let aiMonitorStream;

// Initialize Socket.IO connection if the library is loaded
if (typeof io !== 'undefined') {
    socket = io();
    socket.on('connect', () => {
        console.log("SOS System: Socket Connected");
        socket.emit('join', {}); // Joins user's own room for receiving alerts or sync
    });

    socket.on('nearby_sos_alert', (data) => {
        handleNearbySOS(data);
    });

    socket.on('trigger_guardian_evidence', () => {
        console.log("🚨 Guardian SOS Triggered: Capturing evidence...");
        startEvidenceCapture();
    });
}

// Enhanced Toast System
window.showToast = function(message, type = "info") {
    let container = document.getElementById("toast-container");
    if (!container) {
        container = document.createElement("div");
        container.id = "toast-container";
        // Inline styles for toast container to ensure it's always positioned right
        Object.assign(container.style, {
            position: 'fixed', bottom: '32px', right: '32px',
            display: 'flex', flexDirection: 'column', gap: '12px', zIndex: '9999'
        });
        document.body.appendChild(container);
    }
    
    const toast = document.createElement("div");
    const colors = {
        'success': '#10B981',
        'danger': '#D72638',
        'warning': '#F59E0B',
        'info': '#3B82F6'
    };
    
    Object.assign(toast.style, {
        background: 'var(--bg-card)',
        color: 'var(--txt-primary)',
        padding: '16px 24px',
        borderRadius: 'var(--radius-md)',
        boxShadow: 'var(--shadow-lg)',
        borderLeft: `4px solid ${colors[type] || colors.info}`,
        fontFamily: 'var(--font-body)',
        fontWeight: '600',
        fontSize: '0.9rem',
        animation: 'slideIn 0.3s ease-out forwards',
        opacity: '0',
        transform: 'translateX(20px)'
    });
    
    toast.innerHTML = message;
    container.appendChild(toast);
    
    // Style for the sliding animation if not in CSS
    if (!document.getElementById('toast-style')) {
        const style = document.createElement('style');
        style.id = 'toast-style';
        style.innerHTML = `
            @keyframes slideIn { to { opacity: 1; transform: translateX(0); } }
            @keyframes slideOut { to { opacity: 0; transform: translateX(20px); } }
        `;
        document.head.appendChild(style);
    }

    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease-in forwards';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
};

// Unified Theme Management
const themes = ['light', 'dark', 'ocean', 'forest', 'sunset'];
const themeIcons = { 'light': '☀️', 'dark': '🌙', 'ocean': '🌊', 'forest': '🌲', 'sunset': '🌅' };
let currentTheme = localStorage.getItem('theme') || 'light';
document.documentElement.setAttribute('data-theme', currentTheme);

document.addEventListener('DOMContentLoaded', () => {
    // 1. Theme Button setup
    const themeBtn = document.getElementById('themeToggle');
    if (themeBtn) {
        themeBtn.innerHTML = themeIcons[currentTheme];
        themeBtn.onclick = () => {
            let idx = themes.indexOf(currentTheme);
            currentTheme = themes[(idx + 1) % themes.length];
            document.documentElement.setAttribute('data-theme', currentTheme);
            localStorage.setItem('theme', currentTheme);
            themeBtn.innerHTML = themeIcons[currentTheme];
            initIcons();
        };
    }

    // 2. Dash & Loaders
    if (document.getElementById('sosBtn')) {
        setupDashboardLogic();
        loadContacts();
        loadUserProfile();
        checkGuardianStatus();
        checkVolunteerStatus();
    }
    
    // 3. SplashScreen logic
    const splash = document.getElementById('splashWrapper');
    if (splash) {
        let progress = 0;
        const bar = document.getElementById('loadingBarFill');
        const interval = setInterval(() => {
            progress += Math.random() * 20;
            if (progress >= 100) {
                progress = 100;
                clearInterval(interval);
                setTimeout(() => {
                    splash.style.opacity = '0';
                    setTimeout(() => { window.location.href = "/login"; }, 800);
                }, 500);
            }
            if (bar) bar.style.width = progress + "%";
        }, 300);
    }
    
    // Initial Icon transformation
    if (window.lucide) lucide.createIcons();
});

/* --- 2. AUTHENTICATION --- */
// Debounced Icon Init to prevent performance issues with rapid calls
let iconTimeout;
window.initIcons = function() {
    clearTimeout(iconTimeout);
    iconTimeout = setTimeout(() => {
        if (window.lucide) {
            console.log("SOS System: Lucide Icons Initialized");
            lucide.createIcons();
        }
    }, 100);
};

window.togglePass = function(id, btn) {
    const el = document.getElementById(id);
    if (!el) return;
    el.type = el.type === 'password' ? 'text' : 'password';
    btn.innerHTML = el.type === 'password' ? '<i data-lucide="eye"></i>' : '<i data-lucide="eye-off"></i>';
    initIcons();
};

window.handleLogin = (e) => {
    e.preventDefault();
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;

    fetch('/login_user', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
    })
    .then(r => {
        if (!r.ok) throw new Error("Server error. Please try again.");
        return r.json();
    })
    .then(data => {
        if (data.success) {
            if (data.redirect) {
                showToast(data.message, "success");
                setTimeout(() => window.location.href = data.redirect, 800);
            } else {
                showToast("Welcome back, " + data.username, "success");
                setTimeout(() => window.location.href = "/home", 800);
            }
        } else {
            showToast(data.message || "Invalid credentials", "danger");
        }
    })
    .catch(err => {
        console.error("Login Error:", err);
        showToast("Connection failed. Check your internet or server.", "danger");
    });
};

window.handleSignup = (e) => {
    e.preventDefault();
    const password = document.getElementById('password').value;
    const confirmPassword = document.getElementById('confirmPassword').value;

    if (password !== confirmPassword) {
        showToast("Passwords do not match!", "danger");
        return;
    }

    const data = {
        username: document.getElementById('username').value,
        email: document.getElementById('email').value,
        password: password,
        mobile: document.getElementById('mobile').value,
        gender: document.getElementById('gender').value,
        dob: document.getElementById('dob').value,
        blood_group: document.getElementById('bloodGroup').value,
        medical_conditions: document.getElementById('medicalConditions').value,
        emergency_address: document.getElementById('emergencyAddress').value
    };

    fetch('/signup_user', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
    .then(r => {
        if (!r.ok) throw new Error("Signup failed. Server error.");
        return r.json();
    })
    .then(data => {
        if (data.success) window.location.href = data.redirect;
        else showToast(data.message, "danger");
    })
    .catch(err => {
        console.error("Signup Error:", err);
        showToast("Internal Error. Please try again later.", "danger");
    });
};

window.toggleForgotFlow = (show) => {
    if (document.getElementById('loginForm')) document.getElementById('loginForm').style.display = show ? 'none' : 'block';
    if (document.getElementById('forgotForm')) document.getElementById('forgotForm').style.display = show ? 'block' : 'none';
};

window.handleForgotReq = (e) => {
    e.preventDefault();
    const email = document.getElementById('forgotEmail').value;
    fetch('/forgot_password_request', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email })
    })
    .then(r => {
        if (!r.ok) throw new Error("Request failed.");
        return r.json();
    })
    .then(data => {
        if (data.success) window.location.href = data.redirect;
        else showToast(data.message, "danger");
    })
    .catch(err => showToast("Error sending reset request", "danger"));
};

window.handleVerify = (e) => {
    e.preventDefault();
    const boxes = document.querySelectorAll('.otp-box');
    let otp = "";
    boxes.forEach(b => otp += b.value);

    const isReset = window.location.href.includes('forgot_password_otp');
    const isLogin = window.location.href.includes('otp_login');
    
    let endpoint = '/verify_otp';
    if (isReset) endpoint = '/verify_forgot_password_otp';
    if (isLogin) endpoint = '/verify_login_otp';

    fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ otp })
    })
    .then(r => {
        if (!r.ok) throw new Error("Verification failed.");
        return r.json();
    })
    .then(data => {
        if (data.success) {
            if (data.redirect) window.location.href = data.redirect;
            else if (isLogin) {
                showToast("Login Successful!", "success");
                setTimeout(() => window.location.href = "/home", 800);
            }
            else {
                showToast("Identity Verified!", "success");
                setTimeout(() => window.location.href = "/login", 1500);
            }
        } else showToast(data.message, "danger");
    })
    .catch(err => showToast("Verification Error", "danger"));
};

window.handleReset = (e) => {
    e.preventDefault();
    const pw = document.getElementById('password').value;
    const cp = document.getElementById('confirm_password').value;
    if (pw !== cp) { showToast("Passwords do not match", "danger"); return; }

    fetch('/reset_password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ new_password: pw })
    })
    .then(r => {
        if (!r.ok) throw new Error("Reset failed.");
        return r.json();
    })
    .then(data => {
        if (data.success) {
            showToast("Password Securely Updated", "success");
            setTimeout(() => window.location.href = "/login", 1500);
        } else showToast(data.message, "danger");
    })
    .catch(err => showToast("Error resetting password", "danger"));
};


/* --- 3. DASHBOARD & SOS --- */
let holdTimer = null;
let abortTimer = null;
let sContext = null;
let isSirenPlaying = false;

function setupDashboardLogic() {
    window.holdSOSStart = () => {
        const btn = document.getElementById('sosBtn');
        btn.classList.add('holding');
        let sec = 3;
        btn.querySelector('.sos-text').textContent = sec;
        holdTimer = setInterval(() => {
            sec--;
            if (sec > 0) btn.querySelector('.sos-text').textContent = sec;
            else { clearInterval(holdTimer); triggerSOS(); }
        }, 1000);
    };

    window.holdSOSCancel = () => {
        if (holdTimer) {
            clearInterval(holdTimer);
            holdTimer = null;
            const btn = document.getElementById('sosBtn');
            btn.classList.remove('holding');
            btn.querySelector('.sos-text').textContent = 'SOS';
        }
    };

    window.geolocate();
}

function triggerSOS(playSiren = false) {
    window.sosSirenFlag = playSiren;
    document.getElementById('sosModal').classList.add('active');
    initIcons(); // Refresh icons for the modal

    let countdown = 5;
    document.getElementById('sosCountdownNumber').textContent = countdown;
    abortTimer = setInterval(() => {
        countdown--;
        document.getElementById('sosCountdownNumber').textContent = countdown;
        if (countdown <= 0) { clearInterval(abortTimer); finalizeSOS(); }
    }, 1000);
}

function finalizeSOS() {
    document.getElementById('sosModal').classList.remove('active');
    showToast("SOS BROADCAST SENT!", "danger");
    fetch('/send_sos', { 
        method: 'POST', 
        headers: {'Content-Type': 'application/json'}, 
        body: JSON.stringify({ latitude: window.liveLat, longitude: window.liveLng }) 
    });
    if (window.sosSirenFlag && !isSirenPlaying) window.toggleSiren();
    startEvidenceCapture();
}

window.abortSOS = () => {
    clearInterval(abortTimer);
    document.getElementById('sosModal').classList.remove('active');
    
    document.getElementById('sosBtn').querySelector('.sos-text').textContent = 'SOS';
    showToast("Emergency Aborted", "info");
};

/* --- 4. MAPS & LOCATION --- */
window.liveLat = null;
window.liveLng = null;
let mapInstance, markerInstance;
let lastLocationUpdate = 0;

window.geolocate = () => {
    if (navigator.geolocation) {
        navigator.geolocation.watchPosition((pos) => {
            window.liveLat = pos.coords.latitude;
            window.liveLng = pos.coords.longitude;
            
            if (document.getElementById('mapCoordsText')) {
                document.getElementById('mapCoordsText').textContent = `${window.liveLat.toFixed(5)}, ${window.liveLng.toFixed(5)}`;
            }
            
            updateMap(window.liveLat, window.liveLng);
            
            // Real-time streaming if sync is enabled or SOS is active
            const now = Date.now();
            const syncActive = document.getElementById('syncToggle')?.checked;
            // Throttle to 3 seconds for Socket.IO updates to prevent lag
            if (socket && (syncActive || document.getElementById('sosModal')?.classList.contains('active'))) {
                if (now - lastLocationUpdate > 3000) {
                    socket.emit('update_live_location', { lat: window.liveLat, lon: window.liveLng });
                    lastLocationUpdate = now;
                }
            }
        }, (err) => {
            console.error("GPS Error:", err);
            if (err.code === 1) showToast("Location Access Denied", "warning");
            else showToast("GPS Signal Weak", "warning");
        }, { enableHighAccuracy: true });

        // Periodic update to server for background features (Guardian Timer SOS)
        setInterval(() => {
            if (window.liveLat && window.liveLng) {
                fetch('/update_location', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ latitude: window.liveLat, longitude: window.liveLng })
                }).catch(err => console.error("Location sync failed:", err));
            }
        }, 30000);
    }
};

function updateMap(lat, lng) {
    const el = document.getElementById('liveMap');
    if (!el) return;
    if (!mapInstance) {
        mapInstance = L.map('liveMap', { zoomControl: false }).setView([lat, lng], 15);
        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png').addTo(mapInstance);
        markerInstance = L.marker([lat, lng]).addTo(mapInstance);
    } else {
        mapInstance.setView([lat, lng], 15);
        markerInstance.setLatLng([lat, lng]);
    }
}

window.openMaps = (type = 'hospital') => {
    const q = type === 'police' ? 'police station' : 'hospital';
    window.open(`https://www.google.com/maps/search/${q}+near+me`);
};

window.openGMapsDirectly = () => {
    if (window.liveLat) window.open(`https://www.google.com/maps?q=${window.liveLat},${window.liveLng}`);
    else showToast("Locating...", "warning");
};

window.toggleLocationSync = () => {
    const isChecked = document.getElementById('syncToggle').checked;
    showToast(isChecked ? "Real-time Tracking Active" : "Tracking Paused", isChecked ? "success" : "warning");
};

let sirenTimeout = null;
let currentUrgency = 1.0;

window.toggleSiren = () => {
    const btn = document.getElementById('sirenToggle');
    if (isSirenPlaying) {
        if (sContext) { 
            sContext.close().catch(() => {}); 
            sContext = null; 
        }
        if (sirenTimeout) { clearTimeout(sirenTimeout); sirenTimeout = null; }
        isSirenPlaying = false;
        if (btn) btn.classList.remove('on');
    } else {
        sContext = new (window.AudioContext || window.webkitAudioContext)();
        const osc = sContext.createOscillator();
        const gain = sContext.createGain();
        
        osc.type = 'sawtooth';
        osc.connect(gain);
        gain.connect(sContext.destination);
        
        // Initial fade in
        gain.gain.setValueAtTime(0, sContext.currentTime);
        gain.gain.linearRampToValueAtTime(0.7, sContext.currentTime + 0.1);
        
        isSirenPlaying = true;
        currentUrgency = 1.0;
        
        const playCycle = () => {
            if (!isSirenPlaying || !sContext || sContext.state === 'closed') return;
            
            const now = sContext.currentTime;
            // Urgency factor: duration decreases from 1.6s down to 0.4s (yelp)
            const duration = Math.max(0.4, 1.6 / currentUrgency);
            const lowFreq = 450 + (currentUrgency * 10);
            const highFreq = 1100 + (currentUrgency * 20);
            
            osc.frequency.cancelScheduledValues(now);
            osc.frequency.setValueAtTime(osc.frequency.value, now);
            osc.frequency.linearRampToValueAtTime(highFreq, now + duration / 2);
            osc.frequency.linearRampToValueAtTime(lowFreq, now + duration);
            
            // Slowly increase urgency
            currentUrgency += 0.05;
            
            // Loop the cycle
            sirenTimeout = setTimeout(playCycle, duration * 1000);
        };
        
        osc.start();
        playCycle();
        
        if (btn) btn.classList.add('on');
        showToast("🚨 Police Siren Active - Increasing Urgency", "danger");
    }
};

let recognition;
let isVoiceActive = false;
window.toggleVoiceTrigger = () => {
    const btn = document.getElementById('voiceToggle');
    const status = document.getElementById('voiceStatus');
    const waveform = document.getElementById('waveform-container');
    if (isVoiceActive) {
        if (recognition) recognition.stop();
        isVoiceActive = false;
        btn.classList.remove('on');
        status.classList.remove('listening');
        status.innerHTML = '<i data-lucide="mic-off"></i> Voice SOS Off';
        if (waveform) waveform.style.display = 'none';
        stopAIMonitoring();
    } else {
        startVoiceRec();
        isVoiceActive = true;
        btn.classList.add('on');
        status.classList.add('listening');
        status.innerHTML = '<div class="voice-dot"></div> Listening...';
        if (waveform) waveform.style.display = 'flex';
        startAIMonitoring();
    }
    if (window.lucide) lucide.createIcons();
};

/* --- AI AUDIO DETECTION SYSTEM --- */
let audioCtx;
let analyser;
let streamSource;
let isAIMonitoring = false;

async function startAIMonitoring() {
    if (isAIMonitoring) return;
    try {
        aiMonitorStream = await navigator.mediaDevices.getUserMedia({ audio: true });
        isAIMonitoring = true;
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        analyser = audioCtx.createAnalyser();
        streamSource = audioCtx.createMediaStreamSource(aiMonitorStream);
        streamSource.connect(analyser);
        
        analyser.fftSize = 256;
        const bufferLength = analyser.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);
        
        let isCheckingAI = false;
        showToast("AI Audio Sentinel Active", "success");

        const bars = document.querySelectorAll('.waveform-bar');

        function checkAudio() {
            if (!isAIMonitoring) return;
            analyser.getByteFrequencyData(dataArray);
            
            // Update Waveform Visualizer
            if (bars.length > 0) {
                for (let i = 0; i < bars.length; i++) {
                    const val = dataArray[i * 4] || 0;
                    const height = Math.max(4, (val / 255) * 32);
                    bars[i].style.height = height + 'px';
                }
            }
            
            let sum = 0;
            let peakFrequency = 0;
            let maxVal = 0;
            
            for (let i = 0; i < bufferLength; i++) {
                sum += dataArray[i];
                if (dataArray[i] > maxVal) {
                    maxVal = dataArray[i];
                    peakFrequency = i;
                }
            }
            
            const average = sum / bufferLength;
            
            // SENSITIVITY THRESHOLDS (Increased for better detection):
            // Sudden Volume Spike (> 100) or High Frequency Peak (> 20)
            if (maxVal > 100 && peakFrequency > 20 && !isCheckingAI) {
                console.log("AI Sentinel: Potential distress peak detected. Verifying with Gemini AI...");
                verifyWithGemini();
            } else {
                requestAnimationFrame(checkAudio);
            }
        }

        async function verifyWithGemini() {
            isCheckingAI = true;
            showToast("⚠️ Signal detected. Verifying danger level with AI...", "warning");
            
            try {
                // Reuse existing stream for analysis
                const aiRecorder = new MediaRecorder(aiMonitorStream);
                const chunks = [];
                
                aiRecorder.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data); };
                aiRecorder.onstop = async () => {
                    const blob = new Blob(chunks, { type: 'audio/webm' });
                    // Do NOT stop tracks here as we want to keep monitoring
                    // aiRecorderStream.getTracks().forEach(t => t.stop()); 
                    
                    const formData = new FormData();
                    formData.append('audio', blob);
                    
                    fetch('/api/analyze_audio_danger', { method: 'POST', body: formData })
                    .then(r => r.json())
                    .then(data => {
                        console.log("Gemini AI Danger Response:", data);
                        if (data.danger && data.confidence > 0.6) {
                            showToast(`🚨 AI DANGER CONFIRMED: ${data.reason}`, "danger");
                            triggerSOS();
                            stopAIMonitoring();
                        } else if (data.danger) {
                             console.log("Danger detected but confidence low:", data);
                             isCheckingAI = false;
                             requestAnimationFrame(checkAudio);
                        } else {
                            showToast("AI: Situation appears safe. Resuming monitoring.", "info");
                            isCheckingAI = false;
                            requestAnimationFrame(checkAudio);
                        }
                    })
                    .catch(err => {
                        console.error("AI verify error:", err);
                        isCheckingAI = false;
                        requestAnimationFrame(checkAudio);
                    });
                };
                
                aiRecorder.start();
                setTimeout(() => { if(aiRecorder.state === 'recording') aiRecorder.stop(); }, 4000);
                
            } catch (err) {
                console.error("AI verify setup error:", err);
                isCheckingAI = false;
                requestAnimationFrame(checkAudio);
            }
        }
        
        checkAudio();
    } catch (err) {
        console.error("AI Mic Error:", err);
        showToast("AI Monitoring failed to start: " + err.message, "danger");
    }
}

window.testMicrophone = async () => {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        showToast("✅ Microphone access granted! Listening...", "success");
        stream.getTracks().forEach(t => t.stop());
        
        const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!Speech) {
            showToast("❌ Speech recognition not supported in this browser.", "danger");
        } else {
            showToast("✅ Speech recognition supported! Try speaking now.", "info");
        }
    } catch (err) {
        showToast("❌ Mic Error: " + err.message, "danger");
        console.error(err);
    }
};

function stopAIMonitoring() {
    isAIMonitoring = false;
    if (audioCtx) audioCtx.close();
    if (aiMonitorStream) {
        aiMonitorStream.getTracks().forEach(track => track.stop());
        aiMonitorStream = null;
    }
}

function startVoiceRec() {
    const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Speech) { 
        showToast("Voice triggers not supported in this browser", "warning"); 
        return; 
    }
    
    if (recognition) {
        try { recognition.stop(); } catch(e) {}
    }

    recognition = new Speech();
    recognition.continuous = true;
    recognition.interimResults = true; // Catch keywords faster
    // en-IN handles Indian accents and common Hindi words better
    recognition.lang = 'en-IN'; 
    
    recognition.onstart = () => {
        console.log("Voice SOS: Listening active...");
    };

    recognition.onresult = (e) => {
        let text = "";
        for (let i = e.resultIndex; i < e.results.length; ++i) {
            text += e.results[i][0].transcript;
        }
        text = text.toLowerCase();
        console.log("Speech detected:", text);
        
        const voiceTriggers = [
            "help", "save me", "bachao", "baccho", "bacho", "save", "emergency", "sos", 
            "raksha", "police", "madad", "help me", "please help", "alert", "danger",
            "bachaiye", "help karo", "bachao bachao", "police bulao", "musibat", "madat",
            "save my life", "i am in danger", "bachao mujhe"
        ];
        
        if (voiceTriggers.some(trigger => text.includes(trigger))) {
            console.log("🚨 Voice Trigger MATCHED:", text);
            showToast("Voice Trigger Detected!", "danger");
            triggerSOS(true);
            if (recognition) recognition.stop();
        }
    };

    recognition.onerror = (event) => {
        console.error("Voice Recognition Error:", event.error);
        if (event.error === 'not-allowed') {
            showToast("Mic Permission Denied! Please enable it in browser settings.", "danger");
        } else if (event.error === 'network') {
            showToast("Network error in voice recognition.", "warning");
        } else if (event.error === 'no-speech') {
            // This is common, just a timeout
            console.log("No speech detected for a while...");
        } else {
            showToast("Voice Error: " + event.error, "danger");
        }
        
        if (event.error !== 'no-speech') {
            isVoiceActive = false;
            document.getElementById('voiceToggle')?.classList.remove('on');
            document.getElementById('voiceStatus').innerHTML = '<i data-lucide="mic-off"></i> Voice SOS Off';
            if (window.lucide) lucide.createIcons();
        }
    };

    recognition.onend = () => { 
        if (isVoiceActive) {
            console.log("Voice SOS: Attempting restart...");
            setTimeout(() => {
                if (isVoiceActive) {
                    try { recognition.start(); } catch(e) { /* already started */ }
                }
            }, 500);
        }
    };

    try { recognition.start(); } catch (e) { console.error("Speech start error:", e); }
}

/* --- FAKE CALL SYSTEM --- */
let ringtoneInterval = null;
audioCtx = null;

function startRingtone() {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    
    const playTone = () => {
        if (!audioCtx) return;
        const osc1 = audioCtx.createOscillator();
        const osc2 = audioCtx.createOscillator();
        const gain = audioCtx.createGain();

        osc1.type = 'sine';
        osc2.type = 'sine';
        osc1.frequency.setValueAtTime(440, audioCtx.currentTime); 
        osc2.frequency.setValueAtTime(480, audioCtx.currentTime); 

        gain.gain.setValueAtTime(0, audioCtx.currentTime);
        gain.gain.linearRampToValueAtTime(0.5, audioCtx.currentTime + 0.1);
        gain.gain.linearRampToValueAtTime(0, audioCtx.currentTime + 2.0);

        osc1.connect(gain);
        osc2.connect(gain);
        gain.connect(audioCtx.destination);

        osc1.start();
        osc2.start();
        osc1.stop(audioCtx.currentTime + 2.0);
        osc2.stop(audioCtx.currentTime + 2.0);
    };

    playTone();
    ringtoneInterval = setInterval(playTone, 4000); // Ring for 2s every 4s
}

function stopRingtone() {
    if (ringtoneInterval) {
        clearInterval(ringtoneInterval);
        ringtoneInterval = null;
    }
    if (audioCtx) {
        audioCtx.close().then(() => audioCtx = null);
    }
}

window.scheduleFakeCall = () => {
    showToast("Fake call incoming in 5 seconds...", "info");
    // Resume audio context on user interaction to bypass autoplay policy
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();

    setTimeout(() => {
        document.getElementById('fakeCallOverlay').classList.add('active');
        startRingtone();
    }, 5000);
};

window.dismissFakeCall = () => {
    document.getElementById('fakeCallOverlay').classList.remove('active');
    stopRingtone();
};

/* --- 6. DATA & SECTIONS --- */
window.switchSection = (id) => {
    document.querySelectorAll('.page-section').forEach(s => s.classList.remove('active'));
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    
    const target = document.getElementById('section-' + id);
    if (target) {
        target.classList.add('active');
        document.querySelectorAll('.nav-link').forEach(btn => {
            if (btn.getAttribute('onclick')?.includes(`'${id}'`)) btn.classList.add('active');
        });
        document.getElementById('navLinks').classList.remove('active');
    }
};

window.loadUserProfile = () => {
    fetch('/api/user_data')
        .then(r => r.json())
        .then(d => {
            if (!d.success) return;
            const set = (id, val) => { if(document.getElementById(id)) document.getElementById(id).textContent = val; };
            set('welcomeName', d.username);
            set('profName', d.username);
            set('profEmail', d.email);
            set('profBlood', d.blood_group);
            set('profMedical', d.medical_conditions || 'None');
            set('profAddress', d.emergency_address || 'Not Updated');
            
            const profAvatar = document.getElementById('profAvatar');
            const profImg = document.getElementById('profImg');
            const heroProfilePic = document.getElementById('heroProfilePic');
            const heroImg = document.getElementById('heroImg');

            if (d.profile_pic && d.profile_pic !== 'default-avatar.png') {
                const imgUrl = `/static/uploads/profiles/${d.profile_pic}`;
                if (profImg) {
                    profImg.src = imgUrl;
                    profImg.style.display = 'block';
                    if (profAvatar) profAvatar.style.display = 'none';
                }
                if (heroProfilePic && heroImg) {
                    heroImg.src = imgUrl;
                    heroProfilePic.style.display = 'block';
                }
            } else {
                if (profAvatar) {
                    profAvatar.textContent = d.username[0].toUpperCase();
                    profAvatar.style.display = 'flex';
                }
                if (profImg) profImg.style.display = 'none';
                if (heroProfilePic) heroProfilePic.style.display = 'none';
            }
        });
};

window.loadContacts = () => {
    fetch('/get_contacts')
        .then(r => r.json())
        .then(data => {
            const wrap = document.getElementById('contactsListWrap');
            if (!wrap) return;
            if (data.length === 0) {
                wrap.innerHTML = '<div class="action-card" style="text-align:center; color:var(--txt-muted);">No contacts added yet.</div>';
                return;
            }
            wrap.innerHTML = data.map(c => `
                <div class="contact-item">
                    <div class="contact-info">
                        <strong>${c.name}</strong>
                        <span>${c.phone} | ${c.email}</span>
                    </div>
                    <button class="btn-delete" onclick="deleteContact(${c.id})"><i data-lucide="trash-2"></i></button>
                </div>
            `).join('');
            initIcons();
        });
};

window.handleAddContact = (e) => {
    e.preventDefault();
    const data = {
        name: document.getElementById('contactName').value,
        phone: document.getElementById('contactPhone').value,
        email: document.getElementById('contactEmail').value
    };
    fetch('/add_contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    }).then(r => r.json()).then(d => {
        showToast(d.message, d.message.includes('Added') ? "success" : "danger");
        if (d.message.includes('Added')) { e.target.reset(); loadContacts(); }
    });
};

window.deleteContact = (id) => {
    fetch(`/delete_contact/${id}`, { method: 'DELETE' }).then(() => {
        showToast("Contact Removed", "info");
        loadContacts();
    });
};

// AI Chatbot
window.toggleChatbot = () => { document.getElementById('chatbotContainer').classList.toggle('active'); };
window.handleChatKeyPress = (e) => { if (e.key === 'Enter') sendChatMessage(); };
window.sendChatMessage = () => {
    const input = document.getElementById('chatInput');
    const msg = input.value.trim();
    const triggerWords = ['help', 'sos', 'emergency', 'danger', 'attacked', 'accident', 'save me', 'bachao', 'raksha', 'help me'];
    const greetingWords = ['hi', 'hello', 'hey', 'namaste', 'asalam', 'ola', 'hlw', 'hlo', 'gm', 'gn', 'morning', 'evening'];
    
    if (!msg) return;
    appendChat('user', msg);
    input.value = '';

    const lowerMsg = msg.toLowerCase();

    // Check for emergency keywords
    if (triggerWords.some(word => lowerMsg.includes(word))) {
        appendChat('ai', "🚨 EMERGENCY KEYWORD DETECTED. TRIGGERING SOS SYSTEM...");
        triggerSOS();
    } 
    // Check for greetings locally to save quota and ensure response
    else if (greetingWords.some(word => lowerMsg === word || lowerMsg.startsWith(word + ' '))) {
        const responses = [
            "Hello! I am your SOS AI Assistant. How can I help you today?",
            "Namaste! Main aapka SOS Assistant hoon. Kya main aapki koi madad kar sakta hoon?",
            "Hey there! I'm here to support you. Is everything okay?",
            "Hi! If you are in any danger, please let me know or use the SOS button."
        ];
        const randomResp = responses[Math.floor(Math.random() * responses.length)];
        setTimeout(() => appendChat('ai', randomResp), 500);
    }
    else {
        fetch('/api/chat', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ message: msg })
        })
        .then(async r => {
            const data = await r.json();
            if (!r.ok) throw new Error(data.reply || "Server Error");
            return data;
        })
        .then(d => appendChat('ai', d.reply))
        .catch((err) => {
            console.error("Chat AI Error:", err);
            appendChat('ai', "Sorry, connection issue hai. " + (err.message || "Please check your internet or try again."));
        });
    }
};

/* --- 7. CHATBOT VOICE INTEGRATION --- */
let chatRecognition;
let isChatVoiceActive = false;

window.toggleChatVoice = () => {
    const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Speech) {
        showToast("Voice chat not supported in this browser", "warning");
        return;
    }

    const btn = document.getElementById('chatMicBtn');
    const indicator = document.getElementById('chatbotVoiceIndicator');
    const input = document.getElementById('chatInput');

    if (isChatVoiceActive) {
        if (chatRecognition) chatRecognition.stop();
        return;
    }

    isChatVoiceActive = true;
    btn.classList.add('mic-active');
    if (indicator) {
        indicator.style.display = 'block';
        indicator.classList.add('listening');
    }
    input.placeholder = "Listening...";

    chatRecognition = new Speech();
    chatRecognition.lang = 'en-IN';
    chatRecognition.interimResults = true;

    chatRecognition.onresult = (e) => {
        let text = "";
        for (let i = e.resultIndex; i < e.results.length; ++i) {
            text += e.results[i][0].transcript;
        }
        input.value = text;
    };

    chatRecognition.onerror = (err) => {
        console.error("Chat Voice Error:", err.error);
        stopChatVoice();
    };

    chatRecognition.onend = () => {
        if (isChatVoiceActive) {
            const finalMsg = input.value.trim();
            if (finalMsg) {
                sendChatMessage();
            }
            stopChatVoice();
        }
    };

    function stopChatVoice() {
        isChatVoiceActive = false;
        btn.classList.remove('mic-active');
        if (indicator) {
            indicator.style.display = 'none';
            indicator.classList.remove('listening');
        }
        input.placeholder = "Ask anything...";
        if (chatRecognition) chatRecognition.stop();
    }

    try { chatRecognition.start(); } catch(e) {}
};

function appendChat(role, text) {
    const wrap = document.getElementById('chatbotMessages');
    const div = document.createElement('div');
    div.className = `chat-msg ${role}`;
    div.textContent = text;
    wrap.appendChild(div);
    
    // Smooth scroll to bottom after DOM update
    setTimeout(() => {
        wrap.scrollTo({ top: wrap.scrollHeight, behavior: 'smooth' });
    }, 10);
}

window.showFirstAid = (type) => {
    const data = {
        cpr: "Push hard and fast: 100-120 compressions/min. Use weight to push 2 inches deep.",
        bleeding: "Apply direct pressure with clean cloth. Maintain pressure until help arrives.",
        burns: "Run cool (not cold) water for 20 mins. Cover loosely with sterile wrap."
    };
    openInfoModal("First Aid: " + type.toUpperCase(), data[type] || "Guidance loading...");
};

function openInfoModal(title, content) {
    document.getElementById('infoTitle').textContent = title;
    document.getElementById('infoBody').innerHTML = content;
    document.getElementById('infoModal').classList.add('active');
}
window.closeInfoModal = () => document.getElementById('infoModal').classList.remove('active');
window.toastDialing = (n) => showToast("Dialing " + n + "...", "info");
window.handleLogout = () => { 
    fetch('/logout').then(() => { 
        showToast("Session ended", "info"); 
        setTimeout(() => window.location.href='/login', 1000); 
    }); 
};
window.toggleMobileNav = () => document.getElementById('navLinks').classList.toggle('active');

async function startEvidenceCapture() {
    try {
        const sessionId = Date.now() + "_" + Math.random().toString(36).substr(2, 9);
        let isFirstChunkSent = false;

        // Find best supported MIME type
        const types = [
            'video/webm;codecs=vp8,opus',
            'video/webm',
            'video/mp4',
            'audio/webm;codecs=opus',
            'audio/webm'
        ];
        const supportedType = types.find(t => MediaRecorder.isTypeSupported(t)) || '';
        const extension = supportedType.includes('video/mp4') ? 'mp4' : 'webm';
        
        const constraints = { 
            video: supportedType.includes('video') ? { 
                width: { ideal: 640 }, 
                height: { ideal: 480 }, 
                frameRate: { ideal: 15 } 
            } : false, 
            audio: true 
        };
        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        
        mediaRecorder = new MediaRecorder(stream, supportedType ? { mimeType: supportedType } : {});
        
        mediaRecorder.ondataavailable = e => { 
            if (e.data.size > 0) {
                // Capture the current state of isFirstChunkSent and update it IMMEDIATELY
                const isFirst = !isFirstChunkSent;
                if (isFirst) isFirstChunkSent = true;

                const formData = new FormData();
                formData.append('video', e.data);
                formData.append('session_id', sessionId);
                formData.append('is_first', isFirst);
                formData.append('extension', extension);
                
                fetch('/upload_evidence', { method: 'POST', body: formData })
                .then(r => r.json())
                .then(d => {
                    if (isFirst && d.success) {
                        showToast("Live evidence stream started!", "success");
                    }
                })
                .catch(err => console.error("Upload failed:", err));
            }
        };

        mediaRecorder.onstop = () => {
            stream.getTracks().forEach(track => track.stop());
            showToast("Evidence capture completed.", "success");
        };
        
        // Start recording in 4-second slices for live streaming
        mediaRecorder.start(4000); 
        showToast("Initiating secure stream...", "info");
        
        // Total recording limit: 30 seconds (can be increased)
        setTimeout(() => { 
            if (mediaRecorder && mediaRecorder.state === 'recording') mediaRecorder.stop(); 
        }, 30000);
    } catch (e) {
        console.error("Evidence capture error:", e);
        showToast("Evidence capture failed: No permissions.", "danger");
    }
}


/* --- GUARDIAN TIMER SYSTEM --- */
let guardianInterval = null;

window.startGuardian = () => {
    const mins = document.getElementById('guardianMinutes').value;
    const note = document.getElementById('guardianNote').value;
    
    fetch('/api/guardian/start', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ minutes: mins, note: note })
    }).then(r => r.json()).then(data => {
        if (data.success) {
            showToast("Guardian Protection Started", "success");
            syncGuardianUI(data.expires_at, note);
        } else {
            showToast(data.message, "danger");
        }
    });
};

window.stopGuardian = () => {
    fetch('/api/guardian/stop', { method: 'POST' })
    .then(r => r.json()).then(data => {
        if (data.success) {
            showToast(data.message, "success");
            resetGuardianUI();
        }
    });
};

window.extendGuardian = () => {
    fetch('/api/guardian/extend', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ minutes: 5 })
    }).then(r => r.json()).then(data => {
        if (data.success) {
            showToast("Timer Extended (+5m)", "info");
            syncGuardianUI(data.expires_at);
        }
    });
};

function syncGuardianUI(expiresAtStr, note = null) {
    const config = document.getElementById('guardianConfig');
    const active = document.getElementById('guardianActive');
    const noteEl = document.getElementById('activeGuardianNote');
    
    if (!config || !active) return;
    
    config.style.display = 'none';
    active.style.display = 'block';
    
    if (note) noteEl.textContent = `"${note}"`;
    
    if (guardianInterval) clearInterval(guardianInterval);
    
    // Convert UTC string to local time for countdown
    const expiresAt = new Date(expiresAtStr).getTime();
    
    const updateCountdown = () => {
        const now = new Date().getTime();
        const diff = expiresAt - now;
        
        if (diff <= 0) {
            clearInterval(guardianInterval);
            document.getElementById('guardianCountdown').textContent = "00:00";
            showToast("Guardian Timer Expired!", "danger");
            resetGuardianUI();
            return;
        }
        
        const m = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
        const s = Math.floor((diff % (1000 * 60)) / 1000);
        
        const display = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
        document.getElementById('guardianCountdown').textContent = display;
    };
    
    updateCountdown();
    guardianInterval = setInterval(updateCountdown, 1000);
}

function resetGuardianUI() {
    if (guardianInterval) clearInterval(guardianInterval);
    const config = document.getElementById('guardianConfig');
    const active = document.getElementById('guardianActive');
    if (config) config.style.display = 'block';
    if (active) active.style.display = 'none';
}

function checkGuardianStatus() {
    if (!document.getElementById('guardianConfig')) return;
    fetch('/api/guardian/status')
    .then(r => r.json()).then(data => {
        if (data.success && data.active) {
            syncGuardianUI(data.expires_at, data.note);
        } else {
            resetGuardianUI();
        }
    });
}

/* --- VOLUNTEER NETWORK LOGIC --- */

window.toggleVolunteerMode = () => {
    fetch('/api/volunteer/toggle', { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                updateVolunteerUI(data.is_volunteer);
                showToast(data.is_volunteer ? "Volunteer Mode ON - Staying Alert!" : "Volunteer Mode OFF", data.is_volunteer ? "success" : "info");
            }
        });
};

function checkVolunteerStatus() {
    const toggle = document.getElementById('volunteerToggle');
    if (!toggle) return;
    
    fetch('/api/volunteer/status')
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                updateVolunteerUI(data.is_volunteer);
            }
        });
}

function updateVolunteerUI(isActive) {
    const toggle = document.getElementById('volunteerToggle');
    const statusText = document.getElementById('volStatusText');
    if (toggle) toggle.checked = isActive;
    if (statusText) {
        statusText.innerHTML = isActive 
            ? '<span style="color: var(--clr-green); font-weight: 700;"><i data-lucide="shield-check" class="icon-sm"></i> Active - Listening for SOS</span>'
            : 'Inactive - Not receiving nearby alerts';
        if (window.lucide) lucide.createIcons();
    }
}

let activeNearbyAlerts = [];

function handleNearbySOS(data) {
    console.log("🚨 RECEIVED NEARBY SOS:", data);
    
    // 1. Show the Overlay/Popup
    const overlay = document.getElementById('responderAlertOverlay');
    const text = document.getElementById('responderAlertText');
    const btn = document.getElementById('btnRespondConfirm');
    
    if (overlay && text && btn) {
        text.innerHTML = `<strong>${data.victim_name}</strong> is in distress within <strong>${data.distance}m</strong> of your location!`;
        btn.onclick = () => respondToSOS(data);
        overlay.style.display = 'block';
        
        // Play an aggressive alert sound
        const audio = new Audio('https://assets.mixkit.co/active_storage/sfx/2568/2568-preview.mp3');
        audio.play().catch(e => console.log("Audio autoplay blocked"));
    }
    
    // 2. Add to Dashboard list
    activeNearbyAlerts.push(data);
    renderNearbyAlerts();
}

window.dismissResponderAlert = () => {
    const overlay = document.getElementById('responderAlertOverlay');
    if (overlay) overlay.style.display = 'none';
};

function respondToSOS(data) {
    dismissResponderAlert();
    showToast("Opening location for navigation...", "success");
    
    // Open the tracking link
    const trackUrl = `/track/${data.victim_id}/${data.token}`;
    window.open(trackUrl, '_blank');
}

function renderNearbyAlerts() {
    const list = document.getElementById('volAlertsList');
    const empty = document.getElementById('noVolAlerts');
    if (!list || !empty) return;
    
    if (activeNearbyAlerts.length === 0) {
        list.style.display = 'none';
        empty.style.display = 'block';
        return;
    }
    
    list.style.display = 'flex';
    empty.style.display = 'none';
    list.innerHTML = '';
    
    activeNearbyAlerts.forEach(alert => {
        const card = document.createElement('div');
        card.className = 'alert-card';
        card.innerHTML = `
            <div class="alert-victim-info">
                <h4>${alert.victim_name}</h4>
                <p><i data-lucide="map-pin"></i> ${alert.distance} meters away</p>
            </div>
            <button class="btn-respond" onclick="respondToSOS(${JSON.stringify(alert).replace(/"/g, '&quot;')})">NAVIGATE</button>
        `;
        list.appendChild(card);
    });
    
    if (window.lucide) lucide.createIcons();
}
