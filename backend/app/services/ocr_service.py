import asyncio
from io import BytesIO

import fitz
import pytesseract
from PIL import Image, ImageOps

from app.models.schemas import OCRPage, OCRResult
from app.services.file_service import load_image_bytes


class OCRService:
    @staticmethod
    def preprocess_image(image: Image.Image) -> Image.Image:
        grayscale = ImageOps.grayscale(image)
        width, height = grayscale.size
        # Upscale small images to improve OCR readability.
        if width < 1400:
            ratio = 1400 / max(width, 1)
            grayscale = grayscale.resize((int(width * ratio), int(height * ratio)))
        return grayscale

    @staticmethod
    def _ocr_single_page(page_number: int, image: Image.Image) -> OCRPage:
        processed = OCRService.preprocess_image(image)
        try:
            text = pytesseract.image_to_string(processed)
            data = pytesseract.image_to_data(processed, output_type=pytesseract.Output.DICT)
        except pytesseract.TesseractNotFoundError:
            return OCRPage(page_number=page_number, text="", confidence=0.0)

        confidences = []
        for raw_conf in data.get("conf", []):
            try:
                conf = float(raw_conf)
                if conf >= 0:
                    confidences.append(conf)
            except (TypeError, ValueError):
                continue

        avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else 0.0
        return OCRPage(page_number=page_number, text=text.strip(), confidence=avg_conf)

    async def extract_from_pdf(self, pdf_bytes: bytes) -> OCRResult:
        document = fitz.open(stream=pdf_bytes, filetype="pdf")
        tasks = []

        for index, page in enumerate(document, start=1):
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            image = Image.open(BytesIO(pix.tobytes("png"))).convert("RGB")
            tasks.append(asyncio.to_thread(self._ocr_single_page, index, image))

        pages = await asyncio.gather(*tasks)

        # Fallback: if OCR produced no text and PDF has embedded text, use it directly.
        if all(not page.text.strip() for page in pages):
            fallback_pages = []
            for index, pdf_page in enumerate(document, start=1):
                fallback_pages.append(OCRPage(page_number=index, text=pdf_page.get_text("text").strip(), confidence=0.0))
            pages = fallback_pages

        document.close()

        avg_ocr_conf = round(sum(p.confidence for p in pages) / len(pages), 2) if pages else 0.0
        return OCRResult(pages=pages, average_confidence=avg_ocr_conf)

    async def extract_from_image(self, image_bytes: bytes) -> OCRResult:
        image = load_image_bytes(image_bytes)
        page = await asyncio.to_thread(self._ocr_single_page, 1, image)
        return OCRResult(pages=[page], average_confidence=page.confidence)
