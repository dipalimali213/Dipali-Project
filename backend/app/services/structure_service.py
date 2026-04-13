import re

from app.models.schemas import OCRResult, StructuredPage


class StructureService:
    heading_pattern = re.compile(r"^[A-Z][A-Z\s\-:]{3,}$")

    @staticmethod
    def is_table_line(line: str) -> bool:
        return bool(re.search(r"\s{3,}|\|", line)) and len(line.split()) > 2

    def structure_document(self, ocr_result: OCRResult) -> list[StructuredPage]:
        structured_pages: list[StructuredPage] = []

        for page in ocr_result.pages:
            lines = [line.strip() for line in page.text.splitlines() if line.strip()]
            title = lines[0] if lines else None
            headings = []
            paragraphs = []
            tables = []

            current_paragraph = []
            for line in lines:
                if self.heading_pattern.match(line):
                    if current_paragraph:
                        paragraphs.append(" ".join(current_paragraph))
                        current_paragraph = []
                    headings.append(line)
                    continue

                if self.is_table_line(line):
                    if current_paragraph:
                        paragraphs.append(" ".join(current_paragraph))
                        current_paragraph = []
                    columns = [cell.strip() for cell in re.split(r"\s{2,}|\|", line) if cell.strip()]
                    if columns:
                        tables.append(columns)
                    continue

                current_paragraph.append(line)

            if current_paragraph:
                paragraphs.append(" ".join(current_paragraph))

            structured_pages.append(
                StructuredPage(
                    page_number=page.page_number,
                    title=title,
                    headings=headings,
                    paragraphs=paragraphs,
                    tables=tables,
                )
            )

        return structured_pages
