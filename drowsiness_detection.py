import cv2
import mediapipe as mp
import math
import time
from collections import deque
import serial

SERIAL_PORT = 'COM6'
SERIAL_BAUD_RATE = 9600

try:
    esp = serial.Serial(SERIAL_PORT, SERIAL_BAUD_RATE, timeout=0, write_timeout=0)
except serial.SerialException:
    esp = None

mp_face_mesh = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils

face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=False,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
)

CAMERA_BACKENDS = [
    ("DSHOW", cv2.CAP_DSHOW),
    ("MSMF", cv2.CAP_MSMF),
    ("ANY", cv2.CAP_ANY),
]
CAMERA_INDEX_ORDER = [1, 2, 3, 0, 4, 5]

def open_camera(camera_index, backend_name, backend):
    if camera_index == 1 and backend_name == "DSHOW":
        return None

    candidate = cv2.VideoCapture(camera_index, backend)
    if not candidate.isOpened():
        candidate.release()
        return None

    candidate.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    candidate.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    candidate.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # Give the camera a few reads to settle after device selection.
    for _ in range(30):
        ret, frame = candidate.read()
        if ret and frame is not None and frame.size > 0:
            height, width = frame.shape[:2]
            y1 = height // 4
            y2 = (height * 3) // 4
            x1 = width // 4
            x2 = (width * 3) // 4
            center_crop = frame[y1:y2, x1:x2]

            # Reject obviously invalid frames such as blank/flat gray outputs.
            if center_crop.size == 0 or center_crop.std() < 12:
                continue
            print(f"cam started on index {camera_index} using backend {backend_name}")
            return candidate

    candidate.release()
    return None

cap = None
selected_camera = None
for _ in range(5):
    for camera_index in CAMERA_INDEX_ORDER:
        for backend_name, backend in CAMERA_BACKENDS:
            candidate = open_camera(camera_index, backend_name, backend)
            if candidate is not None:
                cap = candidate
                selected_camera = (camera_index, backend_name)
                break
        if cap is not None:
            break
    if cap is not None:
        break
    time.sleep(1)

if cap is None:
    raise RuntimeError("Could not open any camera. Close other camera apps, reconnect the webcam, and try again.")

BASELINE_FRAMES = 45
EAR_DROP_RATIO = 0.72
MAR_RISE_RATIO = 1.65
EAR_THRESHOLD = 0.23
MAR_THRESHOLD = 0.75

EYE_FRAME_LIMIT = 10
YAWN_FRAME_LIMIT = 8
FATIGUE_FRAME_LIMIT = 2
FATIGUE_COOLDOWN_FRAMES = 150
LIP_GAP_THRESHOLD = 0.045

eye_frames = 0
yawn_frames = 0
fatigue_frames = 0
baseline_ear_values = []
baseline_mar_values = []
smoothed_ear_values = deque(maxlen=5)
smoothed_mar_values = deque(maxlen=5)
yawn_candidate_frames = 0
fatigue_cooldown = 0
fatigue_detected = False
fatigue_reason = "NONE"

cv2.namedWindow("Driver Monitoring", cv2.WINDOW_NORMAL)
last_sent_signal = None

def distance(p1, p2):
    return math.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

def send_signal(signal):
    global last_sent_signal
    if esp is None or not esp.is_open:
        return
    if signal == last_sent_signal:
        return
    try:
        esp.write(signal.encode())
        last_sent_signal = signal
    except (serial.SerialException, serial.SerialTimeoutException, OSError):
        pass

def safe_ratio(numerator, denominator):
    if denominator == 0:
        return 0
    return numerator / denominator

def eye_aspect_ratio(landmarks, indices):
    p1 = landmarks[indices[0]]
    p2 = landmarks[indices[1]]
    p3 = landmarks[indices[2]]
    p4 = landmarks[indices[3]]
    p5 = landmarks[indices[4]]
    p6 = landmarks[indices[5]]
    vertical_1 = distance(p2, p6)
    vertical_2 = distance(p3, p5)
    horizontal = distance(p1, p4)
    return safe_ratio(vertical_1 + vertical_2, 2 * horizontal)

