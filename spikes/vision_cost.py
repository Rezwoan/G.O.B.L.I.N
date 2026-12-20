"""Spike 2: matchTemplate cost on a real 1920x1080 frame + OCR (Apple Vision) on resource numbers.
Run: python spikes/vision_cost.py <frame.png>"""
import statistics as st, sys, time
import cv2, numpy as np

frame = cv2.imread(sys.argv[1]); H, W = frame.shape[:2]
def ms(fn, n=30):
    fn(); t = []
    for _ in range(n):
        a = time.perf_counter(); fn(); t.append((time.perf_counter() - a) * 1000)
    return st.median(t)

# templates cut from this very frame (self-match = best case; we measure cost, not accuracy)
tpl_btn = frame[868:1060, 30:225]            # Battle button 195x192
tpl_rel = frame[620:665, 505:705]            # RELOAD GAME text 200x45
gray, tgray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.cvtColor(tpl_btn, cv2.COLOR_BGR2GRAY)
half, thalf = cv2.resize(gray, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.resize(tgray, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
roi = frame[800:1080, 0:400]                 # bottom-left ROI where Battle lives
mm = lambda img, t, m=cv2.TM_CCOEFF_NORMED: cv2.matchTemplate(img, t, m)
rows = [
 ("full frame BGR 195x192 CCOEFF_NORMED", lambda: mm(frame, tpl_btn)),
 ("full frame gray", lambda: mm(gray, tgray)),
 ("full frame gray TM_SQDIFF_NORMED", lambda: mm(gray, tgray, cv2.TM_SQDIFF_NORMED)),
 ("half-res gray (960x540)", lambda: mm(half, thalf)),
 ("ROI 400x280 BGR", lambda: mm(roi, tpl_btn)),
 ("ROI 400x280 gray", lambda: mm(cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY), tgray)),
 ("small tpl 200x45 full frame gray", lambda: mm(gray, cv2.cvtColor(tpl_rel, cv2.COLOR_BGR2GRAY))),
 ("small tpl 200x45 half-res gray", lambda: mm(half, cv2.resize(cv2.cvtColor(tpl_rel, cv2.COLOR_BGR2GRAY), None, fx=.5, fy=.5))),
]
print(f"cv2 threads: {cv2.getNumThreads()}")
for n, f in rows: print(f"{n:42s} {ms(f):7.2f} ms")
r = mm(gray, tgray); _, mx, _, loc = cv2.minMaxLoc(r); print("self-match score/loc:", round(mx, 3), loc)
print(f"classifier budget: 10 gray templates full-frame ~ {10*ms(rows[1][1]):.0f} ms; 10 on half-res ~ {10*ms(rows[3][1]):.0f} ms")

# --- OCR: Apple Vision (VNRecognizeTextRequest) on the three resource bars ---
import Vision, Quartz, Foundation
def vision_ocr(img_bgr, fast=True):
    ok, png = cv2.imencode(".png", img_bgr)
    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(Foundation.NSData.dataWithBytes_length_(png.tobytes(), len(png)), None)
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelFast if fast else Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(False)
    handler.performRequests_error_([req], None)
    return [(o.topCandidates_(1)[0].string(), round(o.topCandidates_(1)[0].confidence(), 2)) for o in (req.results() or [])]
bars = frame[20:400, 1480:1920]   # gold, elixir, dark, gems, shield
for fast in (True, False):
    print("Vision", "fast" if fast else "accurate", f"{ms(lambda: vision_ocr(bars, fast), 10):.0f} ms ->", vision_ocr(bars, fast))
gold = frame[30:80, 1600:1830]
print(f"Vision fast on single bar ROI: {ms(lambda: vision_ocr(gold, True), 10):.0f} ms ->", vision_ocr(gold, True))
