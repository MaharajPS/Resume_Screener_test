import requests
import io

url = "http://localhost:5000/api/analyze"

digital_pdf_data = b'''%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>
endobj
4 0 obj
<< /Length 200 >>
stream
BT
/F1 12 Tf
72 712 Td
(John Doe. Experience with React and Python. Software engineer with 5 years experience. Additional text to make the length longer than 150 characters. Let's add more text here. This is very good.) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000282 00000 n 
trailer
<< /Size 5 /Root 1 0 R >>
startxref
481
%%EOF
'''

files = [
    ('resumes', ('test_resume.pdf', io.BytesIO(digital_pdf_data), 'application/pdf'))
]
data = {
    'job_description': 'We are looking for a software engineer with React and Python experience.'
}

print("Testing API connectivity...")
try:
    response = requests.post(url, data=data, files=files)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text.encode('ascii', errors='replace').decode('ascii')}")
except Exception as e:
    print(f"Error connecting: {e}")
