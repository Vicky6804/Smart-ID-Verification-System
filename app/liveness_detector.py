import cv2
import numpy as np


class LivenessDetector:
    def __init__(self, moire_threshold: float = 8.5, texture_min: float = 12.0):
        self.moire_threshold = moire_threshold
        self.texture_min = texture_min

    def check_screen_moire(self, gray_face: np.ndarray) -> tuple[bool, float]:
        """
        Uses 2D Fast Fourier Transform (FFT) to detect high-frequency grid 
        artifacts (Moiré patterns) typical of phone/laptop screen replays.
        """
        # Resize to standard power-of-two dimension for FFT
        f_img = cv2.resize(gray_face, (128, 128))
        f = np.fft.fft2(f_img)
        fshift = np.fft.fftshift(f)
        magnitude_spectrum = 20 * np.log(np.abs(fshift) + 1e-7)

        # Mask out low frequencies (center DC component)
        rows, cols = f_img.shape
        crow, ccol = rows // 2, cols // 2
        r = 15
        magnitude_spectrum[crow - r:crow + r, ccol - r:ccol + r] = 0

        # Calculate high-frequency energy ratio
        high_freq_mean = float(np.mean(magnitude_spectrum))
        is_screen = bool(high_freq_mean > self.moire_threshold)

        return is_screen, round(high_freq_mean, 2)

    def check_print_texture(self, bgr_face: np.ndarray) -> tuple[bool, float]:
        """
        Analyzes YCbCr chrominance variation. Real human skin has dynamic blood-flow 
        scattering; printed paper shows flat, uniform chrominance variance.
        """
        face_resized = cv2.resize(bgr_face, (128, 128))
        ycbcr = cv2.cvtColor(face_resized, cv2.COLOR_BGR2YCrCb)
        _, cr, cb = cv2.split(ycbcr)

        # Combined standard deviation of Cr and Cb channels
        color_dispersion = float(np.std(cr) + np.std(cb))
        is_printed_paper = bool(color_dispersion < self.texture_min)

        return is_printed_paper, round(color_dispersion, 2)

    def evaluate_liveness(self, bgr_face: np.ndarray) -> dict:
        """
        Evaluates presentation attack risk on a cropped human face.
        Returns:
            - is_live: bool
            - liveness_score: float (0 - 100%)
            - attack_type: "NONE" | "SCREEN_REPLAY" | "PRINT_ATTACK"
        """
        if bgr_face is None:
            return {
                "is_live": False,
                "liveness_score": 0.0,
                "attack_type": "NO_FACE_PROVIDED"
            }

        gray_face = cv2.cvtColor(bgr_face, cv2.COLOR_BGR2GRAY)

        is_screen, moire_score = self.check_screen_moire(gray_face)
        is_print, texture_score = self.check_print_texture(bgr_face)

        if is_screen:
            attack_type = "SCREEN_REPLAY"
            is_live = False
            liveness_score = max(5.0, 100.0 - (moire_score * 8.0))
        elif is_print:
            attack_type = "PRINT_PAPER_ATTACK"
            is_live = False
            liveness_score = max(10.0, texture_score * 4.0)
        else:
            attack_type = "NONE"
            is_live = True
            liveness_score = min(98.5, 75.0 + (texture_score * 1.5))

        return {
            "is_live": is_live,
            "liveness_score": round(float(liveness_score), 2),
            "attack_type": attack_type,
            "diagnostics": {
                "moire_frequency_score": moire_score,
                "chrominance_dispersion": texture_score
            }
        }