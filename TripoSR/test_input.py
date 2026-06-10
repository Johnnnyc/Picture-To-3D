"""Create test input image"""
import numpy as np
from PIL import Image
import os

# Create a sphere on gray background
size = 512
img = np.ones((size, size, 3), dtype=np.uint8) * 128
cx, cy = size//2, size//2
r = 180
for y in range(size):
    for x in range(size):
        dist2 = (x - cx)**2 + (y - cy)**2
        if dist2 < r**2:
            # sphere-like color gradient
            d = (dist2**0.5) / r
            val = int(255 * (1 - d*0.6))
            img[y, x] = [val, int(0.6*val), 50]

out = Image.fromarray(img)
out.save("test_input.png")
print(f"Saved test_input.png to {os.path.abspath('test_input.png')}")
print(f"Size: {size}x{size}")