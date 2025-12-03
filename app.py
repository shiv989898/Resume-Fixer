"""
Resume Fixer Web Application - Flask Backend
"""

import os
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from docx import Document
import PyPDF2
from google import genai
from dotenv import load_dotenv
from pdf_generator import generate_professional_pdf
import re
import subprocess
import tempfile

# Load environment variables
load_dotenv()

# Configure Gemini API
api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in environment variables")

# Set the API key as environment variable for genai client
os.environ['GEMINI_API_KEY'] = api_key
client = genai.Client()

app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
UPLOAD_FOLDER = Path('uploads')
OUTPUT_FOLDER = Path('output')
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def read_pdf(file_path):
    """Extract text from PDF file"""
    text = ""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
    except Exception as e:
        raise Exception(f"Error reading PDF: {str(e)}")
    return text


def read_docx(file_path):
    """Extract text from DOCX file"""
    try:
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
    except Exception as e:
        raise Exception(f"Error reading DOCX: {str(e)}")
    return text


def read_resume(file_path):
    """Read resume from file (supports PDF and DOCX)"""
    extension = Path(file_path).suffix.lower()
    
    if extension == '.pdf':
        return read_pdf(file_path)
    elif extension in ['.docx', '.doc']:
        return read_docx(file_path)
    else:
        raise Exception(f"Unsupported file format: {extension}")


def analyze_and_fix_resume(resume_text):
    """Use Gemini AI to analyze and improve the resume"""
    prompt = f"""You are an expert resume reviewer and ATS specialist. Analyze the following resume and respond with TWO sections:

## ANALYSIS
Two sentences max: (1) celebrate key strengths, (2) outline the single most impactful improvement.

## IMPROVED RESUME
Rewrite the resume so it is ATS-friendly, single-page A4, and still feels like the original candidate. Apply these rules:

1. **Preserve Structure**: Detect every top-level section in the source (e.g., SUMMARY, PROJECTS, EXPERIENCE, EDUCATION, CERTIFICATIONS). Reproduce the SAME section names and order unless you must add one short "ATS KEYWORDS" line at the end.
2. **Keep Content**: Never delete roles, projects, bullets, or certifications. Keep all entries and bullet counts. Only rephrase for clarity, grammar, or quantified impact. Do NOT merge projects into experience or rename sections.
3. **Minor Enhancements**: If the original resume clearly fills ≥70% of a page, keep overall length similar—only tighten wording. If it is shorter than ~70% (few lines, sparse bullets), expand each section using specific details already hinted in the text (tech stack, metrics, scope) so the page is filled without inventing new topics.
4. **ATS Tone**: Use strong action verbs, relevant keywords, and consistent tense. Keep bullet points ≤2 lines, highlight tools and metrics, and avoid pronouns.
5. **Contact & Summary**: Keep the contact block on a single line. Leave the summary length similar to the source (usually 2-4 sentences) unless the resume was short and needs richer detail.
6. **Single Page Guardrails**: ~320-420 words max. No giant whitespace sections; convert long lists into inline comma-separated text where needed.

Input resume:

{resume_text}

Return ONLY the two sections above. The improved resume must mirror the original content while reading polished and ATS-optimized."""
    
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        return response.text
    except Exception as e:
        raise Exception(f"Error calling Gemini API: {str(e)}")


def extract_improved_resume(ai_response):
    """Extract just the improved resume section from AI response"""
    # Try to find the improved resume section
    patterns = [
        r'## IMPROVED RESUME\s*\n(.+)',
        r'##\s*IMPROVED\s+RESUME\s*\n(.+)',
        r'# IMPROVED RESUME\s*\n(.+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, ai_response, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    # If no clear section found, return everything after first substantial content
    return ai_response


def generate_pdf_resume(content, output_path):
    """Generate a professionally formatted PDF resume"""
    generate_professional_pdf(content, output_path)


@app.route('/')
def index():
    """Serve the main page"""
    return send_from_directory('static', 'index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and processing"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Please upload PDF or DOCX'}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        file_path = app.config['UPLOAD_FOLDER'] / filename
        file.save(file_path)
        
        # Read resume content
        resume_text = read_resume(file_path)
        
        if not resume_text or len(resume_text.strip()) < 50:
            return jsonify({'error': 'Could not extract enough text from the file'}), 400
        
        # Analyze and fix
        ai_response = analyze_and_fix_resume(resume_text)
        
        # Extract the improved resume section
        improved_resume = extract_improved_resume(ai_response)
        
        # Generate PDF
        pdf_filename = f"fixed_{Path(filename).stem}.pdf"
        pdf_path = OUTPUT_FOLDER / pdf_filename
        generate_pdf_resume(improved_resume, pdf_path)
        
        # Also save markdown version for preview
        md_filename = f"fixed_{Path(filename).stem}.md"
        md_path = OUTPUT_FOLDER / md_filename
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(ai_response)
        
        # Clean up uploaded file
        file_path.unlink()
        
        return jsonify({
            'success': True,
            'content': ai_response,
            'pdf_file': pdf_filename,
            'output_file': md_filename
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/download/<filename>')
def download_file(filename):
    """Download the fixed resume"""
    try:
        return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=True)
    except Exception as e:
        return jsonify({'error': 'File not found'}), 404


if __name__ == '__main__':
    print("\n" + "="*60)
    print("  🚀 RESUME FIXER SERVER STARTING")
    print("="*60)
    print("\n  📱 Open your browser and go to:")
    print("     http://localhost:5000")
    print("\n  Press CTRL+C to stop the server")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
