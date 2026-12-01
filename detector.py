import time
import threading
import requests
from gpiozero import MotionSensor, DigitalInputDevice

NTFY_URL = "https://ntfy.sh/iot_angus_test123"
PIR_PIN = 17    # Physical Pin 11 (GPIO 17)
SOUND_PIN = 27  # Physical Pin 13 (GPIO 27)

# Cooldowns (in seconds) so your ntfy feed doesn't get spammed
MOTION_COOLDOWN = 10.0
SOUND_COOLDOWN = 5.0

last_motion_time = 0.0
last_sound_time = 0.0

def _post_ntfy(title, message, priority, tags):
    try:
        headers = {
            "Title": title,
            "Priority": priority,
            "Tags": tags
        }
        r = requests.post(NTFY_URL, data=message.encode("utf-8"), headers=headers, timeout=5)
        if r.status_code == 200:
            print(f"[{time.strftime('%H:%M:%S')}] [NTFY SENT] {title}")
        else:
            print(f"[{time.strftime('%H:%M:%S')}] [NTFY WARN] HTTP {r.status_code}")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [NTFY ERROR] {e}")

def send_notification(title, message, priority="default", tags=""):
    # Dispatch HTTP POST in a background thread so GPIO callbacks never block
    threading.Thread(
        target=_post_ntfy,
        args=(title, message, priority, tags),
        daemon=True
    ).start()

def handle_motion():
    global last_motion_time
    now = time.monotonic()
    if now - last_motion_time >= MOTION_COOLDOWN:
        last_motion_time = now
        print(f"[{time.strftime('%H:%M:%S')}] MOTION: Detected! Sending alert...")
        send_notification(
            title="Motion Detected",
            message=f"PIR sensor triggered at {time.strftime('%I:%M:%S %p')}",
            priority="high",
            tags="walking,rotating_light"
        )

def handle_no_motion():
    print(f"[{time.strftime('%H:%M:%S')}] MOTION: Cleared (GPIO 17 -> LOW)")

def handle_sound():
    global last_sound_time
    now = time.monotonic()
    if now - last_sound_time >= SOUND_COOLDOWN:
        last_sound_time = now
        print(f"[{time.strftime('%H:%M:%S')}] SOUND: Snap/Noise Detected! Sending alert...")
        send_notification(
            title="Noise Detected",
            message=f"Loud sound triggered microphone at {time.strftime('%I:%M:%S %p')}",
            priority="default",
            tags="loud_sound"
        )

pir = MotionSensor(PIR_PIN)
sound = DigitalInputDevice(SOUND_PIN, pull_up=None, active_state=True)

print(f"Initial states -> PIR: {pir.value} | Sound D0: {sound.value}")
print("System Armed! Monitoring motion and sound... (Press Ctrl+C to stop)\n")

send_notification(
    title="Detector Armed",
    message="Raspberry Pi 2 Noise + Motion monitor is now active.",
    priority="low",
    tags="white_check_mark"
)

pir.when_motion = handle_motion
pir.when_no_motion = handle_no_motion
sound.when_activated = handle_sound

try:
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\nShutting down detector...")