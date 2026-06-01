import pdfplumber
from pypdf import PdfReader

class PDFParserService:
    """Service to handle digital (text-based) PDF parsing using pdfplumber and pypdf."""

    @staticmethod
    def is_text_based(file_path):
        """Detects if a PDF file contains digital text layout.
        
        Args:
            file_path (str): Physical path to the PDF file.
            
        Returns:
            bool: True if text characters are successfully extracted.
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                # Check first 3 pages or all pages if fewer
                sample_text = ""
                for page in pdf.pages[:3]:
                    text = page.extract_text()
                    if text:
                        sample_text += text
                
                # If we extracted more than 30 characters, classify it as text-based
                return len(sample_text.strip()) > 30
        except Exception as e:
            # Fallback check using pypdf
            try:
                reader = PdfReader(file_path)
                sample_text = ""
                for page in reader.pages[:3]:
                    text = page.extract_text()
                    if text:
                        sample_text += text
                return len(sample_text.strip()) > 30
            except:
                return False

    @staticmethod
    def parse_pdf(file_path):
        """Extracts text page-by-page from a digital PDF.
        
        Args:
            file_path (str): Physical path to the PDF file.
            
        Returns:
            dict: Containing 'full_text' and 'pages' list of details.
        """
        pages = []
        full_text_list = []

        try:
            with pdfplumber.open(file_path) as pdf:
                for idx, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    clean_text = text.strip()
                    pages.append({
                        'page_number': idx + 1,
                        'text': clean_text
                    })
                    if clean_text:
                        full_text_list.append(clean_text)
            
            # Fallback to pypdf if pdfplumber returned empty strings for all pages
            if not any(p['text'] for p in pages):
                pages = []
                full_text_list = []
                reader = PdfReader(file_path)
                for idx, page in enumerate(reader.pages):
                    text = page.extract_text() or ""
                    clean_text = text.strip()
                    pages.append({
                        'page_number': idx + 1,
                        'text': clean_text
                    })
                    if clean_text:
                        full_text_list.append(clean_text)
                        
        except Exception as e:
            raise RuntimeError(f"Error parsing digital PDF: {str(e)}")

        return {
            'full_text': "\n\n".join(full_text_list),
            'pages': pages
        }
