import socket
import json
import requests
import logging
from statistics import mean
from datetime import datetime
import os
#key to share between client & server (security layer)
SHARED_KEY = os.getenv("SHARED_KEY")
if not SHARED_KEY:
    raise EnvironmentError("Missing SHARED_KEY environment variable.")

# Server ip & port
HOST = "127.0.0.1"
PORT = 5000

# Public Weather API
WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.41&hourly=temperature_2m"


LOG_FILE = "server.log"

logging.basicConfig(filename=LOG_FILE,
                    level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")

def log_event(message):
    print(message)
    logging.info(message)

# collects weather data from api
def fetch_weather_data(city):
    try:
        # Map of supported cities to their coordinates
        CITY_COORDS = {
            "new york": (40.71, -74.01),
            "berlin": (52.52, 13.41),
            "london": (51.51, -0.13),
            "tokyo": (35.68, 139.76),
            "paris": (48.85, 2.35),
            "toronto": (43.65, -79.38),
            "los angeles": (34.05, -118.25),
        }

        # Normalize and lookup city name
        coords = CITY_COORDS.get(city.lower())
        if not coords:
            log_event(f"City '{city}' not found in coordinate list. Defaulting to Berlin.")
            coords = CITY_COORDS["berlin"]

        lat, lon = coords

        # Fetch from Open-Meteo API
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m",
        }
        response = requests.get(url, params=params, timeout=8)
        data = response.json()

        # Extract temperature data
        temps = data.get("hourly", {}).get("temperature_2m", [])
        if not temps:
            raise ValueError("No temperature data found in API response.")

        # Compute average of next 12 hours
        avg_temp = mean(temps[:12])
        return round(avg_temp, 2)

    except Exception as e:
        log_event(f"Error fetching weather data: {e}")
        return None



def run_server():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind((HOST, PORT))
    server_socket.listen(1)
    log_event(f"Server started on {HOST}:{PORT}")

    while True:
        log_event("Waiting for a client connection...")
        conn, addr = server_socket.accept()
        log_event(f"Connected by {addr}")

        try:
            data = conn.recv(1024).decode()
            if not data:
                continue

            request = json.loads(data)
            city = request.get("city")
            key = request.get("key")

            # security check of shared key
            if key != SHARED_KEY:
                response = {"error": "Access denied. Invalid key."}
                conn.send(json.dumps(response).encode())
                log_event(f"Authentication failed for {addr}")
                conn.close()
                continue

            log_event(f"Authentication successful for {addr} | City: {city}")

            # Fetch Forecast
            avg_temp = fetch_weather_data(city)
            if avg_temp is not None:
                response = {
                    "city": city,
                    "forecast": f"Average temperature next 12 hours: {avg_temp}°C",
                    "timestamp": datetime.utcnow().isoformat()
                }
                conn.send(json.dumps(response).encode())
                log_event(f"Forecast sent to {addr}: {response}")
            else:
                response = {"error": "Weather data unavailable."}
                conn.send(json.dumps(response).encode())
                log_event("Weather API error.")
        except Exception as e:
            log_event(f"Server error: {e}")
        finally:
            conn.close()
            log_event(f"Connection with {addr} closed.")

if __name__ == "__main__":
    run_server()

