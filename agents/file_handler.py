import pypdf
import os
import hashlib
from langchain_text_splitters import RecursiveCharacterTextSplitter
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# Load HF_TOKEN for Hugging Face authentication
os.environ["HF_TOKEN"] = os.getenv("HF_TOKEN", "")

def get_file_hash(file_path):
    """Calculate SHA256 hash of a file to detect duplicates"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def extract_text_from_pdf(file_path):
    try:
        # Load the PDF file
        pdf = pypdf.PdfReader(file_path)
        
        # Extract text from each page
        extracted_text = ""
        for page in pdf.pages:
            extracted_text += page.extract_text() + "\n"
        
        print(f"Extracted text from PDF: {extracted_text[:100]}...")  # Print the first 100 characters for debugging
        return extracted_text.strip()
    
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        return ""

def chunkify(text, chunk_size=1000, chunk_overlap=200):
    try:
        # Initialize the text splitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        # Split the text into chunks
        chunks = text_splitter.split_text(text)
        
        return chunks
    
    except Exception as e:
        print(f"Error chunkifying text: {e}")
        return []
    
def save_chunks_to_db(chunks, file_path=None, collection_name="vectorBase"):
    """Save chunks to database with deduplication based on file hash"""
    # Initialize the ChromaDB client with persistent storage
    client = chromadb.PersistentClient(path="./chroma_data")
    
    # Create a new collection
    vectorBase = client.create_collection(name=collection_name, get_or_create=True)
    
    # Calculate file hash for deduplication
    file_hash = get_file_hash(file_path) if file_path else "unknown"
    
    # Check if this file has already been processed
    try:
        existing = vectorBase.get(
            where={"file_hash": file_hash}
        )
        if existing and existing['ids']:
            print(f"File already processed! Found {len(existing['ids'])} existing chunks from this file.")
            return {
                "status": "duplicate",
                "message": f"File already exists in database. Using existing chunks.",
                "file_hash": file_hash,
                "chunks_count": len(existing['ids']),
                "chunks": existing['documents']
            }
    except:
        pass  # Collection may be empty on first run
    
    # Initialize the embedding model
    model = SentenceTransformer('all-MiniLM-L6-v2')

    # Add chunks to the collection with unique IDs based on file hash
    for i, chunk in enumerate(chunks):
        chunk_embedding = model.encode(chunk)
        unique_id = f"{file_hash}_{i}"  # Use file hash + chunk number for unique IDs
        vectorBase.add(
            documents=[chunk],
            metadatas=[{"chunk_id": i, "file_hash": file_hash}],
            ids=[unique_id],
            embeddings=[chunk_embedding.tolist()]
        )
    print('Collection contents:\n', vectorBase.get())
    print(f"Saved {len(chunks)} chunks to the database")
    print("Updated Database successfully!")
    
    return {
        "status": "success",
        "message": f"Processed PDF and saved {len(chunks)} new chunks to the database.",
        "file_hash": file_hash,
        "chunks_count": len(chunks),
        "chunks": chunks
    }

def getContext(query, collection_name = "vectorBase", top_k=3):
    # Initialize the ChromaDB client with persistent storage
    client = chromadb.PersistentClient(path="./chroma_data")
    
    # Get the collection
    vectorBase = client.get_collection(name=collection_name)
    
    # Initialize the embedding model
    model = SentenceTransformer('all-MiniLM-L6-v2')

    # Add chunks to the collection
    query_embedding = model.encode(query)

    # Query the collection for similar chunks
    results = vectorBase.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=top_k
    )
    print("\n\n",results)
    # Extract the context from the results
    context = "".join(results["documents"][0])
    
    print(f"DEBUG getContext: Query='{query}', Found {len(context)} documents")
    print(f"DEBUG getContext: Results={results}")
    
    return context
