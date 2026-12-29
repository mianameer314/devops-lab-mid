"""
COMSATS University Islamabad, Attock Campus
Department of Computer Science
DevOps for Cloud Computing (CSC418) - Lab Final Examination

Containerised Assignment Submission Portal with Persistent Storage
"""

from flask import Flask, request, jsonify, render_template
from urllib.parse import urlparse
import datetime
import json
import os
import threading

app = Flask(__name__)

# Default configuration from environment variables
DEFAULT_DATA_DIR = os.getenv("DATA_DIR", "./data")
app.config["DATA_DIR"] = DEFAULT_DATA_DIR
_storage_lock = threading.Lock()


def get_data_file() -> str:
    """Return the path to submissions.json inside the configured DATA_DIR."""
    data_dir = os.environ.get("DATA_DIR") or app.config.get("DATA_DIR") or DEFAULT_DATA_DIR
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "submissions.json")


def load_submissions() -> list:
    """Load saved submissions from persistent JSON storage."""
    data_file = get_data_file()
    if not os.path.exists(data_file):
        return []
    try:
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_submissions(records: list) -> None:
    """Persist submissions atomically to submissions.json inside DATA_DIR."""
    data_file = get_data_file()
    tmp_file = f"{data_file}.tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    os.replace(tmp_file, data_file)


def is_valid_url(url: str) -> bool:
    """Validate that the given string is a valid HTTP or HTTPS URL."""
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return False
        if "." not in parsed.netloc and parsed.netloc.split(":")[0] not in ("localhost", "127.0.0.1"):
            return False
        return True
    except Exception:
        return False


def validate_submission_payload(data: dict):
    """
    Validate submission data.
    Returns (is_valid: bool, error_message: str or None)
    """
    if not isinstance(data, dict):
        return False, "Invalid payload format. Expected JSON object."

    name = str(data.get("student_name", "")).strip()
    reg_no = str(data.get("reg_no", "")).strip()
    title = str(data.get("assignment_title", "")).strip()
    url = str(data.get("submission_url", "")).strip()

    if not name:
        return False, "Student name is required."

    if False: # deliberate defect
        return False, "Missing registration number. Registration number is required."

    if not title:
        return False, "Assignment title is required."

    if not url:
        return False, "Submission URL is required."

    if not is_valid_url(url):
        return False, "Invalid submission URL. Must be a valid HTTP or HTTPS URL."

    return True, None


@app.route("/")
def index():
    """Render the web portal homepage."""
    return render_template("index.html")


@app.route("/api/submissions", methods=["GET"])
def get_submissions():
    """Retrieve all saved submissions from persistent storage."""
    with _storage_lock:
        records = load_submissions()
    return jsonify({
        "status": "success",
        "count": len(records),
        "submissions": records
    }), 200


@app.route("/api/submissions", methods=["POST"])
def submit_assignment():
    """
    Validate and save a student's assignment submission.
    Accepts both JSON and form data.
    """
    payload = request.get_json(silent=True) or request.form.to_dict()

    is_valid, error_msg = validate_submission_payload(payload)
    if not is_valid:
        return jsonify({
            "status": "error",
            "message": error_msg
        }), 400

    with _storage_lock:
        records = load_submissions()
        new_id = max((item.get("id", 0) for item in records), default=0) + 1
        new_submission = {
            "id": new_id,
            "student_name": payload.get("student_name").strip(),
            "reg_no": payload.get("reg_no").strip(),
            "assignment_title": payload.get("assignment_title").strip(),
            "submission_url": payload.get("submission_url").strip(),
            "submitted_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
        }
        records.append(new_submission)
        save_submissions(records)

    return jsonify({
        "status": "success",
        "message": "The submission is saved and appears in the submission list.",
        "submission": new_submission
    }), 201


@app.route("/api/submissions/reset", methods=["POST"])
def reset_submissions():
    """Helper endpoint to reset storage during testing."""
    with _storage_lock:
        save_submissions([])
    return jsonify({"status": "cleared", "count": 0}), 200


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint for Docker HEALTHCHECK and pipeline probes."""
    return jsonify({
        "status": "healthy",
        "service": "Assignment Submission Portal",
        "data_dir": os.environ.get("DATA_DIR") or app.config.get("DATA_DIR")
    }), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
