"""OCR backends, selected by `parsing.ocr_engine`. The engine id is config, not code.

An engine turns one BGR image into `[[quad, text, score], ...]` — the observation shape
the parse layer consumes, so it keeps no knowledge of which backend ran. RapidOCR 3.x
answers with a `RapidOCROutput` whose `boxes` / `txts` / `scores` are parallel sequences
of numpy boxes, strings and floats; normalizing that back to the old row shape is the
adapter's job and the only place that knows the library version.

`is_ocr` is what the parse layer actually asks: not "which library" but "does this page
carry OCR-only evidence". It gates the label-gap re-read, the photo-quality flag and
`quality.ocr_used`, so a backend that deliberately reads nothing must not trigger them.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np

from .config import load_config

Observation = Tuple[List[List[float]], str, float]


class OcrEngine:
    name: str = ""
    is_ocr: bool = True

    def recognize(self, image) -> List[Observation]:
        raise NotImplementedError


class RapidOcrEngine(OcrEngine):
    """RapidOCR 3.x on ONNX Runtime, CPU: PP-OCRv6 small, the default offline engine.

    The 1.x API returned `[[box, text, score], ...]`; 3.x returns a `RapidOCROutput` with
    parallel `boxes` / `txts` / `scores` where each box is a numpy `(4, 2)` array. The
    parse layer still consumes the old row shape, so `recognize` normalizes here: plain
    float lists for the quad, `str` for the text, `float` for the score. Ordering is the
    engine's own reading order (top-to-bottom bands, then left-to-right) and is left
    untouched. Models load lazily on the first call (1–3 s), hence the `get_engine` cache.
    """

    name = "rapidocr"

    def __init__(self) -> None:
        from rapidocr import RapidOCR

        self._session = RapidOCR()

    def recognize(self, image) -> List[Observation]:
        output = self._session(image)
        boxes = getattr(output, "boxes", None)
        texts = getattr(output, "txts", None)
        scores = getattr(output, "scores", None)
        if boxes is None or texts is None or scores is None:
            return []  # nothing detected: 3.x answers with empty fields, not a row list
        observations: List[Observation] = []
        for box, text, score in zip(boxes, texts, scores):
            quad = np.asarray(box, dtype=float).reshape(-1, 2)
            observations.append(([[float(x), float(y)] for x, y in quad],
                                 str(text), float(score)))
        return observations


class NullOcrEngine(OcrEngine):
    """Deliberately reads nothing, so the OCR leg itself becomes measurable.

    Running a batch through this keeps every other stage in place and answers "how much of
    what we deliver comes from OCR at all" — the baseline without which swapping backend
    cannot be priced. It is a diagnostic switch, not a production default.
    """

    name = "null"
    is_ocr = False

    def recognize(self, image) -> List[Observation]:
        return []


BUILDERS: Dict[str, type] = {
    RapidOcrEngine.name: RapidOcrEngine,
    NullOcrEngine.name: NullOcrEngine,
}


_INSTANCES: Dict[str, OcrEngine] = {}


def engine_names() -> List[str]:
    return sorted(BUILDERS)


def get_engine(config: Optional[Dict] = None, name: Optional[str] = None) -> OcrEngine:
    """Build once per id: an ONNX session costs seconds to load and must outlive one page."""
    engine_id = str(name if name is not None
                    else (config or load_config()).get("parsing", {}).get("ocr_engine", "rapidocr")).strip()
    if engine_id not in BUILDERS:
        raise ValueError(
            f"[OCR 引擎不可用] parsing.ocr_engine = {engine_id!r} 没有注册；"
            f"可选：{', '.join(engine_names())}。加新引擎请在 docpipe/ocr.py 注册一个类，"
            "不要让它悄悄退回默认引擎——静默退回会让指标看起来正常、实际读的是别的东西。")
    if engine_id not in _INSTANCES:
        _INSTANCES[engine_id] = BUILDERS[engine_id]()
    return _INSTANCES[engine_id]
