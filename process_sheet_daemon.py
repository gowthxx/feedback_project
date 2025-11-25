# feedback_project/process_sheet_daemon.py
import time
import logging
from process_sheet import process_all

logging.basicConfig(
    level=logging.INFO,
    filename="logs/daemon.log",
    format="%(asctime)s %(levelname)s: %(message)s"
)

INTERVAL_SECONDS = 60  # change to 300 for 5 minutes

if __name__ == "__main__":
    logging.info("Starting daemon loop")
    while True:
        try:
            process_all()
        except Exception as e:
            logging.exception("Error during processing cycle")
        time.sleep(INTERVAL_SECONDS)
