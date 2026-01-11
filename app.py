from flask import Flask, request, jsonify, render_template, send_file
import google.generativeai as genai
import pdfplumber
import fitz  # PyMuPDF
import io
import csv
import os
import sys
import json
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = '/tmp'

# Configure Gemini API with multiple models for fallback
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', 'YOUR_GEMINI_API_KEY')
genai.configure(api_key=GEMINI_API_KEY)

# TESTED AND VERIFIED WORKING MODELS (must include 'models/' prefix)
GEMINI_MODELS = [
    'models/gemini-2.5-flash',    # ONLY model that works without quota issues
]

def convert_pdf_page_to_image(pdf_file, page_number=0):
    """Convert PDF page to image for Gemini Vision"""
    try:
        # Reset file pointer
        pdf_file.seek(0)
        
        # Read PDF
        pdf_bytes = pdf_file.read()
        pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        if page_number >= pdf_document.page_count:
            raise Exception(f"Page {page_number} not found. PDF has {pdf_document.page_count} pages")
        
        # Get specified page
        page = pdf_document[page_number]
        
        # Convert to image with high resolution
        zoom = 2.5  # Higher resolution for better text recognition
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        
        # Convert to PNG bytes
        img_bytes = pix.tobytes("png")
        
        pdf_document.close()
        
        print(f"✓ Converted PDF page {page_number} to image: {pix.width}x{pix.height}px", flush=True)
        return img_bytes
        
    except Exception as e:
        raise Exception(f"Error converting PDF to image: {str(e)}")

def extract_availability_with_ai(image_bytes):
    """Use Gemini Vision AI to extract teacher availability from timetable image"""
    
    import json
    
    system_prompt = """You are analyzing a university timetable image. Extract ALL teacher availability for MONDAY ONLY.

IMPORTANT RULES:
1. Look at the Monday column in the timetable
2. Identify ALL unique teacher names
3. For each teacher, find when they are FREE (not teaching)
4. A teacher is BUSY during the time slots where their name appears
5. A teacher is AVAILABLE during all other time slots on Monday
6. If a lecture spans multiple time columns, the teacher is busy for that entire duration
7. The time headers show the schedule (e.g., 8:00, 8:30, 9:00, 9:30, etc.)

OUTPUT FORMAT - CSV only, no explanations:
Teacher Name,Monday Availability
Ms. Example Teacher,08:00-09:30,11:00-13:00
Mr. Another Teacher,08:00-17:00

RULES FOR OUTPUT:
- First line MUST be: Teacher Name,Monday Availability
- One teacher per line
- Use time ranges in format HH:MM-HH:MM
- If multiple availability slots, separate with commas
- If busy all day, write: Full Day Busy
- If available all day, write: 08:00-17:00 (or use actual working hours from image)
- Extract EVERY teacher mentioned on Monday

Look carefully at the image and extract ACCURATE availability based on when teachers appear vs when they don't."""

    try:
        print("=" * 80, flush=True)
        print("Using Gemini Vision to analyze timetable image...", flush=True)
        sys.stdout.flush()
        
        # Use Gemini Pro Vision model
        model = genai.GenerativeModel('models/gemini-2.0-flash-exp')
        
        # Upload image
        print("Uploading image to Gemini...", flush=True)
        
        # Prepare image part
        import PIL.Image
        img = PIL.Image.open(io.BytesIO(image_bytes))
        
        print(f"Sending request to Gemini Vision API...", flush=True)
        sys.stdout.flush()
        
        response = model.generate_content([system_prompt, img])
        
        print("✓ Received response from Gemini Vision", flush=True)
        sys.stdout.flush()
        
        # Extract response text
        response_text = response.text.strip()
        
        print(f"\n{'=' * 80}", flush=True)
        print(f"RAW VISION RESPONSE ({len(response_text)} chars):", flush=True)
        print(response_text, flush=True)
        print(f"{'=' * 80}\n", flush=True)
        sys.stdout.flush()
        
        # Remove markdown code blocks if present
        if response_text.startswith('```'):
            response_text = response_text.split('```')[1]
            if response_text.startswith('csv'):
                response_text = response_text[3:]
            response_text = response_text.strip()
        
        # Parse CSV response
        csv_lines = response_text.strip().split('\n')
        
        if len(csv_lines) < 2:
            raise Exception("No teacher data extracted from image")
        
        # Skip header and parse teachers
        teachers = []
        for line in csv_lines[1:]:
            if not line.strip():
                continue
            parts = line.split(',', 1)
            if len(parts) >= 2:
                name = parts[0].strip()
                availability = parts[1].strip()
                teachers.append({
                    'name': name,
                    'availability': {
                        'Monday': availability.split(',') if availability else []
                    }
                })
        
        print(f"✓ Extracted {len(teachers)} teachers", flush=True)
        
        return {
            'teachers': teachers,
            'raw_csv': response_text
        }
        
    except Exception as e:
        error_msg = str(e)
        if 'timeout' in error_msg.lower() or 'deadline' in error_msg.lower():
            raise Exception("Vision API request timed out. Try again or check your internet connection.")
        elif '429' in error_msg or 'quota' in error_msg.lower():
            raise Exception("API quota exceeded. Please wait and try again.")
        raise Exception(f"Vision API error: {error_msg}")

def convert_to_csv(availability_data):
    """Convert availability data to CSV format"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['Teacher Name', 'Monday Availability'])
    
    # Write data
    for teacher in availability_data.get('teachers', []):
        name = teacher.get('name', 'Unknown')
        availability = teacher.get('availability', {})
        
        row = [
            name,
            ', '.join(availability.get('Monday', []))
        ]
        writer.writerow(row)
    
    output.seek(0)
    return output.getvalue()

@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_pdf():
    """Handle PDF upload and process with AI Vision"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith('.pdf'):
            return jsonify({'error': 'Only PDF files are allowed'}), 400
        
        # Convert PDF page to image
        print("Converting PDF to image...", flush=True)
        image_bytes = convert_pdf_page_to_image(file, page_number=0)
        
        if not image_bytes:
            return jsonify({'error': 'Could not convert PDF to image.'}), 400
        
        # Process with AI Vision
        print("Processing with Gemini Vision...", flush=True)
        availability_data = extract_availability_with_ai(image_bytes)
        
        return jsonify({
            'success': True,
            'data': availability_data
        })
        
    except Exception as e:
        print(f"ERROR: {str(e)}", flush=True)
        return jsonify({'error': str(e)}), 500

@app.route('/download-csv', methods=['POST'])
def download_csv():
    """Generate and download CSV file"""
    try:
        data = request.get_json()
        csv_content = convert_to_csv(data)
        
        # Create a bytes buffer
        buffer = io.BytesIO()
        buffer.write(csv_content.encode('utf-8'))
        buffer.seek(0)
        
        return send_file(
            buffer,
            mimetype='text/csv',
            as_attachment=True,
            download_name='teacher_availability.csv'
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8010, debug=True)
