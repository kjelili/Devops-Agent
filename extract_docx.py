import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

def extract_text_from_docx(docx_path):
    """Extract text content from a .docx file"""
    try:
        with zipfile.ZipFile(docx_path, 'r') as docx:
            # Read the main document XML
            xml_content = docx.read('word/document.xml')
            root = ET.fromstring(xml_content)
            
            # Define namespaces
            namespaces = {
                'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
            }
            
            # Extract all text elements
            text_elements = root.findall('.//w:t', namespaces)
            text_content = '\n'.join([elem.text if elem.text else '' for elem in text_elements])
            
            return text_content
    except Exception as e:
        return f"Error reading document: {str(e)}"

if __name__ == "__main__":
    docx_path = r"C:\Users\DeLL\Documents\Devops Engine\Medic AI.docx"
    text = extract_text_from_docx(docx_path)
    # Write to file with UTF-8 encoding
    with open('medic_ai_requirements.txt', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Extraction complete. Content saved to medic_ai_requirements.txt")
