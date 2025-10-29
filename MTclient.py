
import socket
import json
import logging
from time import sleep
import os

SERVER_IP = "127.0.0.1"
SERVER_PORT = 5000
LOG_FILE = "client.log"

SHARED_KEY = os.getenv("SHARED_KEY")
if not SHARED_KEY:
    raise EnvironmentError("Missing SHARED_KEY environment variable.")

logging.basicConfig(filename=LOG_FILE,
                    level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")

def log_event(message):
    print(message)
    logging.info(message)

# client request user input
def request_forecast():
    city = input("Enter city name: ")

    request = {
        "city": city,
        "key": SHARED_KEY
    }
    max_retries = 5
    retries = 0
    while retries < max_retries:   # check authentication of shared key with server
        try:
            log_event(f"Connecting to server {SERVER_IP}:{SERVER_PORT}...")
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((SERVER_IP, SERVER_PORT))
                s.send(json.dumps(request).encode())

                data = s.recv(1024).decode()
                if not data:
                    raise ConnectionError("Empty response from server.")

                response = json.loads(data)

                if "error" in response:
                    log_event(f"Server error: {response['error']}")
                else:
                    log_event(f"Forecast for {response['city']}: {response['forecast']}")
                break

        except ConnectionRefusedError: # this supports the fault tolerance testing
            retries += 1
            log_event(f"Server unavailable. Retry {retries}/{max_retries} in 5 seconds...")
            sleep(5)
        except Exception as e:
            log_event(f"Client error: {e}")
            break
    else:
        log_event(f"Max retries reached. Please try again later.")

if __name__ == "__main__":
    request_forecast()
