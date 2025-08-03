import datetime
import json
import os
import requests
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import uuid
import time
from flask import request, jsonify
from new_functions import AudioUtils,TranscriptHandler,SentimentProcessor,FileHandler
from logging_setup import logger_level
app = Flask(__name__, template_folder='../frontend/templates')  # Adjust the template folder path
SERVER2_BASE_URL = "http://192.168.30.186:8002"  # Replace with the actual URL of your server2
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
logger_info  = logger_level("INFO", filename=os.path.basename(__file__))
logger_debug  = logger_level("DEBUG", filename=os.path.basename(__file__))
logger_error = logger_level("ERROR", filename=os.path.basename(__file__))
logger_warning = logger_level("WARNING", filename=os.path.basename(__file__))
logger_critical = logger_level("CRITICAL",filename=os.path.basename(__file__))
# CSV_FILE = "execution_details_21.csv"  # Define the CSV file name
CSV_FILE = "NewAPI_execution_Report.csv"
# TEST_RESPONSE_DIR = "/media/vocab/DATA/sravan/Testing_SpeechAPI/uploads/test_response"
TEST_RESPONSE_DIR = "/media/vocab/DATA/Vocab_Services_/DockerImage_CRED_ASR_/SomaSekhar/transcripts_"
os.makedirs(TEST_RESPONSE_DIR, exist_ok=True)
from datetime import datetime
@app.route('/')
def index():
 return render_template('index.html')

import os

@app.route('/upload', methods=['POST', 'GET'])
def upload_file():
    ostart_time = time.time()
    file_path = None
    audio_url = request.form.get('audio_url')
    json_file_path_new = None

    try:
        if audio_url:
            logger_info.info(f"Processing audio URL: {audio_url}")
            json_file_path_new = process_url_sync(audio_url)
            try:
                #output_directory = os.path.join(PROJECT_ROOT, "uploads")
                output_directory = "/media/vocab/DATA/Lal/gdrive_upload/Gdrive_uploads_folder"

                file_path = AudioUtils.download_and_convert_to_wav(audio_url, output_directory)
                audio_duration = AudioUtils.get_audio_duration(file_path)
                logger_info.info("Audio file downloaded and converted successfully.")
            except ValueError as ve:
                logger_error.error(f"ValueError: {str(ve)}")
                return jsonify({"error": str(ve)}), 400
            except RuntimeError as re:
                logger_error.error(f"RuntimeError: {str(re)}")
                return jsonify({"error": str(re)}), 500

        # Default data structure
        transcipt_conf_score = []
        all_transcriptions = []
        agent_transcript = []
        customer_transcript = []
        utterances, alternatives = [], []
        audio_duration = 0.0
        audio_file_name = "unknown"

        if json_file_path_new:
            transcipt_conf_score = TranscriptHandler.get_transcripts_with_confidence(json_file_path_new) or []
            all_transcriptions = TranscriptHandler.get_all_transcriptions(json_file_path_new) or []
            agent_transcript = TranscriptHandler.extract_agent_transcripts(json_file_path_new) or []
            customer_transcript = TranscriptHandler.extract_customer_transcripts(json_file_path_new) or []
            utterances, alternatives = SentimentProcessor.combine_data(transcipt_conf_score) or ([], [])

        if file_path:
            audio_duration = AudioUtils.get_audio_duration(file_path) or 0.0
            audio_file_name = os.path.basename(file_path)

        data = {
            "transcriptions": all_transcriptions,
            "agent_transcript": agent_transcript,
            "customer_transcript": customer_transcript,
            "alternatives": alternatives,
            "utterances": utterances,
            "call_duration": audio_duration,
            "silence/hold_duration": 121.98,
            "silence/hold_percentage": 39.045,
            "audio_file_name": audio_file_name,
            "id": str(uuid.uuid4()),
        }

        execution_time_asr = time.time() - ostart_time
        print("time_taken", execution_time_asr)

        # update_csv(audio_url, audio_duration, str(execution_time_asr))

        return jsonify(data), 200

    except FileNotFoundError as e:
        logger_error.error(f"File not found: {str(e)}")
        return jsonify({"error": f"File not found: {str(e)}"}), 500
    except Exception as e:
        logger_error.exception("An unexpected error occurred.")
        return jsonify({"error": str(e)}), 500
    finally:
        # Safely delete the JSON file if it exists
        # if json_file_path_new and os.path.exists(json_file_path_new):
        #     try:
        #         os.remove(json_file_path_new)
        #         logger_info.info(f"Deleted temporary JSON file: {json_file_path_new}")
        #     except Exception as delete_error:
        #         logger_error.warning(f"Failed to delete {json_file_path_new}: {delete_error}")
        if file_path and os.path.exists(file_path):
            try:
                #os.remove(file_path)
                logger_info.info(f"Deleted temporary audio file: {file_path}")
            except Exception as delete_error:
                logger_error.warning(f"Failed to delete audio file {file_path}: {delete_error}")


