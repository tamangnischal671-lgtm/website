from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import smtplib
import cv2
import pytesseract
from PIL import Image
import numpy as np
import os
import re
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "nischalsecret123"

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def preprocess_image(image_path):
    """Preprocess image for better OCR results"""
    # Read image
    img = cv2.imread(image_path)
    
    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Apply threshold to get image with only black and white
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Remove noise with morphological operations
    kernel = np.ones((1,1), np.uint8)
    opening = cv2.morphologyEx(thresh, cv2.MORPH_OPENING, kernel)
    
    # Resize image if it's too small
    height, width = opening.shape
    if height < 300:
        scale = 300 / height
        new_width = int(width * scale)
        opening = cv2.resize(opening, (new_width, 300), interpolation=cv2.INTER_CUBIC)
    
    return opening

def extract_id_info(text):
    """Extract relevant information from OCR text"""
    info = {}
    lines = text.split('\n')
    
    # Common patterns for ID extraction
    patterns = {
        'id_number': r'(?:ID|License|Card)[\s\#\:]*([A-Z0-9]{6,20})',
        'name': r'(?:Name|Full Name)[\s\:]*([A-Z][a-z]+(?: [A-Z][a-z]+)*)',
        'dob': r'(?:DOB|Date of Birth|Born)[\s\:]*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
        'address': r'(?:Address|Addr)[\s\:]*(.+)',
        'phone': r'(?:Phone|Tel|Mobile)[\s\:]*([0-9\-\+\(\)\s]{10,15})',
        'email': r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
    }
    
    # Search for patterns in the text
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            info[key] = match.group(1).strip()
    
    # If patterns don't work, try extracting from lines directly
    if not info:
        clean_lines = [line.strip() for line in lines if line.strip() and len(line.strip()) > 2]
        for i, line in enumerate(clean_lines):
            # Try to identify name (usually first meaningful line with letters)
            if not info.get('name') and re.search(r'^[A-Z][a-z]+(?: [A-Z][a-z]+)*$', line):
                info['name'] = line
            # Try to identify ID number (usually alphanumeric)
            elif not info.get('id_number') and re.search(r'^[A-Z0-9]{6,20}$', line):
                info['id_number'] = line
            # Try to identify date
            elif not info.get('dob') and re.search(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', line):
                info['dob'] = line
    
    return info

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/portfolio")
def portfolio():
    return render_template("portfolio.html")

@app.route("/services")
def services():
    return render_template("services.html")

@app.route("/testimonials")
def testimonials():
    return render_template("testimonials.html")

@app.route("/contact", methods=["GET","POST"])
def contact():
    if request.method=="POST":
        name = request.form["name"]
        email = request.form["email"]
        message = request.form.get("message","")
        service = request.form.get("service","")
        try:
            server = smtplib.SMTP("smtp.gmail.com",587)
            server.starttls()
            server.login("your_email@gmail.com","your_password")
            server.sendmail("your_email@gmail.com","your_email@gmail.com",
                            f"Subject: SPA Contact\n\nName: {name}\nEmail: {email}\nService: {service}\nMessage: {message}")
            server.quit()
            flash("Message sent successfully!","success")
        except Exception as e:
            flash("Error: "+str(e),"danger")
        return redirect(url_for("contact"))
    return render_template("contact.html")

@app.route("/id_card_extract", methods=["GET", "POST"])
def id_card_extract():
    if request.method == "POST":
        # Check if file was uploaded
        if 'file' not in request.files:
            flash('No file selected', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        
        # Check if file is selected
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(request.url)
        
        # Check if file is allowed
        if file and allowed_file(file.filename):
            try:
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Preprocess image
                processed_image = preprocess_image(filepath)
                
                # Perform OCR
                text = pytesseract.image_to_string(processed_image)
                
                # Extract relevant information
                extracted_info = extract_id_info(text)
                
                # Clean up uploaded file
                os.remove(filepath)
                
                return render_template("id_card_result.html", 
                                     extracted_info=extracted_info, 
                                     raw_text=text)
                
            except Exception as e:
                flash(f'Error processing image: {str(e)}', 'danger')
                # Clean up file if it exists
                if 'filepath' in locals() and os.path.exists(filepath):
                    os.remove(filepath)
                return redirect(request.url)
        else:
            flash('Invalid file type. Please upload an image file.', 'danger')
            return redirect(request.url)
    
    return render_template("id_card_extract.html")

if __name__=="__main__":
    app.run(debug=True)
