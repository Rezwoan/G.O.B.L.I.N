"""Contact sheet: python -m tools.sheet <out.png> <frame.png>... -> grid of numbered thumbnails (4 per row) to review many frames in one look."""
import sys
import cv2
import numpy as np

out, paths = sys.argv[1], sys.argv[2:]
tiles = []
for i, p in enumerate(paths):
    t = cv2.resize(cv2.imread(p), (480, 270), interpolation=cv2.INTER_AREA)
    cv2.putText(t, f"{i}", (8, 36), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
    tiles.append(t)
while len(tiles) % 4:
    tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]))
