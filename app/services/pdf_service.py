from weasyprint import HTML
import io


class PDFService:
    async def generate_pdf(self, html: str) -> bytes:
        pdf_doc = HTML(string=html).write_pdf()
        return pdf_doc