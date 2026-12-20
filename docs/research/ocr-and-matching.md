# Spike: template matching + OCR cost (M4, 10 cv2 threads), 2026-12-18

Real 1920x1080 frame, template 195x192 ("Battle" button) unless noted. `spikes/vision_cost.py`. Median of 30.

| Method | ms |
|--------|---:|
| full frame BGR, TM_CCOEFF_NORMED | 28.9 |
| full frame gray | 11.5 |
| full frame gray, TM_SQDIFF_NORMED | 15.0 |
| **half-res gray (960x540)** | **3.0** |
| ROI 400x280 BGR | 1.7 |
| **ROI 400x280 gray** | **0.6** |
| small template (200x45), full frame gray / half-res gray | 13.0 / 3.0 |

Budget "classify a screen < 50 ms": full-res gray inside a ROI is 0.6-3 ms per template; whole-frame full-res gray is ~11 ms per
template, so unbounded search is for rare cases only. Half-res (3 ms whole frame) is fast but NOT shift-tolerant: on the dialog title,
a 1 px shift of the screen scored 0.915 (dx=1), 0.944 (dy=1), 0.864 (both) against a 0.9 threshold (reviewer's np.roll test, reproduced).
**Verdict: full-res gray + a tight ROI (template box + ~20 px margin)** (`vision/match.py`). `engine.recovery.check()` = 0.1-0.3 ms.
A template cut from frame A scores 0.99999 on an independent capture B of the same dialog, and the tap follows the match offset under shifts.
(Earlier note in this file claimed odd-pixel template origins were the cause of 0.915; that was a misdiagnosis: it was the half-res shift sensitivity.)

## OCR for resource/loot numbers
Tesseract is not installed (brew would add ~100+ MB of deps). Apple Vision (`VNRecognizeTextRequest`, pyobjc-framework-Vision, no extra
install beyond the pip wheel) on the 5 resource bars (440x380 crop), game font on a dimmed frame:
- `accurate`: **28 ms**, all 5 correct: `22 095 631`, `4 638 525`, `372 872`, `955`, `5H 38M`, confidence 1.0
- `fast`: 10 ms but wrong (`4 638.525`, `.f 372 872`, missed gold). Not usable.
- single bar ROI with `fast`: 3 ms, garbage (`GE`). Use accurate.
Verdict: **Apple Vision accurate for loot numbers on macOS** (28 ms is fine for once-per-search reads). Not yet tested on the in-battle
loot panel (different font/size) or on the search screen: do that when we have those frames. Digit templates remain the cross-platform
fallback (Windows port); small CNN not needed unless Vision fails on real battle frames.
