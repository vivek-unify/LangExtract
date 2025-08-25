import re
from typing import List, Dict, Tuple, Optional
import langextract as lx
import google.generativeai as genai
import os


class DocumentChunker:
    """Handles intelligent chunking of large documents for processing"""
    
    def __init__(self, chunk_size: int = 4000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_text(self, text: str, document_name: str = "") -> List[Dict]:
        """
        Split text into overlapping chunks with metadata
        
        Args:
            text: Input text to chunk
            document_name: Name of the document for tracking
            
        Returns:
            List of chunk dictionaries with metadata
        """
        if len(text) <= self.chunk_size:
            return [{
                'text': text,
                'chunk_id': 0,
                'document_name': document_name,
                'start_pos': 0,
                'end_pos': len(text),
                'total_chunks': 1
            }]
        
        chunks = []
        start = 0
        chunk_id = 0
        
        # Calculate total number of chunks
        total_chunks = max(1, (len(text) - self.overlap) // (self.chunk_size - self.overlap) + 1)
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            
            # Try to break at sentence boundaries for better context
            if end < len(text):
                # Look for sentence endings within the last 200 characters
                sentence_endings = ['.', '!', '?', '\n\n']
                best_break = end
                
                for i in range(max(0, end - 200), end):
                    if text[i] in sentence_endings and i > start + self.chunk_size // 2:
                        best_break = i + 1
                        break
                
                end = best_break
            
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    'text': chunk_text,
                    'chunk_id': chunk_id,
                    'document_name': document_name,
                    'start_pos': start,
                    'end_pos': end,
                    'total_chunks': total_chunks
                })
                chunk_id += 1
            
            # Move start position with overlap
            if end >= len(text):
                break
            start = end - self.overlap
        
        return chunks
    
    def chunk_multiple_documents(self, documents: Dict[str, str]) -> List[Dict]:
        """
        Chunk multiple documents and combine them
        
        Args:
            documents: Dictionary of {doc_id: {filename, content}}
            
        Returns:
            List of all chunks from all documents
        """
        all_chunks = []
        
        for doc_id, doc_info in documents.items():
            doc_chunks = self.chunk_text(
                doc_info['content'], 
                f"{doc_info['filename']} ({doc_id})"
            )
            
            # Add document metadata to each chunk
            for chunk in doc_chunks:
                chunk['document_id'] = doc_id
                chunk['document_filename'] = doc_info['filename']
            
            all_chunks.extend(doc_chunks)
        
        return all_chunks