@app.route('/upload_file', methods=['POST'])
def upload_audio_file():
    ostart_time = time.time()
    json_file_path_new = None

    try:
        if 'audio_file' not in request.files:
            msg = "No audio file part in the request"
            logger_error.error(msg)
            print(msg)
            return jsonify({"error": msg}), 400
        
        audio_file = request.files['audio_file']

        if audio_file.filename == '':
            msg = "No selected file"
            logger_error.error(msg)
            print(msg)
            return jsonify({"error": msg}), 400

        logger_info.info(f"Received audio file: {audio_file.filename}")
        print(f"[INFO] Received audio file: {audio_file.filename}")

        # Send in-memory file to external API
        json_file_path_new = process_file_sync(audio_file)

        transcipt_conf_score = []
        all_transcriptions = []
        agent_transcript = []
        customer_transcript = []
        utterances, alternatives = [], []
        audio_duration = 0.0

        if json_file_path_new:
            print(f"[INFO] Processing JSON result: {json_file_path_new}")
            # transcipt_conf_score = TranscriptHandler.get_transcripts_with_confidence(json_file_path_new) or []
            all_transcriptions = TranscriptHandler.get_all_transcriptions(json_file_path_new) or []
            # agent_transcript = TranscriptHandler.extract_agent_transcripts(json_file_path_new) or []
            # customer_transcript = TranscriptHandler.extract_customer_transcripts(json_file_path_new) or []
            # utterances, alternatives = SentimentProcessor.combine_data(transcipt_conf_score) or ([], [])

        data = {
            "transcriptions": all_transcriptions,
            # "agent_transcript": agent_transcript,
            # "customer_transcript": customer_transcript,
            # "alternatives": alternatives,
            # "utterances": utterances,
            # "call_duration": audio_duration,
            # "silence/hold_duration": 121.98,
            # "silence/hold_percentage": 39.045,
            # "audio_file_name": audio_file.filename,
            # "id": str(uuid.uuid4()),
        }
        print(data)

        execution_time_asr = time.time() - ostart_time
        print(f"[INFO] Processing time: {execution_time_asr:.2f} seconds")

        # update_csv(audio_file.filename, audio_duration, str(execution_time_asr))

        return jsonify(data), 200

    except Exception as e:
        logger_error.exception("An unexpected error occurred.")
        print(f"[ERROR] Exception occurred: {str(e)}")
        return jsonify({"error": str(e)}), 500



# New endpoint for cred file upload

@app.route('/file_transcribe', methods=['POST'])
def file_transcribe_cred():
    ostart_time = time.time()
    json_file_path_new = None

    try:
        if 'audio_file' not in request.files:
            msg = "No audio file part in the request"
            logger_error.error(msg)
            print(msg)
            return jsonify({"error": msg}), 400
        
        audio_file = request.files['audio_file']

        if audio_file.filename == '':
            msg = "No selected file"
            logger_error.error(msg)
            print(msg)
            return jsonify({"error": msg}), 400

        logger_info.info(f"Received audio file: {audio_file.filename}")
        print(f"[INFO] Received audio file: {audio_file.filename}")

        # Send in-memory file to external API
        json_file_path_new = process_file_sync(audio_file)

        transcipt_conf_score = []
        all_transcriptions = []
        agent_transcript = []
        customer_transcript = []
        utterances, alternatives = [], []
        audio_duration = 0.0

        if json_file_path_new:
            print(f"[INFO] Processing JSON result: {json_file_path_new}")
            transcipt_conf_score = TranscriptHandler.get_transcripts_with_confidence(json_file_path_new) or []
            all_transcriptions = TranscriptHandler.get_all_transcriptions(json_file_path_new) or []
            agent_transcript = TranscriptHandler.extract_agent_transcripts(json_file_path_new) or []
            customer_transcript = TranscriptHandler.extract_customer_transcripts(json_file_path_new) or []
            utterances, alternatives = SentimentProcessor.combine_data(transcipt_conf_score) or ([], [])

        data = {
            "transcriptions": all_transcriptions,
            "agent_transcript": agent_transcript,
            "customer_transcript": customer_transcript,
            "alternatives": alternatives,
            "utterances": utterances,
            "call_duration": audio_duration,
            "silence/hold_duration": 121.98,
            "silence/hold_percentage": 39.045,
            "audio_file_name": audio_file.filename,
            "id": str(uuid.uuid4()),
        }

        execution_time_asr = time.time() - ostart_time
        print(f"[INFO] Processing time: {execution_time_asr:.2f} seconds")

        # update_csv(audio_file.filename, audio_duration, str(execution_time_asr))

        return jsonify(data), 200

    except Exception as e:
        logger_error.exception("An unexpected error occurred.")
        print(f"[ERROR] Exception occurred: {str(e)}")
        return jsonify({"error": str(e)}), 500
    