def mouth_aspect_ratio(landmarks):
    vertical_1 = distance(landmarks[13], landmarks[14])
    vertical_2 = distance(landmarks[81], landmarks[178])
    vertical_3 = distance(landmarks[311], landmarks[402])
    horizontal = distance(landmarks[78], landmarks[308])
    return safe_ratio(vertical_1 + vertical_2 + vertical_3, 3 * horizontal)

def lip_gap_ratio(landmarks):
    inner_gap = distance(landmarks[13], landmarks[14])
    face_height = distance(landmarks[10], landmarks[152])
    return safe_ratio(inner_gap, face_height)

LEFT_EYE_INDICES = (33, 160, 158, 133, 153, 144)
RIGHT_EYE_INDICES = (362, 385, 387, 263, 373, 380)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    MAR = 0
    lip_gap = 0
    frame.flags.writeable = False
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb)
    frame.flags.writeable = True
    EAR = None
    ear_threshold_crossed = False
    mar_threshold_crossed = False
    if results.multi_face_landmarks:
        for face_landmarks in results.multi_face_landmarks:
            mp_drawing.draw_landmarks(
                frame,
                face_landmarks,
                mp_face_mesh.FACEMESH_CONTOURS
            )

        landmarks = face_landmarks.landmark

        left_EAR = eye_aspect_ratio(landmarks, LEFT_EYE_INDICES)
        right_EAR = eye_aspect_ratio(landmarks, RIGHT_EYE_INDICES)

        EAR = (left_EAR + right_EAR) / 2
        MAR = mouth_aspect_ratio(landmarks)
        lip_gap = lip_gap_ratio(landmarks)

        smoothed_ear_values.append(EAR)
        smoothed_mar_values.append(MAR)
        EAR = sum(smoothed_ear_values) / len(smoothed_ear_values)
        MAR = sum(smoothed_mar_values) / len(smoothed_mar_values)

        if len(baseline_ear_values) < BASELINE_FRAMES:
            baseline_ear_values.append(EAR)
            baseline_mar_values.append(MAR)
            EAR_THRESHOLD = min(EAR_THRESHOLD, sum(baseline_ear_values) / len(baseline_ear_values) * EAR_DROP_RATIO)
            MAR_THRESHOLD = max(MAR_THRESHOLD, sum(baseline_mar_values) / len(baseline_mar_values) * MAR_RISE_RATIO)
            cv2.putText(frame, f"Calibrating... {len(baseline_ear_values)}/{BASELINE_FRAMES}", (30, 130),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
        else:
            baseline_ear = sum(baseline_ear_values) / len(baseline_ear_values)
            baseline_mar = sum(baseline_mar_values) / len(baseline_mar_values)
            EAR_THRESHOLD = baseline_ear * EAR_DROP_RATIO
            MAR_THRESHOLD = baseline_mar * MAR_RISE_RATIO

        cv2.putText(frame, f"EAR: {EAR:.3f}", (30, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,0), 2)

        cv2.putText(frame, f"MAR: {MAR:.3f}", (30, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,0), 2)
        cv2.putText(frame, f"LIP GAP: {lip_gap:.3f}", (30, 130),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,220,180), 2)
        cv2.putText(frame, f"EAR TH (<): {EAR_THRESHOLD:.3f}", (30, 160),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200,255,200), 2)
        cv2.putText(frame, f"MAR TH (>): {MAR_THRESHOLD:.3f}", (30, 185),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200,255,200), 2)
        cv2.putText(frame, f"LIP TH (>): {LIP_GAP_THRESHOLD:.3f}", (30, 210),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200,255,200), 2)

        ear_threshold_crossed = len(baseline_ear_values) >= BASELINE_FRAMES and EAR < EAR_THRESHOLD
        mar_threshold_crossed = len(baseline_mar_values) >= BASELINE_FRAMES and MAR > MAR_THRESHOLD

        if ear_threshold_crossed:
            eye_frames += 1
        else:
            eye_frames = 0

        yawn_condition = (
            len(baseline_mar_values) >= BASELINE_FRAMES
            and mar_threshold_crossed
            and lip_gap > LIP_GAP_THRESHOLD
        )

        if yawn_condition:
            yawn_candidate_frames += 1
        else:
            yawn_candidate_frames = 0

        if yawn_candidate_frames > 2:
            yawn_frames += 1
        else:
            yawn_frames = 0
    else:
        eye_frames = 0
        yawn_frames = 0
        yawn_candidate_frames = 0
        smoothed_ear_values.clear()
        smoothed_mar_values.clear()

    is_eye_fatigue = eye_frames > EYE_FRAME_LIMIT
    is_yawning = yawn_frames > YAWN_FRAME_LIMIT
    both_conditions_active = ear_threshold_crossed and mar_threshold_crossed and lip_gap > LIP_GAP_THRESHOLD

    if fatigue_cooldown > 0:
        fatigue_cooldown -= 1

    if fatigue_cooldown == 0 and (is_eye_fatigue or is_yawning or both_conditions_active):
        fatigue_frames += 1
    else:
        fatigue_frames = 0

    if fatigue_cooldown == 0 and fatigue_frames > FATIGUE_FRAME_LIMIT:
        fatigue_detected = True
        fatigue_cooldown = FATIGUE_COOLDOWN_FRAMES
        fatigue_frames = 0
        if both_conditions_active:
            fatigue_reason = "EYE DROWSINESS + YAWNING"
        elif is_eye_fatigue or ear_threshold_crossed:
            fatigue_reason = "EYE DROWSINESS"
        elif is_yawning or (mar_threshold_crossed and lip_gap > LIP_GAP_THRESHOLD):
            fatigue_reason = "YAWNING"
        else:
            fatigue_reason = "NONE"
        eye_frames = 0
        yawn_frames = 0
        yawn_candidate_frames = 0
    elif fatigue_cooldown == 0:
        fatigue_detected = False
        fatigue_reason = "NONE"

    #esp.write(b'0')
    status_text = "NORMAL"
    status_color = (0, 255, 0)
    if fatigue_detected or fatigue_cooldown > 0:
        status_text = "FATIGUE DETECTED"
        status_color = (0, 0, 255)
    elif both_conditions_active:
        status_text = "FATIGUE DETECTED"
        status_color = (0, 0, 255)
    elif is_yawning:
        status_text = "FATIGUE DETECTED"
        status_color = (0, 0, 255)
    elif is_eye_fatigue:
        status_text = "FATIGUE DETECTED"
        status_color = (0, 0, 255)

    cv2.putText(frame,"Driver Monitoring",(30,40),cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
    if fatigue_detected or fatigue_cooldown > 0:
        reason_text = f"Reason: {fatigue_reason}"
        reason_color = (0, 255, 255)
    elif both_conditions_active:
        reason_text = "Reason: EYE DROWSINESS + YAWNING"
        reason_color = (0, 165, 255)
    elif is_yawning:
        reason_text = "Reason: YAWNING"
        reason_color = (0, 165, 255)
    elif is_eye_fatigue:
        reason_text = "Reason: EYE DROWSINESS"
        reason_color = (0, 0, 255)
    else:
        reason_text = "Reason: NONE"
        reason_color = (255, 255, 255)

    cv2.putText(frame, reason_text, (30, 245),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, reason_color, 2)
    cv2.putText(frame, f"Status: {status_text}", (30, 295),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, status_color, 3)
    if fatigue_cooldown > 0:
        cooldown_seconds = fatigue_cooldown / 30
        cv2.putText(frame, f"Next detection in: {cooldown_seconds:.1f}s", (30, 335),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

    if status_text == "FATIGUE DETECTED":
        send_signal('1')
    else:
        send_signal('0')

    cv2.imshow("Driver Monitoring", frame)
    key = cv2.waitKey(1)
    if key == 27 or key == ord('q') or key == ord('Q'):
        break

send_signal('0')
cap.release()
cv2.destroyAllWindows()
if esp is not None and esp.is_open:
    esp.close()
