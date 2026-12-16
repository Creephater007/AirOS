from operator import index
import cv2
import mediapipe as mp
import time
from pathlib import Path

from gesture_recognizer import (
    GestureRecognizer,
    GestureStabilizer
)

# --------------------------------------------------
# Configuration
# --------------------------------------------------

MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "hand_landmarker.task"
)

CAMERA_ID = 0

MAX_HANDS = 2

# Hand landmark connections.
# Each hand contains 21 landmarks, numbered 0-20.

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]


# --------------------------------------------------
# Drawing
# --------------------------------------------------

def draw_hand(frame, landmarks, label):

    height, width = frame.shape[:2]

    points = []

    for landmark in landmarks:

        x = int(landmark.x * width)
        y = int(landmark.y * height)

        points.append((x, y))

    # Draw connections between landmarks.

    for start, end in HAND_CONNECTIONS:

        cv2.line(
            frame,
            points[start],
            points[end],
            (0, 255, 0),
            2
        )

    # Draw individual landmarks.

    for point in points:

        cv2.circle(
            frame,
            point,
            5,
            (255, 255, 255),
            -1
        )

    # Display hand information.

    wrist_x, wrist_y = points[0]

    cv2.putText(
        frame,
        label,
        (wrist_x + 10, wrist_y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2
    )


# --------------------------------------------------
# Main application
# --------------------------------------------------

def main():

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}"
        )

    camera = cv2.VideoCapture(CAMERA_ID)

    if not camera.isOpened():

        raise RuntimeError(
            "Could not open webcam."
        )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)

    options = mp.tasks.vision.HandLandmarkerOptions(

        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(MODEL_PATH)
        ),

        running_mode=mp.tasks.vision.RunningMode.VIDEO,

        num_hands=MAX_HANDS,

        min_hand_detection_confidence=0.5,

        min_hand_presence_confidence=0.5,

        min_tracking_confidence=0.5
    )

    last_timestamp = -1

    recognizer = GestureRecognizer()

    stabilizers = {
        "Left": GestureStabilizer(required_frames=4),
        "Right": GestureStabilizer(required_frames=4)
    }

    try:

        with mp.tasks.vision.HandLandmarker.create_from_options(
            options
        ) as landmarker:

            while True:

                success, frame = camera.read()

                if not success:
                    print("Could not read camera frame.")
                    break

                # Mirror the camera image.

                frame = cv2.flip(frame, 1)

                # Convert BGR to RGB.

                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                # MediaPipe requires monotonically increasing
                # timestamps for video processing.

                timestamp = max(
                    int(time.monotonic() * 1000),
                    last_timestamp + 1
                )

                last_timestamp = timestamp

                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb_frame
                )

                # Detect hands.

                result = landmarker.detect_for_video(
                    mp_image,
                    timestamp
                )

                # Draw each detected hand.

                hand_count = len(result.hand_landmarks)

                for index, landmarks in enumerate(
                    result.hand_landmarks
                ):

                    hand_name = "Unknown"

                    if (
                        index < len(result.handedness)
                        and result.handedness[index]
                    ):

                        hand_name = (
                            result.handedness[index][0].category_name
                        )

                        # Correct handedness because our input image is mirrored.

                        if hand_name == "Left":
                            hand_name = "Right"

                        elif hand_name == "Right":
                            hand_name = "Left"

                    raw_gesture = recognizer.recognize(landmarks)

                    stable_gesture = stabilizers[hand_name].update(
                        raw_gesture
                    )
                    
                    draw_hand(
                        frame,
                        landmarks,
                        f"{hand_name} | {stable_gesture}"
                    )

                # Display information.

                cv2.putText(
                    frame,
                    f"Hands detected: {hand_count}",
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    "Press Q or ESC to exit",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    1
                )

                cv2.imshow(
                    "AirOS - Vision Engine",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q") or key == 27:
                    break

    finally:

        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
