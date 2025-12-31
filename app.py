from flask import Flask, render_template, request, send_file, jsonify
import io
from docx import Document
import re
from textblob import TextBlob
import nltk
from nltk.corpus import stopwords

app = Flask(__name__)

# --- NLTK stopwords (with exception handling) ---
try:
    stop_words = set(stopwords.words('english'))
except LookupError:
    nltk.download('stopwords', quiet=True)
    stop_words = set(stopwords.words('english'))
except Exception as e:
    stop_words = set()
    print("Stopwords error:", e)

# --- Text Cleaning Function ---
def clean_text(
    text,
    remove_chars=False,
    remove_small_words=False,
    remove_punctuation=False,
    remove_extra_spaces=False,
    correct_spelling=False
):
    try:
        if remove_chars:
            text = re.sub(r'[^\S\n]+', ' ', text)
            text = re.sub(r'[\r\t]+', '', text).strip()

            if remove_small_words:
                text = ' '.join(w for w in text.split() if len(w) > 2)

            text = ' '.join(w for w in text.split() if w.lower() not in stop_words)

        if remove_punctuation:
            text = re.sub(r'[^\w\s]', '', text)

        if remove_extra_spaces:
            text = re.sub(r' +', ' ', text)
            text = re.sub(r'\n\s*\n+', '\n', text).strip()

        if correct_spelling and len(text.split()) <= 500:
            text = str(TextBlob(text).correct())

        return text

    except Exception as e:
        print("Text cleaning error:", e)
        return text  # return original text if error occurs

# --- Home Route ---
@app.route("/", methods=["GET", "POST"])
def index():
    cleaned_text = ""
    try:
        if request.method == "POST":
            raw_text = ""

            if "document" in request.files and request.files["document"].filename:
                file = request.files["document"]

                if file.filename.endswith(".txt"):
                    raw_text = file.read().decode("utf-8", errors="ignore")

                elif file.filename.endswith(".docx"):
                    doc = Document(file)
                    raw_text = "\n".join(p.text for p in doc.paragraphs)
            else:
                raw_text = request.form.get("raw_text", "")

            if raw_text.strip():
                cleaned_text = clean_text(
                    raw_text,
                    remove_chars="remove_chars" in request.form,
                    remove_small_words="remove_small_words" in request.form,
                    remove_punctuation="remove_punctuation" in request.form,
                    remove_extra_spaces="remove_extra_spaces" in request.form,
                    correct_spelling="correct_spelling" in request.form
                )

    except Exception as e:
        print("Index route error:", e)

    return render_template("index.html", cleaned_text=cleaned_text)

# --- Download Word Route ---
@app.route("/download", methods=["GET"])
def download():
    try:
        edited_text = request.args.get("text", "")
        if not edited_text:
            return "No text to download", 400

        doc = Document()
        for line in edited_text.split("\n"):
            doc.add_paragraph(line)

        output = io.BytesIO()
        doc.save(output)
        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name="cleaned_document.docx",
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )

    except Exception as e:
        print("Download error:", e)
        return "Error generating document", 500

# --- App Start ---
if __name__ == "__main__":
    try:
        app.run(debug=False)
    except Exception as e:
        print("App startup error:", e)
