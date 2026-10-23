
import cv2
import mediapipe as mp
import numpy as np
import time
import pygame

from datetime import datetime
from database import add_session
stop_requested = False
sound_ready = False

# Settings
AWAY_TIME = 20
EAR_THRESHOLD = 0.21
CLOSED_TIME = 2.0

MODEL_PATH = "blaze_face_short_range.tflite"
SOUND_PATH = "olivia_parker-chime-alert-demo-309545.mp3"

LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]


# ---------------- ALARM ----------------

def prepare_sound():
    global sound_ready

    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(SOUND_PATH)
        sound_ready = True
    except Exception:
        sound_ready = False
        print("Sound alert is unavailable. The focus monitor will continue.")


def start_alarm():
    if sound_ready and not pygame.mixer.music.get_busy():
        pygame.mixer.music.play(-1)


def stop_alarm():
    if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
        pygame.mixer.music.stop()


# ---------------- EYE DETECTION ----------------

def distance(p1, p2):
    return np.linalg.norm(np.array(p1) - np.array(p2))


def calculate_ear(landmarks, eye_points, width, height):
    points = []

    for index in eye_points:
        landmark = landmarks[index]
        x = int(landmark.x * width)
        y = int(landmark.y * height)
        points.append((x, y))

    vertical_1 = distance(points[1], points[5])
    vertical_2 = distance(points[2], points[4])
    horizontal = distance(points[0], points[3])

    if horizontal == 0:
        return 0.0

    return (vertical_1 + vertical_2) / (2.0 * horizontal)


# ---------------- STUDY SESSION ----------------

