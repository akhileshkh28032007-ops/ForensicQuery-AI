import os
import sqlite3
import uuid
import csv
import time

import pymupdf

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from google import genai

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    SECRET_KEY,
    UPLOAD_FOLDER,
    MAX_CONTENT_LENGTH,
    ALLOWED_EXTENSIONS,
    DATABASE_PATH
)


# ==========================================
# 1. FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)


# ==========================================
# 2. GEMINI AI CONNECTION
# ==========================================

client = None

if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)
    print("Gemini AI: Connected")
else:
    print("Gemini AI: API key missing")


# ==========================================
# 3. DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# 4. INITIALIZE DATABASE
# ==========================================

def initialize_database():

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS documents (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            filename TEXT NOT NULL,

            stored_filename TEXT NOT NULL,

            file_type TEXT NOT NULL,

            extracted_text TEXT NOT NULL,

            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    connection.commit()
    connection.close()

    print("Database initialized.")


initialize_database()


# ==========================================
# 5. CHECK ALLOWED FILE TYPES
# ==========================================

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==========================================
# 6. EXTRACT TEXT FROM PDF
# ==========================================

def extract_pdf_text(file_path):

    text = ""

    document = pymupdf.open(file_path)

    for page_number, page in enumerate(document, start=1):

        page_text = page.get_text()

        text += f"\n[Page {page_number}]\n"
        text += page_text

    document.close()

    return text


# ==========================================
# 7. EXTRACT TEXT FROM TXT
# ==========================================

def extract_txt_text(file_path):

    with open(
        file_path,
        "r",
        encoding="utf-8",
        errors="replace"
    ) as file:

        return file.read()


# ==========================================
# 8. EXTRACT TEXT FROM CSV
# ==========================================

def extract_csv_text(file_path):

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        errors="replace",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        rows = []

        for row_number, row in enumerate(reader, start=2):

            rows.append(
                f"[Row {row_number}] {row}"
            )

        return "\n".join(rows)


# ==========================================
# 9. HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template("index.html")


# ==========================================
# 10. UPLOAD EVIDENCE
# ==========================================

@app.route("/api/upload", methods=["POST"])
def upload_document():

    try:

        if "file" not in request.files:

            return jsonify({
                "error": "No file selected."
            }), 400

        uploaded_file = request.files["file"]

        if uploaded_file.filename == "":

            return jsonify({
                "error": "Please select a file."
            }), 400

        if not allowed_file(uploaded_file.filename):

            return jsonify({
                "error": "Only PDF, TXT and CSV files are supported."
            }), 400

        original_filename = secure_filename(
            uploaded_file.filename
        )

        extension = original_filename.rsplit(".", 1)[1].lower()

        unique_filename = str(uuid.uuid4()) + "." + extension

        file_path = os.path.join(
            UPLOAD_FOLDER,
            unique_filename
        )

        uploaded_file.save(file_path)

        # Extract document content

        if extension == "pdf":

            extracted_text = extract_pdf_text(file_path)

        elif extension == "txt":

            extracted_text = extract_txt_text(file_path)

        elif extension == "csv":

            extracted_text = extract_csv_text(file_path)

        else:

            extracted_text = ""

        if not extracted_text.strip():

            os.remove(file_path)

            return jsonify({
                "error": "No readable text found in this document."
            }), 400

        # Save document information in database

        connection = get_db_connection()

        connection.execute("""

            INSERT INTO documents (

                filename,
                stored_filename,
                file_type,
                extracted_text

            )

            VALUES (?, ?, ?, ?)

        """, (
            original_filename,
            unique_filename,
            extension,
            extracted_text
        ))

        connection.commit()
        connection.close()

        return jsonify({

            "success": True,

            "message": "Evidence uploaded successfully!",

            "filename": original_filename

        }), 200

    except Exception as error:

        print("UPLOAD ERROR:", error)

        return jsonify({
            "error": str(error)
        }), 500


# ==========================================
# 11. GET UPLOADED DOCUMENTS
# ==========================================

@app.route("/api/documents", methods=["GET"])
def get_documents():

    connection = get_db_connection()

    documents = connection.execute("""

        SELECT
            id,
            filename,
            file_type,
            uploaded_at

        FROM documents

        ORDER BY id DESC

    """).fetchall()

    connection.close()

    return jsonify({

        "documents": [
            dict(document)
            for document in documents
        ]

    })


# ==========================================
# 12. AI INVESTIGATION CHAT
# ==========================================

@app.route("/api/chat", methods=["POST"])
def chat():

    if client is None:

        return jsonify({
            "error": "Gemini API is not configured."
        }), 500

    try:

        data = request.get_json(silent=True) or {}

        question = data.get("question", "").strip()

        if not question:

            return jsonify({
                "error": "Please enter a question."
            }), 400

        # Retrieve uploaded evidence

        connection = get_db_connection()

        documents = connection.execute("""

            SELECT filename, extracted_text

            FROM documents

            ORDER BY id ASC

        """).fetchall()

        connection.close()

        if not documents:

            return jsonify({

                "answer": (
                    "No evidence documents have been uploaded. "
                    "Please upload evidence before asking questions."
                )

            }), 200

        # Prepare evidence for Gemini

        evidence = ""

        for document in documents:

            evidence += (
                f"\n\nDOCUMENT: {document['filename']}\n"
                f"{document['extracted_text'][:20000]}\n"
            )

        # Advanced forensic investigation prompt

        prompt = f"""
You are ForensicQuery AI, a careful digital forensic investigation assistant.

MISSION:
Answer the investigator's question using ONLY the uploaded evidence below.
The uploaded documents are the only source of factual information.

MANDATORY FORENSIC RULES:

1. Never invent, assume, or fill gaps in evidence.

2. Never make unsupported accusations or identify anyone as guilty without sufficient evidence.

3. Clearly label information as:

   - RECORDED FACT: Directly shown in an official record or document.
   - WITNESS STATEMENT: Something a person claims or recalls.
   - INFERENCE: A cautious interpretation supported by cited evidence.

4. Do not present a witness statement as independently verified fact.

5. Cite every important factual claim immediately using the exact filename and the most precise reference available.

6. For PDF evidence, cite the exact [Page N] marker supplied in the extracted text.

7. For CSV evidence, cite the exact [Row N] marker supplied in the extracted text.

8. For TXT evidence, cite the exact section heading if one is present. If there is no section heading, cite the filename and say "TXT text; no page/row numbering".

9. Never invent page numbers, row numbers, section headings, timestamps, or quotations.

10. If a precise reference is not present in the supplied evidence, say that the reference is unavailable.

11. If documents disagree, describe the conflict and cite both sources. Do not silently resolve it.

12. If the evidence does not answer the question, explicitly say:
"The available evidence is insufficient to determine this."

13. Calibrate confidence carefully. Confidence in a recorded entry is not the same as confidence in what actually happened.

14. Do not claim that the evidence is complete unless the documents establish that.

UPLOADED EVIDENCE:

{evidence}

INVESTIGATOR QUESTION:

{question}

RESPONSE FORMAT:

ANSWER:
Give a direct, neutral answer. Add citations immediately after each important factual claim in this format:

[Source: exact_filename | Reference: exact section/page/row]

EVIDENCE ANALYSIS:
For each relevant item, provide:

- Evidence type: Recorded fact / Witness statement / Inference
- What it supports
- Exact source citation

CONTRADICTIONS:
State any genuine contradictions and cite both sides.

If none are found in the supplied material, say:
"No direct contradictions were identified in the supplied evidence."

CONFIDENCE:
Choose High / Medium / Low and explain exactly what the confidence applies to.

Do not use High confidence for an inference that the evidence does not establish.

LIMITATIONS:
List missing records, unverified statements, gaps in the timeline, and anything the supplied evidence cannot establish.
"""

        # Gemini request with automatic retry

        last_error = None

        for attempt in range(3):

            try:

                print(
                    f"Sending request to Gemini... "
                    f"Attempt {attempt + 1}/3"
                )

                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=prompt
                )

                if not response.text:

                    raise Exception(
                        "Gemini returned an empty response."
                    )

                answer = response.text

                print("Gemini response received successfully.")

                return jsonify({

                    "success": True,

                    "answer": answer

                }), 200

            except Exception as error:

                last_error = error

                error_text = str(error).lower()

                temporary_error = any(term in error_text for term in [
                    "503",
                    "429",
                    "unavailable",
                    "high demand",
                    "server disconnected",
                    "connection",
                    "timeout",
                    "temporarily"
                ])

                if not temporary_error or attempt == 2:

                    break

                wait_time = 2 ** (attempt + 1)

                print(
                    f"Gemini temporarily unavailable. "
                    f"Retrying after {wait_time} seconds..."
                )

                time.sleep(wait_time)

        # All attempts failed

        print("GEMINI ERROR:", last_error)

        return jsonify({

            "error": (
                "Gemini AI is temporarily unavailable. "
                "Please try again in a moment."
            )

        }), 503

    except Exception as error:

        print("CHAT ERROR:", error)

        return jsonify({

            "error": "Unable to process the investigation request."

        }), 500


# ==========================================
# 13. FILE SIZE ERROR
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({

        "error": "File is too large. Maximum allowed size is 16 MB."

    }), 413


# ==========================================
# 14. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    print("\n====================================")
    print("       FORENSICQUERY AI")
    print(" Digital Investigation Assistant")
    print("====================================\n")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )