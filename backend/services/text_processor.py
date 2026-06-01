import re
import unicodedata

class TextProcessor:
    """Preprocesses raw extracted contract text for downstream indexing and chunking."""

    @staticmethod
    def clean_text(text):
        """Executes a full cleaning pipeline on the input text.
        
        Args:
            text (str): Raw extracted document text.
            
        Returns:
            str: Preprocessed, normalized text.
        """
        if not text:
            return ""

        # 1. Unicode Normalization (NFKC aligns compatibility characters)
        text = unicodedata.normalize('NFKC', text)

        # 2. Repair hyphenated line breaks (e.g., "agree-\nment" -> "agreement")
        text = re.sub(r'(\w+)-\n\s*(\w+)', r'\1\2', text)

        # 3. Clean up common OCR artifacts (e.g., weird characters or stray lines)
        text = re.sub(r'[\|_~•\u2022]', '', text)

        # 4. Remove obvious page footers/headers (e.g., "Page 1 of 5", "Confidential Agreement")
        # We target lines containing only numbers or standard header tags
        text = re.sub(r'(?m)^\s*(Page|PAGE)\s+\d+\s*(of|OF)?\s*\d*\s*$', '', text)
        text = re.sub(r'(?m)^\s*\d+\s*$', '', text)  # standalone page numbers

        # 5. Clean whitespace & normalize spacing
        # Replace multiple spaces with a single space, maintaining line integrity
        text = re.sub(r'[ \t]+', ' ', text)

        # 6. Normalize newlines: limit consecutive newlines to maximum of 2 (paragraph break)
        text = re.sub(r'\n\s*\n', '\n\n', text)

        # 7. Remove leading/trailing spaces per line
        text = "\n".join([line.strip() for line in text.split("\n")])

        return text.strip()