def process_url_sync(audio_url):
    """Function to send URL to external API and save response if successful."""
    # start_time = time.time()
    
    try:
        response = requests.post("http://localhost:5000/url_transcribe", data={"audio_url": audio_url})

        if response.status_code == 200:
            response_data = response.json()
            
            file_name = os.path.basename(audio_url).split("?")[0]
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
            unique_file_name = f"{timestamp, '_',file_name}.json"
            
            file_path = os.path.join(TEST_RESPONSE_DIR, unique_file_name)

            with open(file_path, "w") as json_file:
                json.dump(response_data, json_file, indent=4)

            logger_info.info(f"Saved successful response to {file_path}")
            return file_path

        else:
            logger_warning.warning(f"Skipping URL {audio_url}, received status {response.status_code}")
            return None

    except Exception as e:
        logger_error.error(f"Error processing {audio_url}: {str(e)}")
        return None

    # finally:
        # execution_time_new_asr = time.time() - start_time
        # update_csv(audio_url, audio_duration, None, execution_time_new_asr)


def process_file_sync(audio_file):
    """Send in-memory audio file to external API and save the response."""
    try:
        print(f"[INFO] Sending file to external API: {audio_file.filename}")
        files = {'file': (audio_file.filename, audio_file.stream, audio_file.mimetype)}
        response = requests.post("http://localhost:5000/transcribe", files=files)

        if response.status_code == 200:
            response_data = response.json()
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
            unique_file_name = f"{timestamp}_{audio_file.filename}.json"
            file_path = os.path.join(TEST_RESPONSE_DIR, unique_file_name)

            with open(file_path, "w") as json_file:
                json.dump(response_data, json_file, indent=4)

            logger_info.info(f"Saved successful response to {file_path}")
            print(f"[INFO] Saved response to {file_path}")
            return file_path

        else:
            msg = f"API returned status {response.status_code}"
            logger_warning.warning(msg)
            print(f"[WARN] {msg}")
            return None

    except Exception as e:
        logger_error.error(f"Error sending file to API: {str(e)}")
        print(f"[ERROR] Failed to send file to API: {str(e)}")
        return None



def update_csv(audio_url, audio_duration, execution_time_asr):
    """Updates or appends execution details to a CSV file using pandas."""

    try:
        # Set default values if audio_url parameter is missing
        audio_url = audio_url if audio_url is not None else "Unknown"
        
        # Try to read the existing CSV file, if it exists
        if os.path.exists(CSV_FILE):
            df = pd.read_csv(CSV_FILE,dtype=str)
        else:
            df = pd.DataFrame(columns=["Audio_URL", "Audio_Duration", 
                                     "Execution_time_asr"])
        
        # Check if row already exists for this audio_url
        existing_row = df[df["Audio_URL"] == audio_url]

        if not existing_row.empty:
            # Update the existing row
            index = existing_row.index[0]
            if execution_time_asr is not None:
                df.at[index, "Execution_time_asr"] = str(execution_time_asr)
            if audio_duration is not None:
                df.at[index, "Audio_Duration"] = str(audio_duration)
        else:
            # Append a new row
            execution_time_asr = execution_time_asr if execution_time_asr is not None else "0"
            audio_duration = audio_duration if audio_duration is not None else "0.0"
            new_row = {
                "Audio_URL": audio_url,
                "Audio_Duration": str(audio_duration),
                "Execution_time_asr": str(execution_time_asr)
            }
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        
        # Save back to the CSV file
        df.to_csv(CSV_FILE, index=False)
    
    except Exception as e:
        print(f"Skipping iteration due to error: {e}")  # Log the error and continue

if __name__ == '__main__':
    # infer.start_all(PROJECT_ROOT + "/languages")
    app.run(host='0.0.0.0',debug=False, port=10003)

