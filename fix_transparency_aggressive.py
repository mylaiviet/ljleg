#!/usr/bin/env python3
"""
Aggressively remove backgrounds from PNG images.
This script will remove white, light gray, and near-white backgrounds.
"""

from PIL import Image
import numpy as np

def make_transparent_aggressive(input_path, output_path):
    """
    Aggressively convert light backgrounds to transparent.
    Handles white, light grays, and near-white pixels.
    """
    # Open image in RGBA mode
    img = Image.open(input_path).convert('RGBA')

    # Convert to numpy array
    data = np.array(img, dtype=np.float32)

    # Get RGB channels
    r, g, b, a = data[:, :, 0], data[:, :, 1], data[:, :, 2], data[:, :, 3]

    # Strategy 1: Remove pixels that are very light (high RGB values)
    # Any pixel where all RGB channels are > 220
    very_light_mask = (r > 220) & (g > 220) & (b > 220)

    # Strategy 2: Remove pixels that are close to white/gray
    # Check if the pixel is nearly achromatic (R≈G≈B) and light
    rgb_diff = np.maximum(np.maximum(np.abs(r - g), np.abs(g - b)), np.abs(r - b))
    nearly_gray_mask = (rgb_diff < 15) & ((r + g + b) / 3 > 200)

    # Strategy 3: Remove specific problematic grays
    # Pixels around RGB(232-244, 232-244, 232-244)
    gray_mask = (r > 220) & (r < 250) & (g > 220) & (g < 250) & (b > 220) & (b < 250)

    # Combine all masks
    transparent_mask = very_light_mask | nearly_gray_mask | gray_mask

    # Convert back to uint8
    data = data.astype(np.uint8)

    # Set alpha to 0 (transparent) for all matched pixels
    data[:, :, 3][transparent_mask] = 0

    # Additional cleanup: Make partially transparent light pixels fully transparent
    # If a pixel is already somewhat transparent (alpha < 200) and light, make it fully transparent
    partial_transparent_light = (data[:, :, 3] < 200) & ((data[:, :, 0] > 180) | (data[:, :, 1] > 180) | (data[:, :, 2] > 180))
    data[:, :, 3][partial_transparent_light] = 0

    # Convert back to image
    result = Image.fromarray(data, 'RGBA')

    # Save with transparency
    result.save(output_path, 'PNG', optimize=True)
    print(f"[OK] Saved fully transparent image to: {output_path}")

    # Report statistics
    final_data = np.array(result)
    transparent_count = (final_data[:, :, 3] == 0).sum()
    total_pixels = final_data.shape[0] * final_data.shape[1]
    print(f"  Transparent pixels: {transparent_count}/{total_pixels} ({100*transparent_count/total_pixels:.1f}%)")

if __name__ == "__main__":
    print("=" * 60)
    print("AGGRESSIVE TRANSPARENCY REMOVAL")
    print("=" * 60)

    # Process both images
    images = [
        ("CredM-Kang.png", "CredM-Kang.png"),
        ("CredM-titlle.png", "CredM-title.png"),  # Also fix the typo
    ]

    for input_file, output_file in images:
        print(f"\nProcessing {input_file}...")
        input_path = f"C:/credentialmate/{input_file}"
        output_path = f"C:/credentialmate/{output_file}"

        try:
            make_transparent_aggressive(input_path, output_path)
        except Exception as e:
            print(f"[ERROR] Error processing {input_file}: {e}")

    # Copy to frontend/public
    print("\n" + "=" * 60)
    print("COPYING TO FRONTEND")
    print("=" * 60)

    for _, output_file in images:
        src = f"C:/credentialmate/{output_file}"
        dst = f"C:/credentialmate/frontend/public/{output_file}"
        try:
            img = Image.open(src)
            img.save(dst, 'PNG', optimize=True)
            print(f"[OK] Copied {output_file} to frontend/public/")
        except Exception as e:
            print(f"[ERROR] Error copying {output_file}: {e}")

    # Update favicon files
    print("\n" + "=" * 60)
    print("UPDATING FAVICON FILES")
    print("=" * 60)

    try:
        kang = Image.open("C:/credentialmate/CredM-Kang.png")

        # Save as PNG for modern browsers
        kang.save("C:/credentialmate/frontend/public/icon.png", 'PNG', optimize=True)
        print("[OK] Updated icon.png")

        kang.save("C:/credentialmate/frontend/public/apple-touch-icon.png", 'PNG', optimize=True)
        print("[OK] Updated apple-touch-icon.png")

        # For ICO, we'll save as PNG (browsers accept PNG as .ico)
        kang.save("C:/credentialmate/frontend/public/favicon.ico", 'PNG', optimize=True)
        print("[OK] Updated favicon.ico")

    except Exception as e:
        print(f"[ERROR] Error updating favicon: {e}")

    print("\n" + "=" * 60)
    print("[DONE] All images now have fully transparent backgrounds.")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Hard refresh your browser (Ctrl+Shift+R or Cmd+Shift+R)")
    print("2. Clear browser cache if needed")
    print("3. Restart the dev server")
