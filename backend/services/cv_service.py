# =============================================================================
# services.cv_service — Computer Vision inference service
# =============================================================================
# Wraps YOLOv8 .pt models for pothole, flood, and garbage detection.
# Models are loaded once at init and reused for all predictions.
#
# Categories that trigger CV analysis: Road, Flood, Garbage
# All other categories skip CV — returns None.
#
# Usage:
#   cv = CVService(models_dir=Path("../../../CV-Models"))
#   result = cv.predict("image.jpg", category="Road")
# =============================================================================

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from loguru import logger

# Categories that have trained CV models
CV_CATEGORIES: dict[str, str] = {
    "Road": "pothole",
    "Roads": "pothole",
    "Flood": "flood",
    "Garbage": "garbage",
}


@dataclass
class CVResult:
    """Result from a CV model prediction."""
    detected_object: str
    confidence: float
    visual_severity: float  # 0–100 scale mapped from detection confidence
    category: str
    bbox: Optional[list[float]] = None  # [x1, y1, x2, y2] if available


class CVService:
    """
    Computer Vision inference service using YOLOv8 (ultralytics).

    Loads one model per supported category on initialization.
    Models are cached for the lifetime of the service instance.
    """

    def __init__(self, models_dir: Optional[Path] = None) -> None:
        self._models: dict[str, object] = {}
        # services/ → backend/ → Sathark/ → Main/ → Sathark_V2/ → CV-Models/
        self._models_dir = models_dir or Path(__file__).resolve().parent.parent.parent.parent.parent / "CV-Models"

        if not self._models_dir.exists():
            logger.warning(
                "[CVService] Models directory not found: {dir}. CV predictions will be unavailable.",
                dir=self._models_dir,
            )
            return

        try:
            from ultralytics import YOLO  # type: ignore[import]
        except ImportError:
            logger.warning("[CVService] ultralytics not installed. CV predictions will be unavailable.")
            return

        for category, model_name in {
            "pothole": "pothole",
            "flood": "flood",
            "garbage": "garbage",
        }.items():
            model_path = self._models_dir / model_name / "best.pt"
            if model_path.exists():
                try:
                    self._models[category] = YOLO(str(model_path))
                    logger.info("[CVService] Loaded model: {name} from {path}", name=category, path=model_path)
                except Exception as e:
                    logger.error("[CVService] Failed to load {name}: {err}", name=category, err=str(e))
            else:
                logger.warning("[CVService] Model file not found: {path}", path=model_path)

    @property
    def available(self) -> bool:
        """Whether any CV models are loaded and ready."""
        return len(self._models) > 0

    def supports_category(self, category: str) -> bool:
        """Check if CV analysis is available for the given complaint category."""
        model_key = CV_CATEGORIES.get(category)
        return model_key is not None and model_key in self._models

    def predict(self, image_path: str, category: str) -> Optional[CVResult]:
        """
        Run YOLO inference on an image for the given category.

        Args:
            image_path: Path to the image file.
            category: Complaint category (e.g. "Road", "Flood", "Garbage").

        Returns:
            CVResult with detection details, or None if:
            - Category not supported
            - No detections found
            - Model not loaded
        """
        model_key = CV_CATEGORIES.get(category)
        if model_key is None or model_key not in self._models:
            return None

        model = self._models[model_key]

        try:
            results = model(image_path, verbose=False)  # type: ignore[operator]

            if not results or len(results) == 0:
                logger.debug("[CVService] No results from model for category={cat}", cat=category)
                return None

            # Get the first result frame
            result = results[0]
            boxes = result.boxes

            if boxes is None or len(boxes) == 0:
                logger.debug("[CVService] No detections for category={cat}", cat=category)
                return None

            # Pick highest-confidence detection
            confidences = boxes.conf.cpu().numpy()
            best_idx = confidences.argmax()
            best_conf = float(confidences[best_idx])
            best_cls = int(boxes.cls[best_idx].cpu().numpy())
            best_bbox = boxes.xyxy[best_idx].cpu().numpy().tolist()

            # Get class name
            class_names = result.names
            detected_object = class_names.get(best_cls, model_key)

            # Map confidence to severity (0-100 scale)
            visual_severity = round(best_conf * 100, 1)

            logger.info(
                "[CVService] Detection: {obj} conf={conf:.3f} severity={sev} category={cat}",
                obj=detected_object,
                conf=best_conf,
                sev=visual_severity,
                cat=category,
            )

            return CVResult(
                detected_object=detected_object,
                confidence=round(best_conf, 4),
                visual_severity=visual_severity,
                category=category,
                bbox=best_bbox,
            )

        except Exception as e:
            logger.error("[CVService] Prediction failed for {cat}: {err}", cat=category, err=str(e))
            return None
