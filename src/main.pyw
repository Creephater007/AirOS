import argparse
import sys
import time
import math

from pathlib import Path

import cv2
import mediapipe as mp

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from gesture_recognizer import (
    GestureRecognizer,
    GestureStabilizer
)

from radial_menu import RadialMenu, MENU_ITEMS
from computer_actions import ComputerActions
from head_pose_gate import HeadPoseGate


MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "hand_landmarker.task"
)

FACE_MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "face_landmarker.task"
)


class AirOS:

    def __init__(self, show_video=False):

        self.show_video = show_video

        self.app = QApplication([sys.argv[0]])
        self.app.setQuitOnLastWindowClosed(False)

        # Components.

        self.menu = RadialMenu()
        self.actions = ComputerActions()

        self.recognizer = GestureRecognizer()

        self.head_pose_gate = HeadPoseGate()

        self.stabilizer = GestureStabilizer(
            required_frames=4
        )

        # State.

        self.menu_open = False

        self.selected_index = None

        self.last_stable_gesture = None

        self.last_timestamp = -1

        # Camera.

        self.camera = None

        # Processing timer.

        self.timer = QTimer()

        self.timer.setInterval(15)

        self.timer.timeout.connect(
            self.process_frame
        )

    # --------------------------------------------------
    # Startup
    # --------------------------------------------------

    def run(self):

        if not MODEL_PATH.exists():

            raise FileNotFoundError(
                f"Model not found: {MODEL_PATH}"
            )

        if not FACE_MODEL_PATH.exists():

            raise FileNotFoundError(
                f"Face model not found: {FACE_MODEL_PATH}"
            )

        self.camera = cv2.VideoCapture(0)

        if not self.camera.isOpened():

            raise RuntimeError(
                "Could not open webcam."
            )

        self.camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            960
        )

        self.camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            540
        )

        options = mp.tasks.vision.HandLandmarkerOptions(

            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(MODEL_PATH)
            ),

            running_mode=(
                mp.tasks.vision.RunningMode.VIDEO
            ),

            num_hands=2,

            min_hand_detection_confidence=0.5,

            min_hand_presence_confidence=0.5,

            min_tracking_confidence=0.5
        )

        face_options = mp.tasks.vision.FaceLandmarkerOptions(

            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(FACE_MODEL_PATH)
            ),

            running_mode=mp.tasks.vision.RunningMode.VIDEO,

            num_faces=1,

            output_facial_transformation_matrixes=True
        )

        try:

            with (
                mp.tasks.vision.HandLandmarker.create_from_options(
                    options
                ) as hand_landmarker,

                mp.tasks.vision.FaceLandmarker.create_from_options(
                    face_options
                ) as face_landmarker
            ):

                self.landmarker = hand_landmarker

                self.face_landmarker = face_landmarker

                print(
                    "AirOS started. Look at your monitor "
                    "while head direction is calibrated."
                )

                self.timer.start()

                return self.app.exec()

        finally:
        
            self.timer.stop()

            self.camera.release()

            self.menu.close_menu()

            cv2.destroyAllWindows()

    # --------------------------------------------------
    # Main vision loop
    # --------------------------------------------------

    def process_frame(self):

        success, frame = self.camera.read()

        if not success:
            return

        frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        timestamp = max(
            int(time.monotonic() * 1000),
            self.last_timestamp + 1
        )

        self.last_timestamp = timestamp

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        face_result = self.face_landmarker.detect_for_video(
            mp_image,
            timestamp
        )

        face_matrix = None

        if face_result.facial_transformation_matrixes:
        
            face_matrix = (
                face_result.facial_transformation_matrixes[0]
            )

        looking_at_screen = self.head_pose_gate.update(
            face_matrix
        )

        result = self.landmarker.detect_for_video(
            mp_image,
            timestamp
        )

        landmarks = None

        stable_gesture = "PAUSED"

        if looking_at_screen:
            if result.hand_landmarks:

                # First detected hand controls the menu.

                landmarks = result.hand_landmarks[0]

                raw_gesture = self.recognizer.recognize(
                    landmarks
                )

            else:

                raw_gesture = "NO_HAND"

            stable_gesture = self.stabilizer.update(
                raw_gesture
            )

            # Optional live debug preview.

            if self.show_video:

                if not self.head_pose_gate.calibrated:

                    status = (
                        f"CALIBRATING: "
                        f"{self.head_pose_gate.calibration_progress}/"
                        f"{self.head_pose_gate.calibration_frames}"
                    )

                    status_color = (0, 255, 255)

                elif looking_at_screen:
                
                    status = "AIR OS ACTIVE"

                    status_color = (0, 255, 0)

                else:
                
                    status = "PAUSED - LOOK AT SCREEN"

                    status_color = (0, 0, 255)

                cv2.putText(
                    frame,
                    status,
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.75,
                    status_color,
                    2
                )

                if self.head_pose_gate.last_deviation is not None:
                
                    cv2.putText(
                        frame,
                        f"Head deviation: "
                        f"{self.head_pose_gate.last_deviation:.1f} degrees",
                        (20, 70),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (255, 255, 255),
                        2
                    )

                cv2.imshow(
                    "AirOS - Live Vision",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                if key in (ord("q"), 27):
                
                    self.app.quit()

                elif key == ord("c"):
                
                    self.head_pose_gate.reset_calibration()

                    self.close_menu()

                    self.stabilizer.reset()

                    self.last_stable_gesture = None

                    print(
                        "Recalibrating. Look at your monitor."
                    )

            self.handle_gesture(
                stable_gesture
            )

            # Update radial menu selection.

            if (
                self.menu_open
                and stable_gesture == "POINT"
                and landmarks is not None
            ):

                index = self.get_menu_direction(
                    landmarks
                )

                self.selected_index = index

                self.menu.set_selected(index)
        else:

            # Disable all interactions.

            if self.menu_open:
            
                self.close_menu()

            self.stabilizer.reset()

            self.last_stable_gesture = None


    # --------------------------------------------------
    # Gesture handling
    # --------------------------------------------------

    def handle_gesture(self, gesture):

        if gesture == self.last_stable_gesture:
            return

        previous = self.last_stable_gesture

        self.last_stable_gesture = gesture

        print(
            f"Gesture: {previous} -> {gesture}"
        )

        # Open menu.

        if not self.menu_open:

            if gesture == "OPEN_PALM":

                self.open_menu()

            return

        # Cancel menu.

        if gesture == "FIST":

            self.close_menu()

            print("Menu cancelled.")

            return

        # Execute selected action.

        if gesture == "PINCH":

            self.activate_selection()

    # --------------------------------------------------
    # Menu controls
    # --------------------------------------------------

    def open_menu(self):

        self.menu_open = True

        self.selected_index = None

        self.menu.open_menu()

        print("AirOS menu opened.")

    def close_menu(self):

        self.menu_open = False

        self.selected_index = None

        self.menu.close_menu()

    def activate_selection(self):

        if self.selected_index is None:

            print("No menu option selected.")

            return

        item = MENU_ITEMS[
            self.selected_index
        ]

        action = item["action"]

        print(
            f"Executing action: {action}"
        )

        # Hide the overlay before manipulating
        # the active application or desktop.

        self.close_menu()

        self.app.processEvents()

        success = self.actions.execute(
            action
        )

        if success:

            print(
                f"Action completed: {action}"
            )

        else:

            print(
                f"Action failed: {action}"
            )

    # --------------------------------------------------
    # Direction-based menu selection
    # --------------------------------------------------

    def get_menu_direction(self, landmarks):

        # Use the approximate palm center.

        palm_x = (
            landmarks[0].x +
            landmarks[9].x
        ) / 2

        palm_y = (
            landmarks[0].y +
            landmarks[9].y
        ) / 2

        # Relative to the center of the camera.

        dx = palm_x - 0.5
        dy = palm_y - 0.5

        distance = math.sqrt(
            dx * dx + dy * dy
        )

        # Dead zone in the middle.

        if distance < 0.12:

            return None

        angle = math.degrees(
            math.atan2(dy, dx)
        )

        # Convert direction into one of eight sectors.
        # Sector 0 starts at the top and proceeds clockwise.

        index = int(
            ((angle + 112.5) % 360) // 45
        )

        return index


# --------------------------------------------------
# Entry point
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="AirOS - Gesture Controlled Desktop"
    )

    parser.add_argument(
        "-v",
        "--visual",
        action="store_true",
        help="Show live webcam preview"
    )

    args = parser.parse_args()

    application = AirOS(
        show_video=args.visual
    )

    try:
        application.run()

    except KeyboardInterrupt:
        print("AirOS stopped.")

    except Exception as error:
        print(f"AirOS error: {error}")