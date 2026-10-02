from fastapi import FastAPI, HTTPException, File, UploadFile
from pydantic import BaseModel

from graph.workflow import graph

app = FastAPI()

class GenerateRequest(BaseModel):
    topic: str
    context: str = None  # Optional context field

@app.post("/process_pdf")
async def process_pdf(file: UploadFile = File(...)):
    """Process an uploaded PDF file, extract text, chunk it, and save to database"""
    try:
        # Save the uploaded file temporarily
        temp_file_path = "temp_uploaded.pdf"
        content = await file.read()
        with open(temp_file_path, "wb") as f:
            f.write(content)
        
        # Extract text from the PDF
        from agents.file_handler import extract_text_from_pdf, chunkify, save_chunks_to_db
        
        extracted_text = extract_text_from_pdf(temp_file_path)
        
        if not extracted_text:
            raise HTTPException(
                status_code=500,
                detail="Failed to extract text from the PDF."
            )
        
        # Chunk the extracted text
        chunks = chunkify(extracted_text)
        
        if not chunks:
            raise HTTPException(
                status_code=500,
                detail="Failed to chunk the extracted text."
            )
        
        # Save chunks to the database
        result = save_chunks_to_db(chunks, file_path=temp_file_path)

        return result
    
    except Exception as e:
        print(f"Error processing PDF: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process PDF: {str(e)}"
        )


@app.post("/generate")
def generate(topic: str = None, context: str = None, request: GenerateRequest = None):
    """Generate content for a given topic with error handling
    
    Accepts either:
    - Query parameters: POST /generate?topic=your_topic&context=...
    - JSON body: POST /generate with {"topic": "your_topic", "context": "..."}
    """
    try:
        # Use query parameter if provided, otherwise use request body
        actual_topic = topic or (request.topic if request else None)
        actual_context = context or (request.context if request else None)
        
        # Debug logging
        print(f"DEBUG: Received topic={actual_topic}")
        print(f"DEBUG: Received context={actual_context}")
        print(f"DEBUG: Context type={type(actual_context)}, Length={len(actual_context) if actual_context else 0}")

        if not actual_topic:
            raise HTTPException(
                status_code=400,
                detail="Topic is required. Use ?topic=... or provide JSON body"
            )
        
        result = graph.invoke(
            {
                "topic": actual_topic,
                "context": actual_context
            }
        )
        return {
            "status": "success",
            "result": result
        }
    except HTTPException:
        raise
    except Exception as e:
        # Log the error for debugging
        print(f"Error during generation: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate content: {str(e)}"
        )


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}