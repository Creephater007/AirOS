import math

class GestureRecognizer:

    # MCP = knuckle, PIP = middle joint, TIP = fingertip.
    FINGERS = {
        "index": (5, 6, 8),
        "middle": (9, 10, 12),
        "ring": (13, 14, 16),
        "pinky": (17, 18, 20)
    }

    def distance(self, a, b):

        return math.sqrt(
            (a.x - b.x) ** 2 +
            (a.y - b.y) ** 2
        )

    def angle(self, a, b, c):

        # Calculate the angle at landmark b.

        ab = (a.x - b.x, a.y - b.y)
        cb = (c.x - b.x, c.y - b.y)

        dot = (
            ab[0] * cb[0] +
            ab[1] * cb[1]
        )

        magnitude_ab = math.sqrt(
            ab[0] ** 2 + ab[1] ** 2
        )

        magnitude_cb = math.sqrt(
            cb[0] ** 2 + cb[1] ** 2
        )

        if magnitude_ab == 0 or magnitude_cb == 0:
            return 0

        cosine = dot / (
            magnitude_ab * magnitude_cb
        )

        cosine = max(-1, min(1, cosine))

        return math.degrees(math.acos(cosine))

    def is_finger_extended(self, landmarks, finger):

        mcp, pip, tip = self.FINGERS[finger]

        angle = self.angle(
            landmarks[mcp],
            landmarks[pip],
            landmarks[tip]
        )

        return angle > 150

    def recognize(self, landmarks):

        extended = {
            finger: self.is_finger_extended(
                landmarks,
                finger
            )
            for finger in self.FINGERS
        }

        # --------------------------------------------------
        # Pinch detection
        # --------------------------------------------------

        thumb_tip = landmarks[4]
        index_tip = landmarks[8]

        thumb_index_distance = self.distance(
            thumb_tip,
            index_tip
        )

        palm_width = self.distance(
            landmarks[5],
            landmarks[17]
        )

        if (
            palm_width > 0
            and thumb_index_distance / palm_width < 0.28
        ):
            return "PINCH"

        # --------------------------------------------------
        # Gesture classification
        # --------------------------------------------------

        index = extended["index"]
        middle = extended["middle"]
        ring = extended["ring"]
        pinky = extended["pinky"]

        # Open hand.

        if index and middle and ring and pinky:
            return "OPEN_PALM"

        # Index finger only.

        if index and not middle and not ring and not pinky:
            return "POINT"

        # Index and middle fingers.

        if index and middle and not ring and not pinky:
            return "TWO_FINGERS"

        # All fingers curled.

        if not index and not middle and not ring and not pinky:
            return "FIST"

        return "UNKNOWN"


# --------------------------------------------------
# Gesture stabilization
# --------------------------------------------------

class GestureStabilizer:

    def __init__(self, required_frames=4):

        self.required_frames = required_frames

        self.candidate = None
        self.counter = 0

        self.stable_gesture = "NO GESTURE"

    def update(self, gesture):

        if gesture == self.candidate:

            self.counter += 1

        else:

            self.candidate = gesture
            self.counter = 1

        if self.counter >= self.required_frames:

            self.stable_gesture = gesture

        return self.stable_gesture

    def reset(self):
    
        self.candidate = None
    
        self.counter = 0
    
        self.stable_gesture = "NO GESTURE"