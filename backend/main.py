from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
import tempfile
from typing import List, Optional
from dotenv import load_dotenv
import langextract as lx
from file_processor import process_uploaded_file, get_supported_file_types, is_file_supported
from chunking_processor import process_chunked_query, clear_chunks_cache
from drive_integration import process_drive_url, is_drive_url

# Load environment variables
load_dotenv()

app = FastAPI(title="Document Analysis API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatMessage(BaseModel):
    message: str
    context: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    sources: Optional[List[dict]] = None

class DriveUrlRequest(BaseModel):
    drive_url: str

# Store uploaded documents in memory for demo
uploaded_documents = {}

# Cache for processed chunks and results
document_chunks_cache = {}
query_results_cache = {}

class DocumentInfo(BaseModel):
    id: str
    filename: str
    content: str
    metadata: dict
    upload_timestamp: str

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload and process a single document with support for multiple file types"""
    try:
        # Read file content
        file_content = await file.read()
        
        # Check if file type is supported
        if not is_file_supported(file.filename, file_content):
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file type. Supported types: {list(get_supported_file_types().keys())}"
            )
        
        # Extract text content using file processor
        try:
            text_content, metadata = process_uploaded_file(file.filename, file_content)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Error extracting text: {str(e)}")
        
        # Store document info
        from datetime import datetime
        doc_id = f"doc_{len(uploaded_documents) + 1}"
        
        doc_info = {
            "id": doc_id,
            "filename": file.filename,
            "content": text_content,
            "metadata": metadata,
            "upload_timestamp": datetime.now().isoformat()
        }
        
        uploaded_documents[doc_id] = doc_info
        
        return JSONResponse({
            "message": f"File '{file.filename}' processed successfully",
            "document_id": doc_id,
            "file_type": metadata.get('mime_type', 'unknown'),
            "content_length": len(text_content),
            "word_count": metadata.get('word_count', 0),
            "metadata": metadata
        })
    
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/upload-drive")
async def upload_from_drive(request: DriveUrlRequest):
    """Upload and process documents from Google Drive URL"""
    try:
        if not is_drive_url(request.drive_url):
            raise HTTPException(status_code=400, detail="Invalid Google Drive URL")
        
        # Clear existing documents first (optional - you can remove this if you want to keep them)
        global uploaded_documents, document_chunks_cache, query_results_cache
        uploaded_documents.clear()
        document_chunks_cache.clear()
        query_results_cache.clear()
        clear_chunks_cache()  # Clear the chunking cache too
        
        print(f"Processing Drive URL: {request.drive_url}")
        
        # Process the Drive URL
        processed_documents, errors = await process_drive_url(request.drive_url)
        
        if not processed_documents and errors:
            raise HTTPException(
                status_code=400, 
                detail=f"Failed to process Drive URL: {'; '.join(errors)}"
            )
        
        # Store processed documents
        from datetime import datetime
        successful_uploads = []
        
        for doc_data in processed_documents:
            doc_id = f"drive_doc_{len(uploaded_documents) + 1}"
            
            doc_info = {
                "id": doc_id,
                "filename": doc_data['filename'],
                "content": doc_data['content'],
                "metadata": doc_data['metadata'],
                "upload_timestamp": datetime.now().isoformat(),
                "source": "google_drive"
            }
            
            uploaded_documents[doc_id] = doc_info
            
            successful_uploads.append({
                "document_id": doc_id,
                "filename": doc_data['filename'],
                "file_type": doc_data['metadata'].get('mime_type', 'unknown'),
                "content_length": len(doc_data['content']),
                "word_count": doc_data['metadata'].get('word_count', 0),
                "drive_link": doc_data['metadata'].get('drive_web_link', '')
            })
        
        return JSONResponse({
            "message": f"Successfully processed {len(processed_documents)} documents from Drive",
            "successful_uploads": successful_uploads,
            "errors": errors,
            "total_documents": len(uploaded_documents)
        })
    
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing Drive URL: {str(e)}")

@app.post("/upload-multiple")
async def upload_multiple_files(files: List[UploadFile] = File(...)):
    """Upload and process multiple documents"""
    results = []
    errors = []
    
    for file in files:
        try:
            # Read file content
            file_content = await file.read()
            
            # Check if file type is supported
            if not is_file_supported(file.filename, file_content):
                errors.append({
                    "filename": file.filename,
                    "error": f"Unsupported file type"
                })
                continue
            
            # Extract text content
            text_content, metadata = process_uploaded_file(file.filename, file_content)
            
            # Store document info
            from datetime import datetime
            doc_id = f"doc_{len(uploaded_documents) + 1}"
            
            doc_info = {
                "id": doc_id,
                "filename": file.filename,
                "content": text_content,
                "metadata": metadata,
                "upload_timestamp": datetime.now().isoformat()
            }
            
            uploaded_documents[doc_id] = doc_info
            
            results.append({
                "document_id": doc_id,
                "filename": file.filename,
                "file_type": metadata.get('mime_type', 'unknown'),
                "content_length": len(text_content),
                "word_count": metadata.get('word_count', 0)
            })
            
        except Exception as e:
            errors.append({
                "filename": file.filename,
                "error": str(e)
            })
    
    return JSONResponse({
        "message": f"Processed {len(results)} files successfully, {len(errors)} errors",
        "successful_uploads": results,
        "errors": errors,
        "total_documents": len(uploaded_documents)
    })

@app.post("/chat", response_model=ChatResponse)
async def chat(message: ChatMessage):
    """Process chat message and extract information from uploaded documents"""
    try:
        if not uploaded_documents:
            return ChatResponse(
                response="Please upload some documents first so I can analyze them for you.",
                sources=None
            )
        
        # Combine all document contents
        all_text = ""
        doc_sources = []
        
        for doc_id, doc_info in uploaded_documents.items():
            all_text += f"\n\n--- {doc_info['filename']} ---\n{doc_info['content']}"
            doc_sources.append({
                "id": doc_id,
                "filename": doc_info['filename'],
                "content_length": len(doc_info['content'])
            })
        
        print(f"Combined document length: {len(all_text)} characters")
        print(f"Number of documents: {len(uploaded_documents)}")
        for source in doc_sources:
            print(f"Document: {source['filename']} - {source['content_length']} chars")
        
        # Use LangExtract to process the query
        prompt_description = f"Answer this question based on the provided documents: {message.message}"
        
        # Example extraction (you'll need to customize this based on your needs)
        examples = [
            {
                "input": "What are the main topics discussed?",
                "output": {
                    "answer": "The main topics include...",
                    "relevant_sections": ["section1", "section2"]
                }
            }
        ]
        
        # Use LangExtract as the primary method (with source grounding and structured outputs)
        try:
            # Create proper few-shot examples following LangExtract best practices
            examples = [
                lx.data.ExampleData(
                    text="The RAG system combines retrieval mechanisms with generation capabilities to provide accurate, up-to-date responses. It reduces hallucinations by grounding responses in retrieved documents.",
                    extractions=[
                        lx.data.Extraction(
                            extraction_class="information",
                            extraction_text="RAG system combines retrieval and generation, reducing hallucinations through document grounding",
                            attributes={
                                "system": "RAG",
                                "capabilities": "retrieval + generation",
                                "benefit": "reduces hallucinations"
                            }
                        )
                    ]
                )
            ]
            
            # Use LangExtract with proper configuration
            result = lx.extract(
                text_or_documents=all_text,
                prompt_description=f"Based on the document content, provide a comprehensive answer to this question: {message.message}. Analyze ALL documents provided and extract relevant information from any document that contains information related to the query.",
                examples=examples,
                model_id="gemini-1.5-flash",
                api_key=os.getenv("GOOGLE_API_KEY"),
                temperature=0.2,
                max_char_buffer=8000,  # Increased for multiple documents
                batch_length=3,
                max_workers=2
            )
            
            # Process LangExtract result with source grounding
            if hasattr(result, 'extractions') and result.extractions:
                extraction = result.extractions[0]
                response_text = extraction.extraction_text
                
                # Add source information if available
                if hasattr(extraction, 'char_start') and hasattr(extraction, 'char_end'):
                    source_snippet = all_text[extraction.char_start:extraction.char_end]
                    if source_snippet and len(source_snippet) < 200:
                        response_text += f"\n\n*Source: \"{source_snippet[:100]}...\""
                        
            else:
                response_text = f"I've analyzed the document using LangExtract but couldn't find specific information for '{message.message}'. Please try a more specific question."
                
        except Exception as e:
            print(f"LangExtract primary error: {e}")
            # Fallback to direct Gemini API
            try:
                import google.generativeai as genai
                
                genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
                model = genai.GenerativeModel('gemini-1.5-flash')
                
                prompt = f"""
                Analyze these documents and answer the user's question:
                
                Question: {message.message}
                
                Documents (analyze ALL documents for relevant information):
                {all_text[:15000]}  # Increased limit for multiple docs
                
                Provide a comprehensive answer based on ALL document content. If information is found in multiple documents, reference which document contains what information.
                """
                
                response = model.generate_content(prompt)
                response_text = f"[Fallback mode] {response.text}"
                
            except Exception as e2:
                print(f"Fallback error: {e2}")
                response_text = f"I'm experiencing technical difficulties analyzing the document. The document contains {len(all_text.split())} words. Please try asking a simpler or more specific question."
        
        return ChatResponse(
            response=response_text,
            sources=doc_sources
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@app.post("/chat-chunked", response_model=ChatResponse)
async def chat_chunked(message: ChatMessage):
    """Process chat message using intelligent chunking for large documents with caching"""
    try:
        if not uploaded_documents:
            return ChatResponse(
                response="Please upload some documents first so I can analyze them for you.",
                sources=None
            )
        
        # Calculate total document size
        total_size = sum(len(doc['content']) for doc in uploaded_documents.values())
        print(f"Processing chunked query: '{message.message}'")
        print(f"Total document size: {total_size} characters across {len(uploaded_documents)} documents")
        
        # Create cache key for this query and document set
        import hashlib
        doc_hash = hashlib.md5(str(sorted(uploaded_documents.keys())).encode()).hexdigest()[:8]
        query_hash = hashlib.md5(message.message.lower().strip().encode()).hexdigest()[:8]
        cache_key = f"{doc_hash}_{query_hash}"
        
        # Check if we have cached results for this exact query
        if cache_key in query_results_cache:
            print(f"✅ Found cached result for query: '{message.message}'")
            cached_result = query_results_cache[cache_key]
            return ChatResponse(
                response=f"[Cached] {cached_result['response']}",
                sources=cached_result['sources']
            )
        
        # Use chunked processing for better handling of large documents
        try:
            # Add timeout for chunked processing
            import asyncio
            response_text, relevant_chunks = await asyncio.wait_for(
                process_chunked_query(
                    query=message.message,
                    documents=uploaded_documents,
                    api_key=os.getenv("GOOGLE_API_KEY"),
                    use_cache=True,
                    cache_key=doc_hash
                ),
                timeout=90.0  # 90 second timeout
            )
            
            # Create source information from chunks
            doc_sources = []
            processed_docs = set()
            
            for chunk in relevant_chunks:
                if chunk.get('document_id') not in processed_docs:
                    doc_sources.append({
                        "id": chunk.get('document_id'),
                        "filename": chunk.get('document_filename'),
                        "relevance_score": chunk.get('relevance_score', 0)
                    })
                    processed_docs.add(chunk.get('document_id'))
            
            # If no relevant chunks found, include all documents
            if not doc_sources:
                doc_sources = [
                    {
                        "id": doc_id,
                        "filename": doc_info['filename'],
                        "content_length": len(doc_info['content'])
                    }
                    for doc_id, doc_info in uploaded_documents.items()
                ]
            
            # Cache the result for future use
            query_results_cache[cache_key] = {
                'response': response_text,
                'sources': doc_sources
            }
            print(f"💾 Cached result for query: '{message.message}'")
            
            return ChatResponse(
                response=response_text,
                sources=doc_sources
            )
            
        except Exception as e:
            print(f"Chunked processing failed with error: {str(e)}")
            import traceback
            print(f"Full traceback: {traceback.format_exc()}")
            # Fallback to simple processing with Gemini
            import google.generativeai as genai
            
            genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            # Combine documents with reasonable limits
            combined_text = ""
            doc_sources = []
            
            for doc_id, doc_info in uploaded_documents.items():
                # Limit each document to prevent API limits
                content_limit = min(len(doc_info['content']), 4000)
                combined_text += f"\n\n--- {doc_info['filename']} ---\n{doc_info['content'][:content_limit]}"
                
                doc_sources.append({
                    "id": doc_id,
                    "filename": doc_info['filename'],
                    "content_length": len(doc_info['content'])
                })
            
            prompt = f"""
            Question: {message.message}
            
            Documents (analyze all for relevant information):
            {combined_text}
            
            Provide a comprehensive answer based on the document content. Reference specific documents when possible.
            """
            
            response = model.generate_content(prompt)
            
            return ChatResponse(
                response=f"[Fallback Processing] {response.text}",
                sources=doc_sources
            )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chunked chat: {str(e)}")

@app.post("/chat-fast", response_model=ChatResponse)
async def chat_fast(message: ChatMessage):
    """Fast chat processing with direct Gemini API - no LangExtract delays"""
    try:
        if not uploaded_documents:
            return ChatResponse(
                response="Please upload some documents first so I can analyze them for you.",
                sources=None
            )
        
        import google.generativeai as genai
        
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Combine documents with smart limits
        combined_text = ""
        doc_sources = []
        
        for doc_id, doc_info in uploaded_documents.items():
            # Use more content for direct processing
            content_limit = min(len(doc_info['content']), 6000)
            combined_text += f"\n\n=== {doc_info['filename']} ===\n{doc_info['content'][:content_limit]}"
            
            doc_sources.append({
                "id": doc_id,
                "filename": doc_info['filename'],
                "content_length": len(doc_info['content'])
            })
        
        print(f"Fast processing: {len(combined_text)} characters total")
        
        prompt = f"""
        Question: {message.message}
        
        Analyze these documents and provide a comprehensive answer:
        {combined_text}
        
        Instructions:
        - Analyze ALL documents for relevant information
        - Provide specific details from the documents
        - Reference which document contains what information
        - Be thorough and accurate
        """
        
        response = model.generate_content(prompt)
        
        return ChatResponse(
            response=response.text,
            sources=doc_sources
        )
    
    except Exception as e:
        return ChatResponse(
            response=f"Error in fast processing: {str(e)}",
            sources=[]
        )

@app.delete("/documents/clear")
async def clear_all_documents():
    """Clear all uploaded documents and caches"""
    global uploaded_documents, document_chunks_cache, query_results_cache
    count = len(uploaded_documents)
    uploaded_documents.clear()
    document_chunks_cache.clear()
    query_results_cache.clear()
    clear_chunks_cache()  # Clear the chunking cache too
    return {"message": f"Cleared {count} documents and all caches", "remaining_documents": 0}

@app.get("/documents")
async def list_documents():
    """List all uploaded documents"""
    return {
        "documents": [
            {
                "id": doc_id,
                "filename": doc_info["filename"],
                "content_length": len(doc_info["content"]),
                "upload_time": doc_info.get("upload_timestamp", "unknown")
            }
            for doc_id, doc_info in uploaded_documents.items()
        ],
        "total_documents": len(uploaded_documents)
    }

@app.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    """Delete a specific document"""
    if doc_id not in uploaded_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    
    filename = uploaded_documents[doc_id]["filename"]
    del uploaded_documents[doc_id]
    
    return {"message": f"Document '{filename}' deleted successfully"}

@app.get("/supported-types")
async def get_supported_types():
    """Get list of supported file types"""
    supported_types = get_supported_file_types()
    return {
        "supported_types": supported_types,
        "extensions": list(supported_types.values()),
        "mime_types": list(supported_types.keys())
    }

@app.get("/cache/status")
async def cache_status():
    """Get cache status and statistics"""
    from chunking_processor import _chunks_cache
    return {
        "query_cache_size": len(query_results_cache),
        "chunks_cache_size": len(_chunks_cache),
        "documents_count": len(uploaded_documents),
        "cached_queries": list(query_results_cache.keys()),
        "cached_chunk_sets": list(_chunks_cache.keys())
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "documents_count": len(uploaded_documents)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)