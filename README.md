# Invoice OCR Scanner

A web application that uses OCR and AI to extract and classify information from documents such as invoices, prescriptions, resumes, and more.

## Features

- Document scanning with EasyOCR
- Document classification using Groq
- Named Entity Recognition
- Editable extracted data
- Save functionality

## Project Structure

```
invoice-ocr-app/
├── backend/
│   ├── main.py           # FastAPI backend server
│   ├── requirements.txt   # Python dependencies
│   └── .env              # Environment variables (not tracked by Git)
└── frontend/
    ├── index.html        # Frontend HTML
    └── style.css         # Frontend styling
```

## Prerequisites

- Python 3.7 or higher
- Git
- Groq API key (free)

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/karthiksaji/invoice-ocr-app.git
cd invoice-ocr-app
```

### 2. Set Up the Backend

#### 2.1 Create a Virtual Environment

```bash
cd backend
python -m venv venv
```

#### 2.2 Activate the Virtual Environment

- **Windows**:
  ```bash
  venv\Scripts\activate
  ```

- **macOS/Linux**:
  ```bash
  source venv/bin/activate
  ```

#### 2.3 Install Dependencies

```bash
pip install -r requirements.txt
```

#### 2.4 Set Up Environment Variables

1. Create a file named `.env` in the `backend` directory
2. Add your Groq API key to the `.env` file:

```
GROQ_API_KEY=your_groq_api_key_here
```

#### 2.5 Get a Groq API Key

1. Go to [Groq](https://console.groq.com/)
2. Sign up for a free account
3. Navigate to the API Keys section
4. Generate a new API key
5. Copy the key and paste it into your `.env` file

### 3. Run the Backend Server

```bash
uvicorn main:app --reload
```

The backend server will start running at `http://127.0.0.1:8000`

### 4. Set Up the Frontend

#### 4.1 Navigate to the Frontend Directory

```bash
cd ../frontend
```

#### 4.2 Start a Local Server

```bash
python -m http.server 8001
```

### 5. Access the Application

Open your web browser and go to:

```
http://localhost:8001
```

## How to Use the Application

1. **Upload a Document**: Click "Choose Image File" and select an image of a document (invoice, prescription, resume, etc.)

2. **Process the Document**: Click "Process Document" to:
   - Extract text using OCR
   - Classify the document type using Groq
   - Extract key-value pairs using Named Entity Recognition

3. **Review Results**:
   - The original document will appear on the left
   - Extracted data will appear on the right in an editable table
   - The system will identify the document type and ask for confirmation

4. **Edit Data**:
   - You can edit any extracted data in the table
   - Add new fields if needed using the "Add New Field" button
   - Delete fields using the "Delete" button

5. **Save Data**:
   - Click "Save Data" to save the corrected information

## Troubleshooting

### Common Issues

1. **Backend Server Won't Start**:
   - Make sure you've activated the virtual environment
   - Check that all dependencies are installed: `pip install -r requirements.txt`
   - Verify your `.env` file contains a valid Groq API key

2. **Frontend Won't Load**:
   - Make sure the backend server is running at `http://127.0.0.1:8000`
   - Check that you're accessing the frontend at `http://localhost:8001`
   - Try refreshing the page

3. **Document Processing Fails**:
   - Check the backend terminal for error messages
   - Ensure you have a stable internet connection (Groq API requires internet)
   - Verify your Groq API key is valid and hasn't expired

4. **Large Files**:
   - The application works best with documents under 5MB
   - For large documents, try resizing the image before uploading

## API Endpoints

- `POST /upload` - Upload and process a document
- `POST /save` - Save processed data
- `GET /models` - Get available Groq models

## Technologies Used

- **Backend**: FastAPI, EasyOCR, Groq API
- **Frontend**: HTML, CSS, JavaScript
- **OCR**: EasyOCR
- **AI/ML**: Groq for document classification and NER

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
```

Now, let's create the .env file in the backend directory:

1. Create a new file named `.env` in the `backend` directory
2. Add the following content (replace with your actual Groq API key):

```
GROQ_API_KEY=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
```

This README provides:
1. A clear project overview
2. Step-by-step setup instructions
3. How to get a Groq API key
4. How to run both backend and frontend
5. Usage instructions
6. Troubleshooting tips
7. Technical details about the project

It's written in a beginner-friendly way so that another developer can understand and set up the project easily by following these instructions.