class ChunkedQueryProcessor:
    """Processes queries across chunked documents using LangExtract"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.chunker = DocumentChunker()
        self.query_count = 0
    
    async def process_query_with_chunks_cached(self, query: str, documents: Dict, cache_key: str) -> Tuple[str, List[Dict]]:
        """
        Process a query with chunk caching for improved performance
        """
        try:
            # Check if chunks are already cached for these documents
            global _chunks_cache
            
            if cache_key in _chunks_cache:
                print(f"✅ Using cached chunks for documents (cache key: {cache_key})")
                all_chunks = _chunks_cache[cache_key]
            else:
                print(f"🔄 Creating and caching new chunks (cache key: {cache_key})")
                # Step 1: Chunk all documents and cache them
                all_chunks = self.chunker.chunk_multiple_documents(documents)
                _chunks_cache[cache_key] = all_chunks
                print(f"💾 Cached {len(all_chunks)} chunks for future use")
            
            print(f"Using {len(all_chunks)} chunks from {len(documents)} documents")
            
            # Step 2: Find relevant chunks using similarity/keyword matching
            print(f"🔍 Finding relevant chunks for query: '{query}'")
            relevant_chunks = await self._find_relevant_chunks(query, all_chunks)
            print(f"Found {len(relevant_chunks)} relevant chunks")
            
            # Step 3: Process relevant chunks with improved LangExtract stability
            self.query_count += 1
            
            if relevant_chunks:
                print(f"🧠 Processing {len(relevant_chunks)} relevant chunks with LangExtract (query #{self.query_count})")
                import asyncio
                try:
                    # Use timeout but try to keep LangExtract working for all queries
                    response = await asyncio.wait_for(
                        self._process_chunks_with_langextract(query, relevant_chunks),
                        timeout=45.0  # Reasonable timeout with improved stability
                    )
                    print(f"✅ LangExtract processing completed successfully")
                except asyncio.TimeoutError:
                    print(f"⏰ LangExtract timed out after 45s, using fast mode for this query")
                    # Use faster processing as fallback for this specific query
                    combined_text = ""
                    for chunk in relevant_chunks[:3]:
                        combined_text += f"\n--- {chunk['document_filename']} ---\n{chunk['text']}"
                    response = await self._fast_direct_api(query, combined_text)
                except Exception as e:
                    print(f"❌ LangExtract failed: {e} - using fast mode for this query")
                    combined_text = ""
                    for chunk in relevant_chunks[:3]:
                        combined_text += f"\n--- {chunk['document_filename']} ---\n{chunk['text']}"
                    response = await self._fast_direct_api(query, combined_text)
            else:
                print(f"❌ No relevant chunks found, using fallback with first 5 chunks")
                response = await self._fallback_processing(query, all_chunks[:5])  # Use first 5 chunks
            
            return response, relevant_chunks
            
        except Exception as e:
            print(f"Cached chunked processing error: {e}")
            # Fallback to direct processing
            return await self._direct_processing(query, documents)

    async def process_query_with_chunks(self, query: str, documents: Dict) -> Tuple[str, List[Dict]]:
        """
        Process a query across chunked documents
        
        Args:
            query: User's question
            documents: Dictionary of documents
            
        Returns:
            Tuple of (response_text, relevant_chunks)
        """
        try:
            # Step 1: Chunk all documents
            all_chunks = self.chunker.chunk_multiple_documents(documents)
            print(f"Created {len(all_chunks)} chunks from {len(documents)} documents")
            
            # Step 2: Find relevant chunks using similarity/keyword matching
            relevant_chunks = await self._find_relevant_chunks(query, all_chunks)
            print(f"Found {len(relevant_chunks)} relevant chunks")
            
            # Step 3: Process relevant chunks with LangExtract
            if relevant_chunks:
                response = await self._process_chunks_with_langextract(query, relevant_chunks)
            else:
                response = await self._fallback_processing(query, all_chunks[:5])  # Use first 5 chunks
            
            return response, relevant_chunks
            
        except Exception as e:
            print(f"Chunked processing error: {e}")
            # Fallback to direct processing
            return await self._direct_processing(query, documents)
    
    async def _find_relevant_chunks(self, query: str, chunks: List[Dict]) -> List[Dict]:
        """Find chunks most relevant to the query using keyword matching"""
        # Simple keyword-based relevance scoring
        query_words = set(re.findall(r'\w+', query.lower()))
        
        scored_chunks = []
        for chunk in chunks:
            chunk_words = set(re.findall(r'\w+', chunk['text'].lower()))
            
            # Calculate simple relevance score
            common_words = query_words.intersection(chunk_words)
            score = len(common_words) + (len(common_words) / len(query_words) if query_words else 0)
            
            # Boost score for exact phrase matches
            if any(word in chunk['text'].lower() for word in query.lower().split()):
                score += 2
            
            if score > 0:
                chunk['relevance_score'] = score
                scored_chunks.append(chunk)
        
        # Sort by relevance and return top chunks
        scored_chunks.sort(key=lambda x: x['relevance_score'], reverse=True)
        return scored_chunks[:8]  # Top 8 most relevant chunks
    
    async def _process_chunks_with_langextract(self, query: str, chunks: List[Dict]) -> str:
        """Process selected chunks using LangExtract with improved stability"""
        try:
            # Combine relevant chunks with better text management
            combined_text = ""
            chunk_info = []
            
            for chunk in chunks:
                combined_text += f"\n\n--- {chunk['document_filename']} (Chunk {chunk['chunk_id'] + 1}/{chunk['total_chunks']}) ---\n"
                combined_text += chunk['text']
                chunk_info.append(f"{chunk['document_filename']} chunk {chunk['chunk_id'] + 1}")
            
            # Limit combined text size to prevent hanging
            if len(combined_text) > 15000:
                combined_text = combined_text[:15000]
                print(f"⚠️ Truncated text to 15000 characters to prevent hanging")
            
            # Create simple, effective examples for LangExtract
            examples = [
                lx.data.ExampleData(
                    text="The project requires React framework with TypeScript support and must be deployed on AWS infrastructure.",
                    extractions=[
                        lx.data.Extraction(
                            extraction_class="information",
                            extraction_text="React framework with TypeScript support, AWS deployment required",
                            attributes={
                                "framework": "React with TypeScript",
                                "deployment": "AWS infrastructure"
                            }
                        )
                    ]
                )
            ]
            
            # Process with LangExtract with improved stability
            print(f"Processing {len(combined_text)} characters with LangExtract...")
            
            try:
                print(f"Starting LangExtract with {len(combined_text)} characters")
                print(f"Using API key: {self.api_key[:10]}...")
                
                import time
                start_time = time.time()
                
                # Force a fresh import of langextract to avoid state issues
                import importlib
                import langextract as lx_fresh
                importlib.reload(lx_fresh)
                
                # Use more conservative parameters to prevent hanging
                result = lx_fresh.extract(
                    text_or_documents=combined_text,
                    prompt_description=f"Extract key information that answers: {query}",
                    examples=examples,
                    model_id="gemini-1.5-flash",
                    api_key=self.api_key,
                    temperature=0.1,
                    max_char_buffer=3000,  # Smaller buffer to prevent hanging
                    batch_length=1,  # Single batch to avoid concurrency issues
                    max_workers=1    # Single worker to prevent resource conflicts
                )
                
                elapsed = time.time() - start_time
                print(f"⏱️ LangExtract took {elapsed:.2f} seconds")
                print("LangExtract completed successfully")
                
                # Clean up variables to prevent memory issues
                del combined_text
                
            except Exception as langextract_error:
                error_msg = str(langextract_error)
                print(f"LangExtract failed with specific error: {error_msg}")
                
                # Handle rate limit specifically
                if "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
                    print("🚫 Rate limit detected - switching to efficient processing mode")
                    return await self._handle_rate_limit_fallback(query, chunks)
                
                import traceback
                print(f"LangExtract traceback: {traceback.format_exc()}")
                return await self._fallback_direct_api(query, combined_text)
            
            if hasattr(result, 'extractions') and result.extractions:
                print(f"Found {len(result.extractions)} extractions")
                # Process all extractions, not just the first one
                extracted_info = []
                for i, extraction in enumerate(result.extractions):
                    print(f"Processing extraction {i+1}: {extraction.extraction_text[:100]}...")
                    extracted_info.append(extraction.extraction_text)
                    
                    # Add source grounding information if available
                    if hasattr(extraction, 'char_start') and hasattr(extraction, 'char_end'):
                        start_pos = extraction.char_start
                        end_pos = extraction.char_end
                        source_text = combined_text[start_pos:end_pos]
                        if source_text and len(source_text) < 150:
                            extracted_info.append(f"*Source: \"{source_text[:100]}...\"*")
                
                response_text = "\n\n".join(extracted_info)
                response_text += f"\n\n*Analyzed sources: {', '.join(chunk_info[:3])}{'...' if len(chunk_info) > 3 else ''}*"
                print(f"Returning LangExtract response: {len(response_text)} characters")
                return response_text
            else:
                print("No extractions found in result, using fallback")
                print(f"Result object: {type(result)}, has extractions attr: {hasattr(result, 'extractions')}")
                if hasattr(result, 'extractions'):
                    print(f"Extractions list: {result.extractions}")
                return await self._fallback_direct_api(query, combined_text)
                
        except Exception as e:
            print(f"LangExtract chunk processing error: {e}")
            return await self._fallback_direct_api(query, combined_text)
    
    async def _fast_direct_api(self, query: str, text: str) -> str:
        """Ultra-fast direct API processing bypassing LangExtract"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            # Simplified prompt for faster processing
            prompt = f"Question: {query}\n\nDocuments: {text[:8000]}\n\nProvide a direct answer:"
            
            response = model.generate_content(prompt)
            return f"[Fast Mode] {response.text}"
            
        except Exception as e:
            return f"Error in fast processing: {str(e)}"

    async def _fallback_direct_api(self, query: str, text: str) -> str:
        """Fallback to direct Gemini API"""
        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            prompt = f"""
            Question: {query}
            
            Based on the following document chunks, provide a comprehensive answer:
            
            {text[:12000]}  # Limit for API
            
            Synthesize information from all provided chunks and provide a detailed response.
            """
            
            response = model.generate_content(prompt)
            return f"[Chunk Analysis] {response.text}"
            
        except Exception as e:
            return f"Error processing chunks: {str(e)}"
    
    async def _fallback_processing(self, query: str, chunks: List[Dict]) -> str:
        """Process when no relevant chunks found"""
        # Use first few chunks as fallback
        combined_text = ""
        for chunk in chunks[:3]:
            combined_text += f"\n--- {chunk['document_filename']} ---\n{chunk['text']}"
        
        return await self._fallback_direct_api(query, combined_text)
    
    async def _direct_processing(self, query: str, documents: Dict) -> Tuple[str, List]:
        """Direct processing fallback without chunking"""
        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            # Combine documents with size limit
            combined_text = ""
            doc_info = []
            
            for doc_id, doc_data in documents.items():
                text_snippet = doc_data['content'][:3000]  # Limit per document
                combined_text += f"\n\n--- {doc_data['filename']} ---\n{text_snippet}"
                doc_info.append(doc_data['filename'])
            
            prompt = f"""
            Question: {query}
            
            Documents: {combined_text}
            
            Provide a comprehensive answer based on the document content.
            """
            
            response = model.generate_content(prompt)
            return f"[Direct Processing] {response.text}", []
            
        except Exception as e:
            return f"Error in direct processing: {str(e)}", []


# Global cache for chunks to avoid reprocessing
_chunks_cache = {}

def clear_chunks_cache():
    """Clear the global chunks cache"""
    global _chunks_cache
    _chunks_cache.clear()
    print("🗑️ Cleared chunks cache")

# Utility function for main application
async def process_chunked_query(query: str, documents: Dict, api_key: str, use_cache: bool = True, cache_key: str = None) -> Tuple[str, List[Dict]]:
    """
    Main function to process queries with intelligent chunking and caching
    
    Args:
        query: User's question
        documents: Dictionary of uploaded documents
        api_key: API key for Gemini
        use_cache: Whether to use document chunking cache
        cache_key: Cache key for chunks (based on document hash)
        
    Returns:
        Tuple of (response_text, source_chunks)
    """
    processor = ChunkedQueryProcessor(api_key)
    
    if use_cache and cache_key:
        # Use cached processor with chunk caching
        return await processor.process_query_with_chunks_cached(query, documents, cache_key)
    else:
        # Original processing without cache
        return await processor.process_query_with_chunks(query, documents)