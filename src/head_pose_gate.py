import math
import time
import numpy as np

class HeadPoseGate:

    def __init__(
        self,
        calibration_frames=45,
        enter_angle=23,
        exit_angle=30,
        enter_delay=0.25,
        exit_delay=0.12
    ):

        self.calibration_frames = calibration_frames

        self.enter_angle = enter_angle
        self.exit_angle = exit_angle

        self.enter_delay = enter_delay
        self.exit_delay = exit_delay

        self.reset_calibration()

    # --------------------------------------------------
    # Calibration
    # --------------------------------------------------

    def reset_calibration(self):

        self.calibration_samples = []

        self.baseline = None

        self.smoothed_forward = None

        self.looking = False

        self.candidate_since = None

        self.last_deviation = None

    def calibrate_from_matrix(self, matrix):

        if matrix is None:
            return False

        try:
            forward = self.get_forward_vector(matrix)
        except (ValueError, TypeError):
            return False

        if forward is None:
            return False

        self.calibration_samples.clear()
        self.baseline = forward.copy()
        self.smoothed_forward = forward.copy()
        self.looking = False
        self.candidate_since = None
        self.last_deviation = 0.0

        return True

    @property
    def calibrated(self):

        return self.baseline is not None

    @property
    def calibration_progress(self):

        return min(
            len(self.calibration_samples),
            self.calibration_frames
        )

    # --------------------------------------------------
    # Vector processing
    # --------------------------------------------------

    def get_forward_vector(self, matrix):

        matrix = np.asarray(
            matrix,
            dtype=np.float64
        ).reshape(4, 4)

        # The third rotation column represents the
        # face's forward axis in camera coordinates.

        forward = matrix[:3, 2].copy()

        length = np.linalg.norm(forward)

        if length < 1e-6:

            return None

        return forward / length

    def calculate_angle(self, first, second):

        dot = np.dot(first, second)

        dot = np.clip(dot, -1.0, 1.0)

        return math.degrees(
            math.acos(dot)
        )

    # --------------------------------------------------
    # Main update
    # --------------------------------------------------

    def update(self, matrix):

        # No face detected: immediately disable gestures.

        if matrix is None:

            self.looking = False
            self.candidate_since = None
            self.last_deviation = None

            self.smoothed_forward = None

            return False

        try:

            forward = self.get_forward_vector(matrix)

        except (ValueError, TypeError):
            
            self.looking = False
            self.candidate_since = None

            return False

        if forward is None:

            self.looking = False
            self.candidate_since = None

            return False

        # --------------------------------------------------
        # Initial calibration
        # --------------------------------------------------

        if not self.calibrated:

            self.calibration_samples.append(
                forward
            )

            if (
                len(self.calibration_samples)
                >= self.calibration_frames
            ):

                average = np.mean(
                    self.calibration_samples,
                    axis=0
                )

                self.baseline = (
                    average / np.linalg.norm(average)
                )

                self.smoothed_forward = (
                    self.baseline.copy()
                )

                print(
                    "Head direction calibrated."
                )

            return False

        # --------------------------------------------------
        # Smooth head orientation
        # --------------------------------------------------

        alpha = 0.35

        if self.smoothed_forward is None:

            self.smoothed_forward = forward

        else:

            self.smoothed_forward = (
                alpha * forward +
                (1 - alpha) * self.smoothed_forward
            )

            self.smoothed_forward /= np.linalg.norm(
                self.smoothed_forward
            )

        # --------------------------------------------------
        # Calculate deviation from calibrated position
        # --------------------------------------------------

        angle = self.calculate_angle(
            self.baseline,
            self.smoothed_forward
        )

        self.last_deviation = angle

        now = time.monotonic()

        # --------------------------------------------------
        # Hysteresis and activation delay
        # --------------------------------------------------

        if self.looking:

            # Once active, allow a little more movement
            # before disabling interaction.

            if angle > self.exit_angle:

                if self.candidate_since is None:

                    self.candidate_since = now

                elif (
                    now - self.candidate_since
                    >= self.exit_delay
                ):

                    self.looking = False

                    self.candidate_since = None

            else:

                self.candidate_since = None

        else:

            # Activation requires returning closer
            # to the calibrated orientation.

            if angle < self.enter_angle:

                if self.candidate_since is None:

                    self.candidate_since = now

                elif (
                    now - self.candidate_since
                    >= self.enter_delay
                ):

                    self.looking = True

                    self.candidate_since = None

            else:

                self.candidate_since = None

        return self.looking