#!/usr/bin/env python3
"""
Fix transparency on PNG images by removing white backgrounds
and making them truly transparent.
"""

from PIL import Image
import numpy as np

def make_transparent(input_path, output_path, threshold=240):
    """
    Convert white/light backgrounds to transparent.

    Args:
        input_path: Path to input PNG
        output_path: Path to output PNG
        threshold: RGB value threshold (0-255). Pixels with all RGB values
                  above this will be made transparent. Default 240.
    """
    # Open image in RGBA mode
    img = Image.open(input_path).convert('RGBA')

    # Convert to numpy array
    data = np.array(img)

    # Get RGB channels
    r, g, b, a = data[:, :, 0], data[:, :, 1], data[:, :, 2], data[:, :, 3]

    # Create mask for white/light pixels
    # Pixels where R, G, and B are all above threshold
    white_mask = (r > threshold) & (g > threshold) & (b > threshold)

    # Set alpha to 0 (transparent) for white pixels
    data[:, :, 3][white_mask] = 0

    # Convert back to image
    result = Image.fromarray(data, 'RGBA')

    # Save with transparency
    result.save(output_path, 'PNG')
    print(f"Saved transparent image to: {output_path}")

if __name__ == "__main__":
    # Process both images
    images = [
        ("CredM-Kang.png", "CredM-Kang.png"),
        ("CredM-titlle.png", "CredM-title.png"),  # Also fix the typo in filename
    ]

    for input_file, output_file in images:
        input_path = f"C:/credentialmate/{input_file}"
        output_path = f"C:/credentialmate/{output_file}"

        try:
            make_transparent(input_path, output_path, threshold=240)
        except Exception as e:
            print(f"Error processing {input_file}: {e}")

    # Also copy to frontend/public
    print("\nCopying to frontend/public...")
    for _, output_file in images:
        src = f"C:/credentialmate/{output_file}"
        dst = f"C:/credentialmate/frontend/public/{output_file}"
        try:
            img = Image.open(src)
            img.save(dst, 'PNG')
            print(f"Copied {output_file} to frontend/public/")
        except Exception as e:
            print(f"Error copying {output_file}: {e}")

    # Update favicon files too
    print("\nUpdating favicon files...")
    try:
        img = Image.open("C:/credentialmate/CredM-Kang.png")
        img.save("C:/credentialmate/frontend/public/icon.png", 'PNG')
        img.save("C:/credentialmate/frontend/public/apple-touch-icon.png", 'PNG')
        img.save("C:/credentialmate/frontend/public/favicon.ico", 'PNG')
        print("Updated favicon files")
    except Exception as e:
        print(f"Error updating favicon: {e}")

    print("\nDone! All images now have transparent backgrounds.")
