"""
Resume Fixer - A tool to analyze and improve resumes
"""

import os
import sys
from pathlib import Path
from docx import Document
import PyPDF2
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ResumeFixer:
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables. Please create a .env file.")
        self.client = OpenAI(api_key=api_key)
    
    def read_pdf(self, file_path):
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text()
        except Exception as e:
            print(f"Error reading PDF: {e}")
            return None
        return text
    
    def read_docx(self, file_path):
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except Exception as e:
            print(f"Error reading DOCX: {e}")
            return None
        return text
    
    def read_resume(self, file_path):
        """Read resume from file (supports PDF and DOCX)"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            print(f"File not found: {file_path}")
            return None
        
        extension = file_path.suffix.lower()
        
        if extension == '.pdf':
            return self.read_pdf(file_path)
        elif extension in ['.docx', '.doc']:
            return self.read_docx(file_path)
        else:
            print(f"Unsupported file format: {extension}")
            print("Supported formats: .pdf, .docx")
            return None
    
    def analyze_and_fix_resume(self, resume_text):
        """Use AI to analyze and improve the resume"""
        prompt = f"""You are an expert resume reviewer and career coach. Analyze the following resume and provide:

1. **Issues Found**: List specific problems (formatting, grammar, weak language, missing sections, etc.)
2. **Recommendations**: Actionable suggestions to improve the resume
3. **Improved Version**: Rewrite the entire resume with all improvements applied

Focus on:
- Clear, action-oriented language
- Quantifiable achievements
- Professional formatting
- ATS (Applicant Tracking System) compatibility
- Proper structure (Contact, Summary, Experience, Education, Skills)
- Grammar and spelling
- Impact-focused bullet points

Here is the resume:

{resume_text}

Please provide your response in the following format:

## ISSUES FOUND
[List all issues]

## RECOMMENDATIONS
[List all recommendations]

## IMPROVED RESUME
[Complete rewritten resume]
"""
        
        try:
            print("Analyzing resume with AI...")
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert resume reviewer with years of experience in recruitment and career coaching."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=3000
            )
            
            return response.choices[0].message.content
        except Exception as e:
            print(f"Error calling OpenAI API: {e}")
            return None
    
    def save_fixed_resume(self, content, original_file_path, output_format='txt'):
        """Save the fixed resume to a file"""
        original_path = Path(original_file_path)
        output_dir = original_path.parent / "output"
        output_dir.mkdir(exist_ok=True)
        
        base_name = original_path.stem
        output_file = output_dir / f"fixed_{base_name}.{output_format}"
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(content)
            return output_file
        except Exception as e:
            print(f"Error saving file: {e}")
            return None
    
    def process_resume(self, file_path):
        """Main method to process a resume"""
        print(f"\n{'='*60}")
        print(f"Processing: {file_path}")
        print(f"{'='*60}\n")
        
        # Read the resume
        resume_text = self.read_resume(file_path)
        if not resume_text:
            return False
        
        print(f"✓ Resume loaded successfully ({len(resume_text)} characters)")
        
        # Analyze and fix
        fixed_content = self.analyze_and_fix_resume(resume_text)
        if not fixed_content:
            return False
        
        print("✓ Resume analysis complete")
        
        # Save the result
        output_file = self.save_fixed_resume(fixed_content, file_path, 'md')
        if not output_file:
            return False
        
        print(f"✓ Fixed resume saved to: {output_file}")
        print(f"\n{'='*60}")
        print("SUCCESS! Your resume has been analyzed and improved.")
        print(f"{'='*60}\n")
        
        return True


def main():
    """Main entry point"""
    print("\n" + "="*60)
    print("  RESUME FIXER - Improve Your Resume with AI")
    print("="*60 + "\n")
    
    if len(sys.argv) < 2:
        print("Usage: python resume_fixer.py <path_to_resume>")
        print("Example: python resume_fixer.py my_resume.pdf")
        print("\nSupported formats: .pdf, .docx")
        sys.exit(1)
    
    resume_path = sys.argv[1]
    
    try:
        fixer = ResumeFixer()
        success = fixer.process_resume(resume_path)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
