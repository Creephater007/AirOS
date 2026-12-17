import sys
import time
import math
import json

from pathlib import Path

import cv2
import mediapipe as mp

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLabel,
    QMenu,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
)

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

CALIBRATION_PATH = (
    Path(__file__).resolve().parent
    / "head_calibration.json"
)

TRAY_ICON_PATH = (
    Path(__file__).resolve().parent.parent
    / "favicon.ico"
)


class AirOS:

    def __init__(self):

        self.show_video = False
        self.processing_enabled = True
        self.debug_window_open = False
        self.latest_face_matrix = None
        self.calibration_dialog = None
        self.calibration_preview = None
        self.calibration_button = None

        self.app = QApplication([sys.argv[0]])
        self.app.setQuitOnLastWindowClosed(False)

        self.tray_icon = QSystemTrayIcon(
            QIcon(str(TRAY_ICON_PATH)),
            self.app
        )
        self.tray_icon.setToolTip("AirOS")

        self.tray_menu = QMenu()

        self.processing_action = QAction(
            "Enable video processing",
            self.tray_menu
        )
        self.processing_action.setCheckable(True)
        self.processing_action.setChecked(True)
        self.processing_action.toggled.connect(
            self.set_processing_enabled
        )
        self.tray_menu.addAction(self.processing_action)

        self.debug_action = QAction(
            "Show camera feed (debug)",
            self.tray_menu
        )
        self.debug_action.setCheckable(True)
        self.debug_action.toggled.connect(
            self.set_debug_enabled
        )
        self.tray_menu.addAction(self.debug_action)

        calibrate_action = QAction(
            "Calibrate 0-degree head position",
            self.tray_menu
        )
        calibrate_action.triggered.connect(
            self.begin_head_calibration
        )
        self.tray_menu.addAction(calibrate_action)
        self.tray_menu.addSeparator()

        quit_action = QAction("Quit AirOS", self.tray_menu)
        quit_action.triggered.connect(self.app.quit)
        self.tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.show()

        # Components.

        self.menu = RadialMenu()
        self.actions = ComputerActions()

        self.recognizer = GestureRecognizer()

        self.head_pose_gate = HeadPoseGate()
        self.calibration_loaded = self.load_head_calibration()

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

        self.open_camera()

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

                if not self.calibration_loaded:
                    self.begin_head_calibration()

                return self.app.exec()

        finally:
        
            self.timer.stop()

            if self.camera is not None:
                self.camera.release()
                self.camera = None

            self.menu.close_menu()

            self.close_debug_window()
            self.tray_icon.hide()

            cv2.destroyAllWindows()

    def open_camera(self):

        camera = cv2.VideoCapture(0)

        if not camera.isOpened():
            camera.release()
            raise RuntimeError("Could not open webcam.")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)
        self.camera = camera

    def load_head_calibration(self):

        try:
            calibration = json.loads(
                CALIBRATION_PATH.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            return False

        return self.head_pose_gate.set_baseline(
            calibration.get("baseline")
            if isinstance(calibration, dict)
            else None
        )

    def save_head_calibration(self):

        try:
            CALIBRATION_PATH.write_text(
                json.dumps({"baseline": self.head_pose_gate.baseline.tolist()}),
                encoding="utf-8"
            )
        except OSError as error:
            self.tray_icon.showMessage("AirOS", str(error))

    def set_processing_enabled(self, enabled):

        if enabled == self.processing_enabled:
            return

        if not enabled:
            self.processing_enabled = False
            self.timer.stop()
            self.close_menu()
            self.close_debug_window()

            if self.calibration_dialog is not None:
                self.calibration_dialog.reject()

            if self.camera is not None:
                self.camera.release()
                self.camera = None

            print("Video processing disabled.")
            return

        try:
            self.open_camera()
        except RuntimeError as error:
            self.processing_action.setChecked(False)
            self.tray_icon.showMessage("AirOS", str(error))
            return

        self.processing_enabled = True
        self.timer.start()
        print("Video processing enabled.")

    def set_debug_enabled(self, enabled):

        self.show_video = enabled

        if not enabled:
            self.close_debug_window()

    def close_debug_window(self):

        if self.debug_window_open:
            cv2.destroyWindow("AirOS - Live Vision")
            self.debug_window_open = False

    def begin_head_calibration(self):

        if (
            self.calibration_dialog is not None
            and self.calibration_dialog.isVisible()
        ):
            self.calibration_dialog.raise_()
            self.calibration_dialog.activateWindow()
            return

        if not self.processing_enabled:
            self.processing_action.setChecked(True)

            if not self.processing_enabled:
                return

        self.calibration_dialog = QDialog()
        self.calibration_dialog.setWindowTitle(
            "Calibrate Head Position"
        )
        self.calibration_dialog.setWindowModality(
            Qt.WindowModality.ApplicationModal
        )

        layout = QVBoxLayout(self.calibration_dialog)

        self.calibration_preview = QLabel(
            "Waiting for camera frame..."
        )
        self.calibration_preview.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.calibration_preview.setMinimumSize(640, 360)
        layout.addWidget(self.calibration_preview)

        self.calibration_button = QPushButton(
            "Use this direction as 0 degrees"
        )
        self.calibration_button.setEnabled(
            self.latest_face_matrix is not None
        )
        self.calibration_button.clicked.connect(
            self.capture_head_calibration
        )
        layout.addWidget(self.calibration_button)

        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(
            self.calibration_dialog.reject
        )
        layout.addWidget(cancel_button)

        self.calibration_dialog.finished.connect(
            self.finish_head_calibration
        )
        self.calibration_dialog.show()

    def capture_head_calibration(self):

        if not self.head_pose_gate.calibrate_from_matrix(
            self.latest_face_matrix
        ):
            return

        self.save_head_calibration()
        self.close_menu()
        self.stabilizer.reset()
        self.last_stable_gesture = None
        print("Head direction set to 0 degrees.")
        self.calibration_dialog.accept()

    def finish_head_calibration(self, _result):

        self.calibration_dialog = None
        self.calibration_preview = None
        self.calibration_button = None

    def update_calibration_preview(self, frame, face_matrix):

        if self.calibration_button is not None:
            self.calibration_button.setEnabled(
                face_matrix is not None
            )

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )
        height, width, channels = rgb_frame.shape
        image = QImage(
            rgb_frame.data,
            width,
            height,
            channels * width,
            QImage.Format.Format_RGB888
        ).copy()
        pixmap = QPixmap.fromImage(image).scaled(
            self.calibration_preview.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.calibration_preview.setPixmap(pixmap)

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

        self.latest_face_matrix = face_matrix

        looking_at_screen = self.head_pose_gate.update(
            face_matrix
        )

        result = self.landmarker.detect_for_video(
            mp_image,
            timestamp
        )

        landmarks = None

        stable_gesture = "PAUSED"

        calibration_visible = (
            self.calibration_dialog is not None
            and self.calibration_dialog.isVisible()
        )

        if looking_at_screen and not calibration_visible:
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

        if calibration_visible:
            self.update_calibration_preview(frame, face_matrix)

        if self.show_video and not calibration_visible:

            if not self.head_pose_gate.calibrated:
                status = "CALIBRATION REQUIRED"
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

            cv2.imshow("AirOS - Live Vision", frame)
            self.debug_window_open = True

            key = cv2.waitKey(1) & 0xFF

            if key in (ord("q"), 27):
                self.app.quit()
            elif key == ord("c"):
                self.head_pose_gate.reset_calibration()
                self.close_menu()
                self.stabilizer.reset()
                self.last_stable_gesture = None
                print("Recalibrating. Look at your monitor.")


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
    application = AirOS()

    try:
        application.run()

    except KeyboardInterrupt:
        print("AirOS stopped.")

    except Exception as error:
        print(f"AirOS error: {error}")