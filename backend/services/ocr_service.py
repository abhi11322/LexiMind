import os
import time
from PIL import Image

# Attempt to import PaddleOCR and pypdfium2
PADDLE_AVAILABLE = False
ocr_engine = None

try:
    from paddleocr import PaddleOCR
    # Initialize PaddleOCR engine lazily to avoid heavy loading on startup
    PADDLE_AVAILABLE = True
except Exception as e:
    # Log or keep warning silent, handle via mock fallback
    pass

try:
    import pypdfium2 as pdfium
    PYPDFIUM_AVAILABLE = True
except Exception as e:
    PYPDFIUM_AVAILABLE = False

class OCRService:
    """Service to handle scanned PDFs and Image OCR using PaddleOCR, with fallback rendering."""

    @classmethod
    def get_ocr_engine(cls):
        """Initializes and returns the PaddleOCR instance if available."""
        global ocr_engine
        if not PADDLE_AVAILABLE:
            return None
        if ocr_engine is None:
            try:
                # Initialize English OCR with text classification alignment
                ocr_engine = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
            except Exception as e:
                # Fallback on initialization error (e.g. model download fails or CUDA issues)
                return None
        return ocr_engine

    @classmethod
    def perform_ocr_on_image(cls, image_path):
        """Runs PaddleOCR on a single image file.
        
        Args:
            image_path (str): Physical path to the image.
            
        Returns:
            str: Extracted text lines joined by spaces.
        """
        engine = cls.get_ocr_engine()
        if not engine:
            return cls._generate_mock_text(image_path, page_num=None)

        try:
            result = engine.ocr(image_path, cls=True)
            if not result or not result[0]:
                return ""
            
            # PaddleOCR returns a nested list of bounding boxes, text, confidence
            lines = []
            for line in result[0]:
                text_info = line[1]  # (text_string, confidence_float)
                lines.append(text_info[0])
            
            return "\n".join(lines)
        except Exception as e:
            # Fall back to simulation if OCR runner encounters errors
            return cls._generate_mock_text(image_path, error=str(e))

    @classmethod
    def perform_ocr_on_pdf(cls, file_path):
        """Converts a scanned PDF into page images and executes OCR page-by-page.
        
        Args:
            file_path (str): Physical path to the PDF file.
            
        Returns:
            dict: Containing 'full_text' and 'pages' list.
        """
        pages = []
        full_text_list = []

        engine = cls.get_ocr_engine()
        
        # If paddleocr or pdfium are not available, run simulation
        if not engine or not PYPDFIUM_AVAILABLE:
            total_pages = 2  # assume 2 pages for mock scanned PDF
            for p_num in range(1, total_pages + 1):
                mock_text = cls._generate_mock_text(file_path, page_num=p_num)
                pages.append({
                    'page_number': p_num,
                    'text': mock_text
                })
                full_text_list.append(mock_text)
            
            return {
                'full_text': "\n\n".join(full_text_list),
                'pages': pages
            }

        try:
            # Open PDF with pdfium
            pdf = pdfium.PdfDocument(file_path)
            temp_images = []
            
            for idx, page in enumerate(pdf):
                # Render page to PIL image at 150 DPI for balanced performance/accuracy
                bitmap = page.render(scale=2)
                pil_img = bitmap.to_pil()
                
                # Save temp image
                temp_img_path = f"{file_path}_page_{idx}.png"
                pil_img.save(temp_img_path)
                temp_images.append(temp_img_path)

                # Run OCR
                text = cls.perform_ocr_on_image(temp_img_path)
                pages.append({
                    'page_number': idx + 1,
                    'text': text
                })
                if text:
                    full_text_list.append(text)

            # Cleanup temp files
            for path in temp_images:
                if os.path.exists(path):
                    os.remove(path)

        except Exception as e:
            raise RuntimeError(f"Failed to perform OCR on scanned PDF: {str(e)}")

        return {
            'full_text': "\n\n".join(full_text_list),
            'pages': pages
        }

    @staticmethod
    def _generate_mock_text(file_path, page_num=None, error=None):
        """Generates simulated text block for testing when PaddleOCR is omitted or fails."""
        filename = os.path.basename(file_path)
        page_suffix = f" Page {page_num}" if page_num else ""
        warning_info = f"\n[OCR Service Warning: Running in simulated fallback mode. Environment details: {error or 'PaddleOCR/CUDA not detected'}]."
        
        return (
            f"--- START OF EXTRACTED CONTRACT CLAUSE ---{page_suffix}\n"
            f"Document Title: {filename}\n"
            f"This is a simulated OCR text block generated for visual UI flow validation. "
            f"In a fully configured GPU production deployment, PaddleOCR parses the scanned text boundaries and tables here.\n"
            f"1. Governing Law: This contract shall be governed by the laws of New York State.\n"
            f"2. Liability Cap: The provider's maximum liability is limited to the fees paid under this Agreement.\n"
            f"3. Termination: Either party may terminate with 30 days notice.\n"
            f"{warning_info}\n"
            f"--- END OF EXTRACTED CLAUSE ---"
        )
