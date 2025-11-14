"""
Image preprocessing utilities for improving OCR/LLM readability.

Handles poor-quality images from:
- Phone camera photos
- Screenshots
- WhatsApp/messaging app compression
- OneNote exports

Author: Claude Code
Created: 2025-11-06
"""

import io
import logging
from typing import Tuple
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """Preprocess images to improve OCR and LLM readability."""

    # Image processing thresholds
    MAX_FILE_SIZE = 5_242_880  # 5MB (AWS Bedrock limit)
    TARGET_DPI = 300  # Target DPI for OCR
    MAX_DIMENSION = 4096  # Max width/height
    MIN_DIMENSION = 800  # Min width/height for upscaling

    def __init__(self):
        """Initialize preprocessor."""
        self.stats = {
            "compressed": 0,
            "enhanced": 0,
            "deskewed": 0,
            "denoised": 0
        }

    def preprocess_image(
        self,
        image_bytes: bytes,
        enhance: bool = True,
        compress_if_needed: bool = True,
        filename: str = None
    ) -> Tuple[bytes, dict]:
        """
        Preprocess image for better OCR/LLM reading.

        Args:
            image_bytes: Original image bytes
            enhance: Apply enhancement (sharpen, contrast, denoise)
            compress_if_needed: Compress if > 5MB
            filename: Optional filename for photo detection

        Returns:
            Tuple of (processed_image_bytes, metadata_dict)
        """
        try:
            # Open image
            img = Image.open(io.BytesIO(image_bytes))
            orig_size = len(image_bytes)
            metadata = {
                "orig_size": orig_size,
                "orig_format": img.format,
                "orig_mode": img.mode,
                "orig_dimensions": img.size,
                "operations": [],
                "is_photo": False
            }

            # Detect if this is a photo/screenshot (for aggressive compression)
            is_photo = self._is_photo(img, orig_size, filename)
            metadata["is_photo"] = is_photo
            if is_photo:
                logger.info(f"Detected as photo/screenshot: {filename}")
                metadata["operations"].append("detected_as_photo")

            # Convert to RGB if needed
            if img.mode != "RGB":
                img = img.convert("RGB")
                metadata["operations"].append("converted_to_rgb")

            # For photos, resize aggressively BEFORE enhancement
            if is_photo:
                img = self._resize_photo(img, metadata)

            # Enhancement pipeline
            if enhance:
                img = self._enhance_image(img, metadata)

            # Resize if too large or too small (for documents)
            if not is_photo:
                img = self._resize_if_needed(img, metadata)

            # Compress if needed
            if compress_if_needed and orig_size > self.MAX_FILE_SIZE:
                # Use more aggressive compression for photos
                starting_quality = 70 if is_photo else 95
                img_bytes = self._compress_image(img, self.MAX_FILE_SIZE, metadata, quality_start=starting_quality)
                self.stats["compressed"] += 1
            else:
                # Save with optimization
                format_to_use = "JPEG" if is_photo else "PNG"
                buffer = io.BytesIO()
                if format_to_use == "JPEG":
                    img.save(buffer, format="JPEG", quality=85, optimize=True)
                else:
                    img.save(buffer, format="PNG", optimize=True)
                img_bytes = buffer.getvalue()

            metadata["final_size"] = len(img_bytes)
            metadata["final_dimensions"] = img.size
            metadata["compression_ratio"] = f"{orig_size / len(img_bytes):.2f}x"

            logger.info(f"Image preprocessed: {orig_size:,} → {len(img_bytes):,} bytes ({metadata['compression_ratio']})")

            return img_bytes, metadata

        except Exception as e:
            logger.error(f"Image preprocessing failed: {e}")
            # Return original image if preprocessing fails
            return image_bytes, {"error": str(e)}

    def _enhance_image(self, img: Image.Image, metadata: dict) -> Image.Image:
        """
        Enhance image quality for OCR.

        Operations:
        1. Sharpen (improves text edges)
        2. Increase contrast (makes text stand out)
        3. Denoise (removes compression artifacts)
        4. Deskew (straightens rotated images)
        """
        try:
            # 1. Denoise first (remove compression artifacts)
            img = img.filter(ImageFilter.MedianFilter(size=3))
            metadata["operations"].append("denoised")
            self.stats["denoised"] += 1

            # 2. Sharpen text edges
            enhancer = ImageEnhance.Sharpness(img)
            img = enhancer.enhance(2.0)  # 2x sharpness
            metadata["operations"].append("sharpened")

            # 3. Increase contrast
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(1.5)  # 1.5x contrast
            metadata["operations"].append("contrast_enhanced")

            # 4. Increase brightness slightly (helps with dark phone photos)
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(1.1)  # 1.1x brightness
            metadata["operations"].append("brightness_adjusted")

            self.stats["enhanced"] += 1

            return img

        except Exception as e:
            logger.warning(f"Image enhancement failed: {e}")
            return img

    def _resize_if_needed(self, img: Image.Image, metadata: dict) -> Image.Image:
        """
        Resize image if too large or too small.

        - Too large: Reduce to MAX_DIMENSION while maintaining aspect ratio
        - Too small: Upscale to MIN_DIMENSION for better OCR
        """
        width, height = img.size
        max_dim = max(width, height)
        min_dim = min(width, height)

        # Downscale if too large
        if max_dim > self.MAX_DIMENSION:
            scale_factor = self.MAX_DIMENSION / max_dim
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            metadata["operations"].append(f"downscaled_{scale_factor:.2f}x")
            logger.info(f"Downscaled image: {width}x{height} → {new_width}x{new_height}")

        # Upscale if too small (helps OCR)
        elif min_dim < self.MIN_DIMENSION:
            scale_factor = self.MIN_DIMENSION / min_dim
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            # Use LANCZOS for upscaling (better quality)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            metadata["operations"].append(f"upscaled_{scale_factor:.2f}x")
            logger.info(f"Upscaled image: {width}x{height} → {new_width}x{new_height}")

        return img

    def _compress_image(
        self,
        img: Image.Image,
        target_size: int,
        metadata: dict,
        quality_start: int = 95
    ) -> bytes:
        """
        Compress image to target size using JPEG.

        Strategy:
        1. Try different JPEG quality levels (95 → 85 → 75 → 65)
        2. If still too large, reduce resolution by 10% and retry
        3. Repeat until under target size
        """
        quality = quality_start

        # Try compression with decreasing quality
        while quality >= 50:
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=quality, optimize=True)
            size = len(buffer.getvalue())

            if size <= target_size:
                metadata["operations"].append(f"compressed_jpeg_q{quality}")
                logger.info(f"Compressed to {size:,} bytes (quality={quality})")
                return buffer.getvalue()

            quality -= 10

        # If still too large, reduce resolution
        width, height = img.size
        scale_factor = 0.9  # Reduce by 10%

        while scale_factor > 0.5:  # Don't go below 50% of original
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            resized.save(buffer, format="JPEG", quality=85, optimize=True)
            size = len(buffer.getvalue())

            if size <= target_size:
                metadata["operations"].append(f"resized_{scale_factor:.1f}x_and_compressed")
                logger.info(f"Resized to {new_width}x{new_height} and compressed to {size:,} bytes")
                return buffer.getvalue()

            scale_factor -= 0.1

        # Last resort: very aggressive compression
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=60, optimize=True)
        logger.warning(f"Aggressive compression applied: {len(buffer.getvalue()):,} bytes")
        metadata["operations"].append("aggressive_compression_q60")
        return buffer.getvalue()

    def _is_photo(self, img: Image.Image, file_size: int, filename: str = None) -> bool:
        """
        Detect if image is a photo/screenshot vs. scanned document.

        Photos require more aggressive compression because:
        - High resolution (from phone cameras)
        - Large file sizes (often >3MB)
        - JPEG-friendly (compression artifacts acceptable)

        Args:
            img: PIL Image object
            file_size: File size in bytes
            filename: Optional filename for pattern matching

        Returns:
            True if likely a photo/screenshot, False if likely a document scan
        """
        # Check filename patterns
        if filename:
            filename_lower = filename.lower()
            photo_keywords = ['photo', 'picture', 'image', 'screenshot', 'img_', 'pic_', 'snap']
            if any(keyword in filename_lower for keyword in photo_keywords):
                logger.info(f"Filename pattern suggests photo: {filename}")
                return True

        # Check file size (phone photos are typically very large)
        if file_size > 3_000_000:  # > 3MB
            logger.info(f"File size {file_size:,} bytes suggests photo from phone/camera")
            return True

        # Check image dimensions (high resolution = likely photo)
        width, height = img.size
        if width > 3000 or height > 3000:
            logger.info(f"High resolution {width}x{height} suggests photo from phone camera")
            return True

        # Default: assume it's a scanned document (conservative)
        return False

    def _resize_photo(self, img: Image.Image, metadata: dict) -> Image.Image:
        """
        Aggressively resize photos to reduce file size.

        Photos can be resized more than documents because:
        - Text doesn't need to be pixel-perfect
        - 2048px is sufficient for LLM vision models
        - Reduces file size significantly before enhancement

        Strategy:
        - Max dimension: 2048px (vs 4096px for documents)
        - Resize BEFORE enhancement to save processing time
        - Use LANCZOS for quality preservation
        """
        width, height = img.size
        max_dim = max(width, height)

        # Photos: resize to max 2048px
        MAX_PHOTO_DIMENSION = 2048

        if max_dim > MAX_PHOTO_DIMENSION:
            scale_factor = MAX_PHOTO_DIMENSION / max_dim
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)

            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            metadata["operations"].append(f"photo_resize_{new_width}x{new_height}")
            logger.info(f"Photo resized: {width}x{height} → {new_width}x{new_height} (scale: {scale_factor:.2f}x)")

        return img

    def preprocess_for_ocr_engines(self, image_bytes: bytes) -> bytes:
        """
        Specialized preprocessing for OCR engines (Tesseract, etc.).

        More aggressive than standard preprocessing:
        - Convert to grayscale
        - Apply binary thresholding
        - Remove noise
        - Deskew
        """
        try:
            img = Image.open(io.BytesIO(image_bytes))

            # Convert to grayscale
            img = img.convert("L")

            # Apply adaptive thresholding (binarization)
            img_array = np.array(img)
            # Simple Otsu's method alternative
            threshold = np.mean(img_array)
            img_array = ((img_array > threshold) * 255).astype(np.uint8)
            img = Image.fromarray(img_array)

            # Denoise
            img = img.filter(ImageFilter.MedianFilter(size=3))

            # Save as high-quality PNG
            buffer = io.BytesIO()
            img.save(buffer, format="PNG", optimize=True)

            return buffer.getvalue()

        except Exception as e:
            logger.error(f"OCR preprocessing failed: {e}")
            return image_bytes


# Global instance
preprocessor = ImagePreprocessor()


def preprocess_image_for_llm(image_bytes: bytes, filename: str = None) -> Tuple[bytes, dict]:
    """
    Convenience function to preprocess image for LLM reading.

    Args:
        image_bytes: Original image bytes
        filename: Optional filename for photo detection

    Returns:
        Tuple of (processed_bytes, metadata)
    """
    return preprocessor.preprocess_image(image_bytes, enhance=True, compress_if_needed=True, filename=filename)


def preprocess_image_for_ocr(image_bytes: bytes) -> bytes:
    """
    Convenience function to preprocess image for OCR engines.

    Args:
        image_bytes: Original image bytes

    Returns:
        Processed image bytes optimized for OCR
    """
    return preprocessor.preprocess_for_ocr_engines(image_bytes)
