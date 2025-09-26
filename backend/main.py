from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageEnhance
import easyocr
import numpy as np
import io
import logging
import warnings
import os
import json
import base64
import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import requests
import time
import os
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Suppress warnings
warnings.filterwarnings("ignore", category=UserWarning)

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create models directory if it doesn't exist
os.makedirs("models", exist_ok=True)

# Initialize OCR reader
try:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        reader = easyocr.Reader(
            ['en'],
            gpu=False,
            model_storage_directory="models",
            download_enabled=True,
            verbose=False
        )
    logger.info("EasyOCR model loaded successfully")
except Exception as e:
    logger.error(f"Failed to load EasyOCR model: {str(e)}")
    raise

# Groq API configuration

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# Cache for available models
available_models = []
last_model_fetch_time = 0
MODEL_CACHE_DURATION = 3600  # Cache models for 1 hour (in seconds)

# Define document types for classification
DOCUMENT_TYPES = [
    "invoice", "prescription", "resume", "form", "letter", 
    "biodata", "application", "certificate", "contract", "receipt"
]

# Define data models
class KeyValueData(BaseModel):
    key: str
    value: str
    confidence: float = 1.0

class DocumentData(BaseModel):
    document_type: str
    text: str
    key_values: List[KeyValueData]
    original_image: str

class SaveData(BaseModel):
    document_type: str
    text: str
    key_values: List[KeyValueData]

@app.get("/models")
async def get_available_models():
    """Get list of available models from Groq API"""
    try:
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        response = requests.get("https://api.groq.com/openai/v1/models", headers=headers)
        
        if response.status_code == 200:
            models_data = response.json()
            return models_data
        else:
            return {"error": f"Failed to get models: {response.status_code} - {response.text}"}
    except Exception as e:
        return {"error": str(e)}

async def fetch_available_models():
    """Fetch available models from Groq API with caching"""
    global available_models, last_model_fetch_time
    
    current_time = time.time()
    
    # If cache is still valid, return cached models
    if available_models and current_time - last_model_fetch_time < MODEL_CACHE_DURATION:
        return available_models
    
    try:
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        response = requests.get("https://api.groq.com/openai/v1/models", headers=headers)
        
        if response.status_code == 200:
            models_data = response.json()
            # Extract model IDs
            available_models = [model["id"] for model in models_data.get("data", [])]
            last_model_fetch_time = current_time
            logger.info(f"Fetched {len(available_models)} available models from Groq: {available_models}")
            return available_models
        else:
            logger.error(f"Failed to fetch models: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        logger.error(f"Error fetching models: {str(e)}")
        return []

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    try:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Please upload an image file")
        
        # Read file
        image_bytes = await file.read()
        
        # Process image for OCR
        image = Image.open(io.BytesIO(image_bytes)).convert("L")  # Grayscale
        image = image.resize((1200, int(1200 * image.size[1] / image.size[0])))  # Maintain aspect ratio
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        
        processed = np.array(image)
        
        
        ocr_results = reader.readtext(
            processed,
            detail=1, 
            paragraph=False,
            batch_size=1,
            workers=0
        )
        
        # Extract text with positions
        extracted_text = []
        for (bbox, text, confidence) in ocr_results:
            extracted_text.append({
                "text": text,
                "confidence": confidence,
                "bbox": bbox
            })
        
        # Combine all text for classification
        full_text = " ".join([item["text"] for item in extracted_text])
        
        # Use Groq for document classification and NER
        document_type, key_values = await analyze_with_groq(full_text)
        
        # Convert image to base64 for frontend
        image_base64 = io.BytesIO()
        Image.open(io.BytesIO(image_bytes)).save(image_base64, format="JPEG")
        image_base64 = image_base64.getvalue()
        image_base64 = base64.b64encode(image_base64).decode("utf-8")
        
        return {
            "document_type": document_type,
            "confidence": 1.0,  # Groq doesn't provide confidence, so we use 1.0
            "text": full_text,
            "key_values": key_values,
            "original_image": f"data:image/jpeg;base64,{image_base64}"
        }
        
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

async def analyze_with_groq(text):
    """Use Groq API for document classification and named entity recognition"""
    try:
        # Create the prompt for Groq
        prompt = f"""
        You are an intelligent document analysis assistant. Based on the following text extracted from a document, please:
        1. Identify the type of document (e.g., invoice, prescription, resume, etc.)
        2. Extract key-value pairs from the text. For example, if it's an invoice, extract invoice number, date, total amount, etc.

        The extracted text is:
        {text}

        Please provide the output in the following JSON format:
        {{
          "document_type": "document type here",
          "key_values": [
            {{"key": "key1", "value": "value1"}},
            {{"key": "key2", "value": "value2"}},
            ...
          ]
        }}
        """

        # Prepare the request to Groq API
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Get available models
        models_to_try = await fetch_available_models()
        
        # If no models available, use fallback
        if not models_to_try:
            logger.error("No available models from Groq, using fallback analysis")
            return fallback_analysis(text)
        
        # Try each available model
        for model in models_to_try:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant that analyzes documents and extracts information in JSON format."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2,  # Lower temperature for more consistent results
                "max_tokens": 4000
            }
            
            # Make the API request
            response = requests.post(GROQ_API_URL, headers=headers, json=payload)
            
            if response.status_code == 200:
                result = response.json()
                
                # Extract the content from the response
                if "choices" in result and len(result["choices"]) > 0:
                    content = result["choices"][0]["message"]["content"]
                    
                    # Try to parse the JSON response
                    try:
                        # Find JSON in the response (in case there's additional text)
                        json_start = content.find("{")
                        json_end = content.rfind("}") + 1
                        
                        if json_start != -1 and json_end != -1:
                            json_str = content[json_start:json_end]
                            data = json.loads(json_str)
                            
                            document_type = data.get("document_type", "unknown")
                            key_values = data.get("key_values", [])
                            
                            # Convert to our format
                            formatted_key_values = []
                            for kv in key_values:
                                formatted_key_values.append({
                                    "key": kv.get("key", ""),
                                    "value": kv.get("value", ""),
                                    "confidence": 0.9  # Default confidence
                                })
                            
                            logger.info(f"Successfully used model: {model}")
                            return document_type, formatted_key_values
                        else:
                            logger.error("No JSON found in Groq response")
                            continue  # Try next model
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse JSON from Groq response: {str(e)}")
                        continue  # Try next model
                else:
                    logger.error("Unexpected response format from Groq API")
                    continue  # Try next model
            else:
                logger.error(f"Groq API request failed for model {model}: {response.status_code} - {response.text}")
                continue  # Try next model
        
        # If all models failed, use fallback
        logger.error("All Groq models failed, using fallback analysis")
        return fallback_analysis(text)
            
    except Exception as e:
        logger.error(f"Error analyzing with Groq: {str(e)}")
        return fallback_analysis(text)

