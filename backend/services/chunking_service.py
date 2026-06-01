import re

class ChunkingService:
    """Service to split preprocessed contract text into semantic, section-aware chunks."""

    # Standard regex to detect legal headings (e.g. "Section 1. Liability", "Article II: Confidentiality", "12. GOVERNING LAW")
    SECTION_HEADER_PATTERN = re.compile(
        r'^\s*(?:(?:Section|SECTION|Article|ARTICLE|Clause|CLAUSE)\s+(?:\d+|[IVXLCDM]+)(?:\.\d+)*[:.-]?\s*\w+'
        r'|(?:\d+)\.\s*[A-Z][A-Z\s,]+)$'
    )

    @staticmethod
    def estimate_tokens(text):
        """Estimates token count for a text string (roughly 1 word = 1.3 tokens)."""
        words = len(text.split())
        return int(words * 1.3)

    @classmethod
    def detect_section_title(cls, text):
        """Checks if a string represents a section header, returning it if so."""
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        if not lines:
            return None
        # Check first line of the block
        first_line = lines[0]
        if cls.SECTION_HEADER_PATTERN.match(first_line) or (len(first_line) < 100 and first_line.isupper() and any(c.isdigit() for c in first_line)):
            return first_line[:200]  # Cap length
        return None

    @classmethod
    def semantic_chunking(cls, text, target_chunk_tokens=400, overlap_tokens=80, page_number=1):
        """Splits text semantically using paragraph/sentence-level grouping.
        
        Args:
            text (str): Preprocessed raw contract text.
            target_chunk_tokens (int): Ideal token limit per chunk (target: 300 - 500).
            overlap_tokens (int): Overlap size (target: 50 - 100).
            page_number (int): The page number associated with the text.
            
        Returns:
            list of dict: List of chunks containing text, index, page_num, section_title, and token_count.
        """
        if not text:
            return []

        # Split document by paragraphs
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_paragraphs = []
        current_tokens = 0
        current_section = "General / Preamble"
        chunk_index = 0
        
        for p in paragraphs:
            # Check for section header transitions
            detected_section = cls.detect_section_title(p)
            if detected_section:
                current_section = detected_section

            p_tokens = cls.estimate_tokens(p)

            # If a single paragraph is extremely large, split it into sentences
            if p_tokens > target_chunk_tokens:
                # Flush existing chunk before processing giant paragraph
                if current_paragraphs:
                    chunk_text = "\n\n".join(current_paragraphs)
                    chunks.append({
                        'chunk_index': chunk_index,
                        'content': chunk_text,
                        'section_title': current_section,
                        'token_count': current_tokens,
                        'page_number': page_number
                    })
                    chunk_index += 1
                    current_paragraphs = []
                    current_tokens = 0

                # Split paragraph into sentences
                sentences = re.split(r'(?<=[.!?])\s+', p)
                current_sentences = []
                current_sentence_tokens = 0

                for s in sentences:
                    s_tokens = cls.estimate_tokens(s)
                    if current_sentence_tokens + s_tokens > target_chunk_tokens:
                        if current_sentences:
                            chunks.append({
                                'chunk_index': chunk_index,
                                'content': " ".join(current_sentences),
                                'section_title': current_section,
                                'token_count': current_sentence_tokens,
                                'page_number': page_number
                            })
                            chunk_index += 1
                        
                        # Apply overlap by keeping last sentences
                        overlap_s = []
                        overlap_s_tok = 0
                        for os_item in reversed(current_sentences):
                            os_tok = cls.estimate_tokens(os_item)
                            if overlap_s_tok + os_tok <= overlap_tokens:
                                overlap_s.insert(0, os_item)
                                overlap_s_tok += os_tok
                            else:
                                break
                        current_sentences = overlap_s + [s]
                        current_sentence_tokens = overlap_s_tok + s_tokens
                    else:
                        current_sentences.append(s)
                        current_sentence_tokens += s_tokens

                if current_sentences:
                    current_paragraphs = [" ".join(current_sentences)]
                    current_tokens = current_sentence_tokens
            
            # Normal paragraph grouping
            elif current_tokens + p_tokens > target_chunk_tokens:
                # Flush active paragraphs to chunk
                chunk_text = "\n\n".join(current_paragraphs)
                chunks.append({
                    'chunk_index': chunk_index,
                    'content': chunk_text,
                    'section_title': current_section,
                    'token_count': current_tokens,
                    'page_number': page_number
                })
                chunk_index += 1

                # Apply overlap by taking trailing paragraphs
                overlap_p = []
                overlap_p_tok = 0
                for op_item in reversed(current_paragraphs):
                    op_tok = cls.estimate_tokens(op_item)
                    if overlap_p_tok + op_tok <= overlap_tokens:
                        overlap_p.insert(0, op_item)
                        overlap_p_tok += op_tok
                    else:
                        break

                current_paragraphs = overlap_p + [p]
                current_tokens = overlap_p_tok + p_tokens
            else:
                current_paragraphs.append(p)
                current_tokens += p_tokens

        # Flush final chunk
        if current_paragraphs:
            chunk_text = "\n\n".join(current_paragraphs)
            chunks.append({
                'chunk_index': chunk_index,
                'content': chunk_text,
                'section_title': current_section,
                'token_count': current_tokens,
                'page_number': page_number
            })

        return chunks

