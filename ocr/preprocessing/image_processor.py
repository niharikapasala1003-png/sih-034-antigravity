"""
Image preprocessing utilities for packaged commodity labels.

Responsibilities:
- Validate and load images safely (bytes, filepath, PIL, numpy)
- Apply OpenCV enhancement: grayscale, CLAHE contrast enhancement,
  noise reduction (bilateral filter), adaptive thresholding
- Scale images to optimal resolution for OCR text recognition
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional, Tuple, Union

import cv2
import numpy as np
from PIL import Image


class ImagePreprocessor:
    """Provides modular image processing pipelines for label OCR."""

    def __init__(self, target_max_dim: int = 1920, target_min_dim: int = 720):
        self.target_max_dim = target_max_dim
        self.target_min_dim = target_min_dim

    @staticmethod
    def load_image(image_input: Union[bytes, str, Path, np.ndarray, Image.Image]) -> np.ndarray:
        """
        Load an image from various sources and return a BGR numpy array.

        Raises ValueError if image cannot be decoded.
        """
        if isinstance(image_input, np.ndarray):
            if len(image_input.shape) == 2:
                return cv2.cvtColor(image_input, cv2.COLOR_GRAY2BGR)
            return image_input

        if isinstance(image_input, Image.Image):
            rgb_arr = np.array(image_input)
            if len(rgb_arr.shape) == 2:
                return cv2.cvtColor(rgb_arr, cv2.COLOR_GRAY2BGR)
            return cv2.cvtColor(rgb_arr, cv2.COLOR_RGB2BGR)

        if isinstance(image_input, bytes):
            nparr = np.frombuffer(image_input, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("Could not decode image from byte buffer.")
            return img

        if isinstance(image_input, (str, Path)):
            path_str = str(image_input)
            img = cv2.imread(path_str, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError(f"Could not load image from path: {path_str}")
            return img

        raise TypeError(f"Unsupported image input type: {type(image_input)}")

    def resize_for_ocr(self, img: np.ndarray) -> np.ndarray:
        """Resize image to an optimal dimension range for OCR while preserving aspect ratio."""
        h, w = img.shape[:2]
        max_dim = max(h, w)
        min_dim = min(h, w)

        scale = 1.0
        if max_dim > self.target_max_dim:
            scale = self.target_max_dim / max_dim
        elif min_dim < self.target_min_dim and min_dim > 0:
            scale = self.target_min_dim / min_dim

        if scale != 1.0:
            new_w = int(w * scale)
            new_h = int(h * scale)
            interpolation = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
            return cv2.resize(img, (new_w, new_h), interpolation=interpolation)
        return img

    @staticmethod
    def enhance_contrast(gray_img: np.ndarray, clip_limit: float = 2.5, tile_grid_size: Tuple[int, int] = (8, 8)) -> np.ndarray:
        """Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)."""
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
        return clahe.apply(gray_img)

    @staticmethod
    def denoise(gray_img: np.ndarray) -> np.ndarray:
        """Apply bilateral filtering to remove noise while preserving sharp character edges."""
        return cv2.bilateralFilter(gray_img, d=7, sigmaColor=50, sigmaSpace=50)

    @staticmethod
    def binarize(gray_img: np.ndarray) -> np.ndarray:
        """Apply Otsu thresholding with slight Gaussian blur."""
        blurred = cv2.GaussianBlur(gray_img, (3, 3), 0)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return thresh

    def preprocess(
        self,
        image_input: Union[bytes, str, Path, np.ndarray, Image.Image],
        apply_binarization: bool = False,
    ) -> np.ndarray:
        """
        Full standard preprocessing pipeline:
        1. Decode / Load image
        2. Resize to optimal resolution
        3. Convert to Grayscale
        4. Enhance contrast via CLAHE
        5. Denoise with bilateral filtering
        6. Optional binarization
        """
        img = self.load_image(image_input)
        img_resized = self.resize_for_ocr(img)
        gray = cv2.cvtColor(img_resized, cv2.COLOR_BGR2GRAY)
        enhanced = self.enhance_contrast(gray)
        denoised = self.denoise(enhanced)

        if apply_binarization:
            return self.binarize(denoised)

        return denoised

    @staticmethod
    def to_bytes(img: np.ndarray, format_ext: str = ".jpg") -> bytes:
        """Convert numpy image array to compressed image bytes."""
        success, encoded_img = cv2.imencode(format_ext, img)
        if not success:
            raise ValueError("Failed to encode image to bytes.")
        return encoded_img.tobytes()