def fallback_analysis(text):
    """Simple keyword-based analysis as fallback"""
    text_lower = text.lower()
    
    # Classify document type
    scores = {}
    for doc_type in DOCUMENT_TYPES:
        scores[doc_type] = 0
        
        # Simple keyword matching for each document type
        if doc_type == "invoice":
            scores[doc_type] += text_lower.count("invoice")
            scores[doc_type] += text_lower.count("bill")
            scores[doc_type] += text_lower.count("amount due")
        elif doc_type == "prescription":
            scores[doc_type] += text_lower.count("prescription")
            scores[doc_type] += text_lower.count("patient")
            scores[doc_type] += text_lower.count("medication")
        elif doc_type == "resume":
            scores[doc_type] += text_lower.count("experience")
            scores[doc_type] += text_lower.count("education")
            scores[doc_type] += text_lower.count("skills")
        # Add more document types as needed
    
    # Find the document type with the highest score
    document_type = max(scores, key=scores.get) if scores else "document"
    
    # Extract common entities
    key_values = []
    
    # Extract email
    email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
    if email_match:
        key_values.append({"key": "Email", "value": email_match.group(), "confidence": 0.8})
    
    # Extract phone number
    phone_match = re.search(r'(\+\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}', text)
    if phone_match:
        key_values.append({"key": "Phone", "value": phone_match.group(), "confidence": 0.8})
    
    # Extract date
    date_match = re.search(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b', text)
    if date_match:
        key_values.append({"key": "Date", "value": date_match.group(), "confidence": 0.8})
    
    # Extract amount
    amount_match = re.search(r'\$\d+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?\s*(?:dollars?|USD|\$)', text)
    if amount_match:
        key_values.append({"key": "Amount", "value": amount_match.group(), "confidence": 0.8})
    
    return document_type, key_values

@app.post("/save")
async def save_data(data: SaveData):
    try:
        logger.info(f"Saving data: {data}")
              
        return {"status": "success", "message": "Data saved successfully"}
    except Exception as e:
        logger.error(f"Error saving data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error saving data: {str(e)}")