def run_study_session(subject, session_duration, user_id=None):
    prepare_sound()

    BaseOptions = mp.tasks.BaseOptions
    FaceDetector = mp.tasks.vision.FaceDetector
    FaceDetectorOptions = mp.tasks.vision.FaceDetectorOptions
    RunningMode = mp.tasks.vision.RunningMode

    options = FaceDetectorOptions(
        base_options=BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=RunningMode.VIDEO,
        min_detection_confidence=0.5
    )

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Could not open webcam.")
        cap.release()
        return False

    start_time = datetime.now()
    target_seconds = session_duration * 60
    focus_seconds = 0.0

    missing_start = None
    closed_start = None
    previous_time = time.monotonic()
    video_timestamp = 0

    print(f"Starting {subject} study session.")
    print("Keep your face visible. Press Q to end the session.")

    try:
        with FaceDetector.create_from_options(options) as detector:
            with mp.solutions.face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            ) as face_mesh:

                while focus_seconds < target_seconds and not stop_requested:
                    ret, frame = cap.read()

                    if not ret:
                        print("Could not read webcam.")
                        break

                    frame = cv2.flip(frame, 1)
                    height, width, _ = frame.shape
                    rgb_frame = cv2.cvtColor(
                        frame, cv2.COLOR_BGR2RGB
                    )

                    current_time = time.monotonic()
                    frame_delta = current_time - previous_time
                    previous_time = current_time

                    mp_image = mp.Image(
                        image_format=mp.ImageFormat.SRGB,
                        data=rgb_frame
                    )

                    video_timestamp += max(
                        1, int(frame_delta * 1000)
                    )

                    results = detector.detect_for_video(
                        mp_image, video_timestamp
                    )

                    face_detected = bool(results.detections)
                    alarm_required = False
                    status = ""
                    color = (0, 255, 0)

                    if face_detected:
                        missing_start = None

                        eye_results = face_mesh.process(rgb_frame)

                        if eye_results.multi_face_landmarks:
                            landmarks = (
                                eye_results.multi_face_landmarks[0].landmark
                            )

                            left_ear = calculate_ear(
                                landmarks, LEFT_EYE, width, height
                            )
                            right_ear = calculate_ear(
                                landmarks, RIGHT_EYE, width, height
                            )
                            ear = (left_ear + right_ear) / 2.0

                            cv2.putText(
                                frame, f"EAR: {ear:.2f}",
                                (20, 80),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7, (0, 255, 0), 2
                            )

                            if ear < EAR_THRESHOLD:
                                if closed_start is None:
                                    closed_start = time.monotonic()

                                closed_time = (
                                    time.monotonic() - closed_start
                                )

                                if closed_time >= CLOSED_TIME:
                                    status = "Eyes closed - ALARM!"
                                    color = (0, 0, 255)
                                    alarm_required = True
                                else:
                                    status = "Checking eye closure"
                                    color = (0, 255, 255)
                            else:
                                closed_start = None
                                focus_seconds += frame_delta
                                status = "Face detected - Focus active"
                        else:
                            closed_start = None
                            status = "Face detected - checking eyes"

                    else:
                        # Pause focus-time accumulation immediately.
                        closed_start = None

                        if missing_start is None:
                            missing_start = time.monotonic()

                        missing_time = (
                            time.monotonic() - missing_start
                        )

                        status = "Face missing - TIMER PAUSED"
                        color = (0, 165, 255)

                        if missing_time >= AWAY_TIME:
                            status = "Away too long - ALARM!"
                            color = (0, 0, 255)
                            alarm_required = True

                    if alarm_required:
                        start_alarm()
                    else:
                        stop_alarm()

                    remaining_minutes = max(
                        0, target_seconds - focus_seconds
                    ) / 60

                    cv2.putText(
                        frame, status, (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65, color, 2
                    )

                    cv2.putText(
                        frame,
                        f"Focus: {focus_seconds / 60:.2f} min",
                        (20, 115),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65, (255, 255, 0), 2
                    )

                    cv2.putText(
                        frame,
                        f"Remaining: {remaining_minutes:.2f} min",
                        (20, 150),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.65, (255, 255, 0), 2
                    )

                    cv2.imshow(
                        "Focus Forge - Focus Monitor", frame
                    )

                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        print("Session ended manually.")
                        break

    finally:
        stop_alarm()
        cap.release()
        cv2.destroyAllWindows()

    end_time = datetime.now()
    total_duration = (
        end_time - start_time
    ).total_seconds() / 60

    actual_focus_minutes = focus_seconds / 60

    session_saved = add_session(
        subject,
        start_time.strftime("%Y-%m-%d %H:%M:%S"),
        end_time.strftime("%Y-%m-%d %H:%M:%S"),
        total_duration,
        actual_focus_minutes,
        user_id
    )

    print(f"Total elapsed time: {total_duration:.2f} minutes.")
    print(f"Face-present time: {actual_focus_minutes:.2f} minutes.")
    if session_saved:
        print("Session saved to database.")
    return session_saved


# ---------------- POMODORO TIMER ----------------

def run_pomodoro_session(subject, session_duration, break_duration, user_id, status):
    """Run a Pomodoro focus timer without opening the webcam."""
    global stop_requested

    start_time = datetime.now()
    focus_seconds = 0
    target_seconds = int(session_duration * 60)

    print("Starting a timer-only Pomodoro session.")

    while focus_seconds < target_seconds and not stop_requested:
        status["mode"] = "pomodoro"
        status["phase"] = "focus"
        status["remaining_seconds"] = target_seconds - focus_seconds
        status["message"] = "Pomodoro focus time is running."
        time.sleep(1)
        focus_seconds += 1

    focus_end_time = datetime.now()
    focus_minutes = focus_seconds / 60

    if focus_seconds == 0:
        status["remaining_seconds"] = 0
        return False

    session_saved = add_session(
        subject,
        start_time.strftime("%Y-%m-%d %H:%M:%S"),
        focus_end_time.strftime("%Y-%m-%d %H:%M:%S"),
        focus_minutes,
        focus_minutes,
        user_id
    )

    if not session_saved:
        return False

    if not stop_requested and focus_seconds >= target_seconds:
        break_seconds = int(break_duration * 60)

        while break_seconds > 0 and not stop_requested:
            status["mode"] = "pomodoro"
            status["phase"] = "break"
            status["remaining_seconds"] = break_seconds
            status["message"] = "Break time. Your focus session has been saved."
            time.sleep(1)
            break_seconds -= 1

    status["remaining_seconds"] = 0
    return True


# ---------------- NORMAL TIMER ----------------

def track_time(subject, duration_minutes):
    global stop_requested
    stop_requested = False
    run_study_session(subject, duration_minutes)


# ---------------- POMODORO ----------------

def pomodoro(subject, session_duration, break_duration):
    global stop_requested

    if session_duration < 30:
        print("Study session must be at least 30 minutes.")
        return

    if break_duration <= 0:
        print("Break duration must be greater than zero.")
        return

    while True:
        stop_requested = False
        run_study_session(subject, session_duration)

        ask = input("Would you like another study session? (y/n): ")

        if ask.lower() != "y":
            break

        print(f"Take a break for {break_duration} minutes.")
        time.sleep(break_duration * 60)
        print("Break completed.")


# ---------------- MAIN PROGRAM ----------------

if __name__ == "__main__":
    subject = input("Enter subject: ")
    choice = input("Choose 1 for normal timer or 2 for Pomodoro: ")

    try:
        if choice == "1":
            duration_minutes = float(
                input("Enter study duration in minutes: ")
            )

            if duration_minutes >= 30:
                track_time(subject, duration_minutes)
            else:
                print("Duration must be at least 30 minutes.")

        elif choice == "2":
            session_duration = float(
                input("Enter study duration in minutes: ")
            )
            break_duration = float(
                input("Enter break duration in minutes: ")
            )

            pomodoro(subject, session_duration, break_duration)

        else:
            print("Invalid choice.")

    except Exception:
        print("Please enter valid numeric durations.")

    finally:
        stop_alarm()
        pygame.mixer.quit()

            

    
