"""Prepara os pesos oficiais locais do PaddleOCR para execução offline."""

from app.ocr_engine import (
    DETECTION_MODEL,
    DEVICE,
    RECOGNITION_MODEL,
    _import_paddle_ocr,
    _prepare_paddle_environment,
)


def main() -> None:
    _prepare_paddle_environment()
    _, paddle_ocr = _import_paddle_ocr()
    paddle_ocr(
        device=DEVICE,
        text_detection_model_name=DETECTION_MODEL,
        text_recognition_model_name=RECOGNITION_MODEL,
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )
    print("Pesos locais preparados em .paddlex/official_models")


if __name__ == "__main__":
    main()
