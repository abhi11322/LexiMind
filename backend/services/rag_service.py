import time
from datetime import datetime
from backend.models import db, ChatHistory, Document, DocumentChunk
from backend.services.vector_service import VectorDBService
from backend.services.llm_service import LLMService

class RAGService:
    """Orchestrator for the Retrieval-Augmented Generation (RAG) pipeline."""

    @staticmethod
    def orchestrate_query(query, doc_id, user_id, top_k=4):
        """
        Orchestrates semantic retrieval, prompt construction, LLM grounding,
        and database serialization based on query intent.
        """
        start_overall = time.time()
        
        # 1. Fetch Document and check authorization
        doc = Document.query.filter_by(id=doc_id, user_id=user_id).first()
        if not doc:
            raise ValueError("Document not found or unauthorized access.")

        # 2. Determine Query Intent
        intent = LLMService.classify_intent(query)
        print(f"Classified query intent: {intent}")

        # Set default metrics
        retrieval_latency = 0.0
        llm_latency = 0.0
        prompt_tokens = 0
        completion_tokens = 0
        model_used = "gemini-2.5-flash"
        max_score = 0.0
        collection_name = None
        refusal_msg = "I am sorry, but the retrieved contract context does not contain information to answer this question."

        if intent == "UNCLEAR_QUERY":
            answer = "I am not sure what information you are looking for. You can ask me to summarize the document, explain a clause, identify risks, or answer questions about the contract."
            confidence = "High"
            citations = []
            selected_chunks = []
            model_used = "predefined-unclear-response"

        elif intent == "SMALL_TALK":
            system_instruction = (
                "You are a friendly, professional legal AI assistant specializing in contract intelligence.\n"
                "Respond to the user's greeting or pleasantry in a warm, professional, and conversational manner.\n"
                "Let them know you are ready to help them analyze the uploaded contract.\n\n"
                "You must return your response as a single valid JSON object. The JSON schema must be exactly:\n"
                "{\n"
                '  "answer": "Your friendly, professional greeting response.",\n'
                '  "citations": [],\n'
                '  "confidence": "High"\n'
                "}"
            )
            user_prompt = f"User greeting: '{query}'\nRespond warm and concisely as a JSON object."
            
            llm_start = time.time()
            llm_res = LLMService.generate_response(
                prompt=user_prompt,
                system_instruction=system_instruction,
                query=query,
                chunks=[]
            )
            llm_latency = int((time.time() - llm_start) * 1000)
            
            answer = llm_res["answer"]
            confidence = "High"
            citations = []
            selected_chunks = []
            model_used = llm_res["model_used"]
            prompt_tokens = llm_res["prompt_tokens"]
            completion_tokens = llm_res["completion_tokens"]
 
        elif intent == "CAPABILITY_QUERY":
            answer = (
                "I can help you analyze the uploaded contract by:\n"
                "* answering questions about clauses\n"
                "* summarizing sections\n"
                "* identifying obligations\n"
                "* finding risks and red flags\n"
                "* explaining legal terms\n"
                "* locating specific information with citations"
            )
            confidence = "High"
            citations = []
            selected_chunks = []
            model_used = "predefined-capability-response"
 
        elif intent == "DOCUMENT_SUMMARY":
            db_chunks = DocumentChunk.query.filter_by(document_id=doc_id).order_by(DocumentChunk.chunk_index.asc()).limit(25).all()
            if not db_chunks:
                answer = "I am sorry, but the contract text has not been extracted or chunked yet. Please start OCR extraction first."
                confidence = "Low"
                citations = []
                selected_chunks = []
            else:
                selected_chunks = []
                for c in db_chunks:
                    selected_chunks.append({
                        "chunk_id": c.id,
                        "content": c.content,
                        "score": 1.0,
                        "metadata": {
                            "section_title": c.section_title or "General",
                            "page_number": c.page_number or 1,
                            "chunk_index": c.chunk_index
                        },
                        "debugging": {
                            "point_id": c.vector_id or "local-sqlite-chunk"
                        }
                    })
                
                context_str = ""
                for i, chunk in enumerate(selected_chunks):
                    sec_title = chunk["metadata"]["section_title"] or "General"
                    page_num = chunk["metadata"]["page_number"] or 1
                    context_str += f"--- Chunk {i+1} | Section: {sec_title} | Page: {page_num} ---\n"
                    context_str += f"{chunk['content']}\n\n"
                
                system_instruction = (
                    "You are an expert contract lawyer. Generate a high-quality, natural language executive summary of the contract.\n"
                    "Your summary MUST be exactly 3 to 5 concise paragraphs and explain:\n"
                    "1. The document's purpose (e.g., residential lease agreement, dates, and signing parties).\n"
                    "2. The major responsibilities of each party.\n"
                    "3. Key financial obligations (e.g., base rent, security deposit details).\n"
                    "4. Important penalties, fees, and restrictions (e.g., late payment charges, pet policies, cleaning fees).\n\n"
                    "Do NOT simply list chunk topics or output bullet points for the summary body text. Use professional, flowing natural language.\n"
                    "You must return your response as a single valid JSON object. The JSON schema must be exactly:\n"
                    "{\n"
                    '  "answer": "Your 3-5 paragraph markdown-formatted executive summary.",\n'
                    '  "citations": [\n'
                    '    {\n'
                    '      "section_title": "Section title supporting a summarized fact.",\n'
                    '      "page_number": 1,\n'
                    '      "source_quote": "Supporting text verbatim snippet."\n'
                    '    }\n'
                    '  ],\n'
                    '  "confidence": "High"\n'
                    "}"
                )
                user_prompt = (
                    f"Contract Context:\n{context_str}\n\n"
                    f"User Question: {query}\n"
                    f"Please output a valid JSON object containing the contract summary and relevant citations."
                )
 
                llm_start = time.time()
                fallback_chunks = []
                for c in selected_chunks:
                    fallback_chunks.append({
                        "id": c["chunk_id"],
                        "section_title": c["metadata"]["section_title"],
                        "page_number": c["metadata"]["page_number"],
                        "content": c["content"]
                    })
                llm_res = LLMService.generate_response(
                    prompt=user_prompt,
                    system_instruction=system_instruction,
                    query=query,
                    chunks=fallback_chunks
                )
                llm_latency = int((time.time() - llm_start) * 1000)
                
                answer = llm_res["answer"]
                confidence = llm_res.get("confidence", "High")
                model_used = llm_res["model_used"]
                prompt_tokens = llm_res["prompt_tokens"]
                completion_tokens = llm_res["completion_tokens"]
 
        elif intent == "CONTRACT_ANALYSIS":
            db_chunks = DocumentChunk.query.filter_by(document_id=doc_id).order_by(DocumentChunk.chunk_index.asc()).limit(25).all()
            if not db_chunks:
                answer = "I am sorry, but the contract text has not been extracted or chunked yet. Please start OCR extraction first."
                confidence = "Low"
                citations = []
                selected_chunks = []
            else:
                selected_chunks = []
                for c in db_chunks:
                    selected_chunks.append({
                        "chunk_id": c.id,
                        "content": c.content,
                        "score": 1.0,
                        "metadata": {
                            "section_title": c.section_title or "General",
                            "page_number": c.page_number or 1,
                            "chunk_index": c.chunk_index
                        },
                        "debugging": {
                            "point_id": c.vector_id or "local-sqlite-chunk"
                        }
                    })
                
                context_str = ""
                for i, chunk in enumerate(selected_chunks):
                    sec_title = chunk["metadata"]["section_title"] or "General"
                    page_num = chunk["metadata"]["page_number"] or 1
                    context_str += f"--- Chunk {i+1} | Section: {sec_title} | Page: {page_num} ---\n"
                    context_str += f"{chunk['content']}\n\n"
                
                system_instruction = (
                    "You are a senior contract compliance attorney. Review the contract context and perform a risk assessment.\n"
                    "Never assume a clause is missing. Only report findings under exactly these three headers using markdown formatting:\n\n"
                    "### Detected Risks\n"
                    "- [Risk detail with clear explanation and reference]\n\n"
                    "### Potential Risks\n"
                    "- [Potential risk detail with explanation]\n\n"
                    "### Clauses Not Detected In Retrieved Context\n"
                    "- [Name of the clause (e.g. Force Majeure, Indemnification)]: Not detected in available document content.\n\n"
                    "Do NOT include any other headers. Use the exact phrase 'Not detected in available document content' for any clauses not found.\n"
                    "You must return your response as a single valid JSON object. The JSON schema must be exactly:\n"
                    "{\n"
                    '  "answer": "Your markdown-formatted risk assessment categorized as instructed above.",\n'
                    '  "citations": [\n'
                    '    {\n'
                    '      "section_title": "The exact section title containing the risk.",\n'
                    '      "page_number": 1,\n'
                    '      "source_quote": "Verbatim supporting quote."\n'
                    '    }\n'
                    '  ],\n'
                    '  "confidence": "High"\n'
                    "}"
                )
                user_prompt = (
                    f"Contract Context:\n{context_str}\n\n"
                    f"User Question: {query}\n"
                    f"Analyze this contract and identify issues, outputting the response in the specified valid JSON format."
                )
 
                llm_start = time.time()
                fallback_chunks = []
                for c in selected_chunks:
                    fallback_chunks.append({
                        "id": c["chunk_id"],
                        "section_title": c["metadata"]["section_title"],
                        "page_number": c["metadata"]["page_number"],
                        "content": c["content"]
                    })
                llm_res = LLMService.generate_response(
                    prompt=user_prompt,
                    system_instruction=system_instruction,
                    query=query,
                    chunks=fallback_chunks
                )
                llm_latency = int((time.time() - llm_start) * 1000)
                
                answer = llm_res["answer"]
                confidence = llm_res.get("confidence", "High")
                model_used = llm_res["model_used"]
                prompt_tokens = llm_res["prompt_tokens"]
                completion_tokens = llm_res["completion_tokens"]
 
        else: # DOCUMENT_QA
            # 2. Rewrite query to be retrieval-friendly
            retrieval_query = LLMService.rewrite_query(query)
            if retrieval_query != query:
                print(f"Rewrote query: '{query}' -> '{retrieval_query}'")
                
            # Perform Qdrant Semantic Search using the rewritten query
            search_res = VectorDBService.semantic_search(retrieval_query, document_id=doc_id, top_k=top_k)
            hits = search_res.get("results", [])
            
            # Auto-recovery
            if not hits:
                db_chunks_count = DocumentChunk.query.filter_by(document_id=doc_id).count()
                if db_chunks_count > 0:
                    try:
                        VectorDBService.upsert_document_chunks(doc_id)
                        # Re-run search
                        search_res = VectorDBService.semantic_search(retrieval_query, document_id=doc_id, top_k=top_k)
                        hits = search_res.get("results", [])
                    except Exception as e:
                        print(f"Auto-recovery indexing failed: {e}")
 
            retrieval_latency = search_res.get("debugging", {}).get("retrieval_latency_ms", 0.0)
            collection_name = search_res.get("debugging", {}).get("collection_name")
            max_score = max([hit["score"] for hit in hits]) if hits else 0.0
            
            # Determine initial confidence classification (will be recalibrated after citations)
            confidence = "Low"
 
            # Apply Threshold for unsupported query
            if not hits or max_score < 0.35:
                latency_overall = int((time.time() - start_overall) * 1000)
                
                # Save to database and return
                user_msg = ChatHistory(user_id=user_id, document_id=doc_id, sender='user', message=query, citations=[])
                db.session.add(user_msg)
                assistant_msg = ChatHistory(user_id=user_id, document_id=doc_id, sender='assistant', message=refusal_msg, citations=[])
                db.session.add(assistant_msg)
                db.session.commit()
                
                return {
                    "answer": refusal_msg,
                    "retrieved_chunks": [],
                    "citations": [],
                    "confidence": "Low",
                    "debugging": {
                        "retrieval_latency_ms": retrieval_latency,
                        "llm_latency_ms": 0.0,
                        "total_latency_ms": latency_overall,
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "collection": collection_name,
                        "max_score": max_score
                    }
                }
 
            # Prepare selected chunks
            selected_chunks = []
            accumulated_chars = 0
            max_chars = 12000
            for hit in hits:
                content = hit["content"]
                if accumulated_chars + len(content) > max_chars:
                    remaining_budget = max_chars - accumulated_chars
                    if remaining_budget > 100:
                        truncated_content = content[:remaining_budget] + " ... [TRUNCATED]"
                        hit_copy = dict(hit)
                        hit_copy["content"] = truncated_content
                        selected_chunks.append(hit_copy)
                        accumulated_chars += len(truncated_content)
                    break
                else:
                    selected_chunks.append(hit)
                    accumulated_chars += len(content)
 
            # Fetch Chat History (Recent 5 messages)
            history_msgs = ChatHistory.query.filter_by(
                user_id=user_id, 
                document_id=doc_id
            ).order_by(ChatHistory.created_at.desc()).limit(5).all()
            history_msgs = list(reversed(history_msgs))
 
            history_str = ""
            for h_msg in history_msgs:
                role = "User" if h_msg.sender == 'user' else "Assistant"
                history_str += f"{role}: {h_msg.message}\n"
 
            # Build Context String
            context_str = ""
            for i, chunk in enumerate(selected_chunks):
                sec_title = chunk["metadata"]["section_title"] or "General"
                page_num = chunk["metadata"]["page_number"] or 1
                context_str += f"--- Chunk {i+1} | Section: {sec_title} | Page: {page_num} ---\n"
                context_str += f"{chunk['content']}\n\n"
 
            system_instruction = (
                "You are a professional legal AI assistant specializing in contract intelligence.\n"
                "Analyze the retrieved contract context and recent chat history to answer the user's query.\n"
                "Strictly follow these response guidelines to build the 'answer' field:\n"
                "1. Generate the direct answer first in the very first sentence.\n"
                "2. Provide supporting explanation second (1-2 sentences summarizing relevant details).\n"
                "3. Provide the citation page number suffix third, exactly at the end of the text (e.g., '[Page 1]' or '[Page 3]').\n"
                "4. Do NOT use robotic preamble phrases like 'According to Section', 'Based on the document', 'The retrieved context indicates', or similar.\n"
                "5. Preserve factual accuracy and never add information or assumptions not present in the retrieved context.\n"
                "6. If the retrieved context does not contain the answer, you must state exactly: "
                "'I am sorry, but the retrieved contract context does not contain information to answer this question.'\n\n"
                "You must return your response as a single valid JSON object. The JSON schema must be exactly:\n"
                "{\n"
                '  "answer": "Your response matching the above guidelines (Direct Answer. Explanation. [Page X])",\n'
                '  "citations": [\n'
                '    {\n'
                '      "section_title": "The exact section or clause title supporting this answer.",\n'
                '      "page_number": 1,\n'
                '      "source_quote": "A short verbatim snippet of text from the context."\n'
                '    }\n'
                '  ],\n'
                '  "confidence": "High|Medium|Low"\n'
                "}"
            )
 
            user_prompt = (
                f"Retrieved Contract Context:\n"
                f"{context_str}\n"
                f"Recent Chat History:\n"
                f"{history_str}\n"
                f"User Question: {query}\n"
                f"Please output a valid JSON object answering the user question using only the context above."
            )
 
            llm_start = time.time()
            fallback_chunks = []
            for c in selected_chunks:
                fallback_chunks.append({
                    "id": c["chunk_id"],
                    "section_title": c["metadata"]["section_title"],
                    "page_number": c["metadata"]["page_number"],
                    "content": c["content"]
                })
 
            llm_res = LLMService.generate_response(
                prompt=user_prompt,
                system_instruction=system_instruction,
                query=query,
                chunks=fallback_chunks
            )
            llm_latency = int((time.time() - llm_start) * 1000)
            
            answer = llm_res["answer"]
            model_used = llm_res["model_used"]
            prompt_tokens = llm_res["prompt_tokens"]
            completion_tokens = llm_res["completion_tokens"]
 
            if refusal_msg.lower() in answer.lower() or "not contain information" in answer.lower():
                answer = refusal_msg
                selected_chunks = []
                confidence = "Low"
            else:
                confidence = llm_res.get("confidence", confidence)
 
        # 8. Compile Grounded Citations mapping
        citations = []
        unique_cites = set()
        llm_citations = llm_res.get("llm_citations", []) if 'llm_res' in locals() else []
        
        for cite in llm_citations:
            cite_section = cite.get("section_title", "").strip()
            cite_page = cite.get("page_number")
            
            matched_chunk = None
            for chunk in selected_chunks:
                chunk_section = chunk["metadata"].get("section_title", "") or ""
                chunk_page = chunk["metadata"].get("page_number")
                if chunk_page == cite_page and (cite_section.lower() in chunk_section.lower() or chunk_section.lower() in cite_section.lower()):
                    matched_chunk = chunk
                    break
                    
            if not matched_chunk and cite_page is not None:
                for chunk in selected_chunks:
                    chunk_page = chunk["metadata"].get("page_number")
                    if chunk_page == cite_page:
                        matched_chunk = chunk
                        break
                        
            if not matched_chunk and cite_section:
                for chunk in selected_chunks:
                    chunk_section = chunk["metadata"].get("section_title", "") or ""
                    if cite_section.lower() in chunk_section.lower() or chunk_section.lower() in cite_section.lower():
                        matched_chunk = chunk
                        break
                        
            if not matched_chunk and selected_chunks:
                matched_chunk = selected_chunks[0]
                
            if matched_chunk:
                sec_title = matched_chunk["metadata"]["section_title"] or "General"
                page_num = matched_chunk["metadata"]["page_number"] or 1
                content_preview = matched_chunk["content"][:150] + "..." if len(matched_chunk["content"]) > 150 else matched_chunk["content"]
                
                mention_key = f"{sec_title}-{page_num}"
                if mention_key not in unique_cites:
                    citations.append({
                        "chunk_id": matched_chunk["chunk_id"],
                        "section_title": sec_title,
                        "page_number": page_num,
                        "content_preview": content_preview,
                        "score": matched_chunk["score"]
                    })
                    unique_cites.add(mention_key)
 
        if not citations and answer != refusal_msg and intent not in ["SMALL_TALK", "CAPABILITY_QUERY", "UNCLEAR_QUERY"]:
            for chunk in selected_chunks:
                sec_title = chunk["metadata"]["section_title"] or "General"
                page_num = chunk["metadata"]["page_number"] or 1
                content_preview = chunk["content"][:150] + "..." if len(chunk["content"]) > 150 else chunk["content"]
                
                mention_key = f"{sec_title}-{page_num}"
                if mention_key not in unique_cites:
                    if (sec_title.lower() in answer.lower() or 
                        f"page {page_num}" in answer.lower() or 
                        not llm_citations):
                        citations.append({
                            "chunk_id": chunk["chunk_id"],
                            "section_title": sec_title,
                            "page_number": page_num,
                            "content_preview": content_preview,
                            "score": chunk["score"]
                        })
                        unique_cites.add(mention_key)
 
        # Recalibrate confidence score dynamically for DOCUMENT_QA
        if intent == "DOCUMENT_QA" and answer != refusal_msg:
            chunk_count = len(selected_chunks)
            citation_count = len(citations)
            
            if max_score < 0.40:
                confidence = "Low"
            elif chunk_count <= 1 and max_score < 0.65:
                confidence = "Low"
            elif max_score >= 0.70 and chunk_count >= 2 and citation_count >= 1:
                confidence = "High"
            elif max_score >= 0.55 and chunk_count >= 1:
                confidence = "Medium"
            else:
                confidence = "Low"

        # 9. Persist History in SQLite
        try:
            user_msg = ChatHistory(user_id=user_id, document_id=doc_id, sender='user', message=query, citations=[])
            db.session.add(user_msg)
            assistant_msg = ChatHistory(user_id=user_id, document_id=doc_id, sender='assistant', message=answer, citations=citations)
            db.session.add(assistant_msg)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Error persisting chat history: {e}")

        # 10. Compile final response metrics
        total_latency = int((time.time() - start_overall) * 1000)

        return {
            "answer": answer,
            "retrieved_chunks": [
                {
                    "chunk_id": c["chunk_id"],
                    "content": c["content"],
                    "score": c["score"],
                    "section_title": c["metadata"]["section_title"],
                    "page_number": c["metadata"]["page_number"],
                    "point_id": c["debugging"]["point_id"]
                } for c in selected_chunks
            ],
            "citations": citations,
            "confidence": confidence,
            "debugging": {
                "retrieval_latency_ms": retrieval_latency,
                "llm_latency_ms": llm_latency,
                "total_latency_ms": total_latency,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "model_used": model_used,
                "collection": collection_name,
                "max_score": max_score
            }
        }
