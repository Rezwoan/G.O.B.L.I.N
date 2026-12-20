"""Template matching on full-res grayscale inside a ROI (0.6 ms for 400x280, ~11 ms for a whole frame; docs/research/ocr-and-matching.md).
Half-res was tried and dropped: a 1 px shift of the screen cost 0.05-0.14 of match score."""
import cv2


def prep(frame):
    """Do once per frame, then pass the result to every find()."""
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def load(path):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(path)
    return img


def find(gray, tpl, roi=None, thr=0.9):
    """Best match of tpl in a prep()'d frame. roi=(x0,y0,x1,y1). Returns (score, (cx,cy) centre in frame pixels) or None."""
    x0, y0, x1, y1 = roi or (0, 0, gray.shape[1], gray.shape[0])
    view = gray[y0:y1, x0:x1]
    if view.shape[0] < tpl.shape[0] or view.shape[1] < tpl.shape[1]:
        return None
    _, score, _, (mx, my) = cv2.minMaxLoc(cv2.matchTemplate(view, tpl, cv2.TM_CCOEFF_NORMED))
    if score < thr:
        return None
    return score, (x0 + mx + tpl.shape[1] // 2, y0 + my + tpl.shape[0] // 2)


def cut(frame, box, path):
    """Save a template (x0,y0,x1,y1) cut from a real frame."""
    x0, y0, x1, y1 = box
    cv2.imwrite(path, frame[y0:y1, x0:x1])


def find_all(gray, tpl, roi=None, thr=0.9):
    """Every non-overlapping match: [(score, (cx,cy))], best first (a village shows many identical bubbles)."""
    x0, y0, x1, y1 = roi or (0, 0, gray.shape[1], gray.shape[0])
    view = gray[y0:y1, x0:x1]
    if view.shape[0] < tpl.shape[0] or view.shape[1] < tpl.shape[1]:
        return []
    r = cv2.matchTemplate(view, tpl, cv2.TM_CCOEFF_NORMED)
    h, w = tpl.shape
    out = []
    while True:
        _, s, _, (mx, my) = cv2.minMaxLoc(r)
        if s < thr:
            return out
        out.append((s, (x0 + mx + w // 2, y0 + my + h // 2)))
        r[max(my - h + 1, 0):my + h, max(mx - w + 1, 0):mx + w] = -1  # any window overlapping this hit would overlap it
