#!/usr/bin/env python3
"""
Simple HTTP server to serve the PVGIS Solar Profile Generator locally.
Run this script and open http://localhost:8000 in your browser.
"""

import http.server
import socketserver
import os
from urllib.parse import unquote, urlencode
import mimetypes
import json
import urllib.request
import urllib.error
import csv
import io

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):

    def fetch_pvgis_data(self, lat, lon, peak_power, angle, aspect):
        """Fetch hourly PVGIS data for 2019"""
        base_url = 'https://re.jrc.ec.europa.eu/api/v5_3/seriescalc'

        params = {
            'lat': str(lat),
            'lon': str(lon),
            'usehorizon': '1',
            'startyear': '2019',
            'endyear': '2019',
            'pvcalculation': '1',
            'peakpower': str(peak_power),
            'pvtechchoice': 'crystSi',
            'mountingplace': 'free',
            'loss': '14',  # Standard system losses
            'trackingtype': '0',  # Fixed mounting
            'angle': str(angle),
            'aspect': str(aspect),
            'outputformat': 'csv',
            'components': '0'  # Global radiation only (might help with column format)
        }

        url = f"{base_url}?{urlencode(params)}"
        print(f"PVGIS API URL: {url}")

        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                if response.status != 200:
                    print(f"PVGIS API returned status {response.status}")
                    print(f"Response headers: {dict(response.headers)}")
                    response_text = response.read().decode('utf-8')
                    print(f"Response body: {response_text[:500]}...")
                    raise Exception(f"PVGIS API returned status {response.status}")

                response_text = response.read().decode('utf-8')
                print(f"Response length: {len(response_text)} characters")

                # Check if response contains PV data
                if 'P' not in response_text and 'power' not in response_text.lower():
                    print("WARNING: Response doesn't seem to contain PV production data")
                    print("First 500 characters of response:")
                    print(response_text[:500])

                return response_text

        except urllib.error.URLError as e:
            raise Exception(f"Network error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error fetching PVGIS data: {str(e)}")

    def parse_pvgis_csv(self, csv_text):
        """Parse PVGIS CSV response and extract PV production data"""
        lines = csv_text.strip().split('\n')
        if len(lines) < 2:
            raise Exception("Invalid CSV response from PVGIS")

        # Debug: Print first few lines to see the format
        print("CSV Response format (first 5 lines):")
        for i, line in enumerate(lines[:5]):
            print(f"  Line {i}: {line}")

        # Skip metadata lines and find the actual CSV headers
        # The format has metadata at the top, then a blank line, then CSV headers
        header_line_index = 0
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:  # Skip blank lines
                continue
            if line.startswith('time,'):  # This is the CSV header line
                header_line_index = i
                print(f"Found CSV header at line {i}: {line}")
                break
            elif ':' in line and not line.startswith('time'):  # Skip metadata lines
                continue

        if header_line_index == 0:
            # Fallback: look for any line that looks like CSV headers
            for i, line in enumerate(lines):
                if ',' in line and not ':' in line[:20]:  # Line with commas but not timestamps
                    parts = line.split(',')
                    if len(parts) > 3 and all(part.strip() for part in parts[:3]):  # At least 3 non-empty parts
                        header_line_index = i
                        print(f"Using fallback header at line {i}: {line}")
                        break

        if header_line_index >= len(lines):
            raise Exception("Could not find CSV header line in response")

        # Parse the actual CSV headers
        headers = lines[header_line_index].split(',')
        print(f"Available columns: {[h.strip() for h in headers]}")

        # Start parsing from the line after headers
        data_start_index = header_line_index + 1

        # Try different possible column names for PV production
        pv_column_names = ['P', 'P(W)', 'PV_power', 'PV production', 'Production', 'Power']
        p_column_index = None

        for i, header in enumerate(headers):
            header_clean = header.strip()
            if header_clean in pv_column_names:
                p_column_index = i
                print(f"Found PV column: '{header_clean}' at index {i}")
                break

        # If not found, try to find any column that might contain production data
        if p_column_index is None:
            print("Standard PV column not found, looking for alternatives...")
            for i, header in enumerate(headers):
                header_clean = header.strip().lower()
                if any(keyword in header_clean for keyword in ['power', 'production', 'pv', 'p(w)']):
                    p_column_index = i
                    print(f"Found alternative PV column: '{headers[i].strip()}' at index {i}")
                    break

        if p_column_index is None:
            # Print all headers for debugging
            print("All available headers:")
            for i, header in enumerate(headers):
                print(f"  {i}: '{header.strip()}'")

            # Try to find numeric columns that might contain production data
            print("Looking for numeric columns that might contain production data...")
            sample_values = lines[data_start_index].split(',') if data_start_index < len(lines) else []
            numeric_columns = []
            for i, (header, value) in enumerate(zip(headers, sample_values)):
                try:
                    float(value.strip())
                    print(f"  Numeric column {i}: '{header.strip()}' = {value.strip()}")
                    numeric_columns.append(i)
                except ValueError:
                    continue

            # If we have numeric columns, ask user to choose or try common radiation columns
            if numeric_columns:
                print(f"Found {len(numeric_columns)} numeric columns")
                # Try to find Global Horizontal Irradiance (GHI) or similar
                for i in numeric_columns:
                    header_lower = headers[i].strip().lower()
                    if any(keyword in header_lower for keyword in ['ghi', 'global', 'horizontal', 'irradiance']):
                        print(f"Using radiation column '{headers[i].strip()}' for manual PV calculation")
                        p_column_index = i
                        break

                # If still not found, use the first numeric column as fallback
                if p_column_index is None:
                    p_column_index = numeric_columns[0]
                    print(f"Using first numeric column '{headers[numeric_columns[0]].strip()}' as fallback")
            else:
                raise Exception("No numeric columns found in response. The API might not be returning the expected data format.")

        hourly_data = []
        data_points_found = 0

        # Process data lines (start from data_start_index)
        for line_num, line in enumerate(lines[data_start_index:], data_start_index):
            if not line.strip():
                continue
            values = line.split(',')
            if len(values) > p_column_index:
                try:
                    pv_value = float(values[p_column_index])
                    hourly_data.append(pv_value)
                    data_points_found += 1

                    # Print first few data points for verification
                    if data_points_found <= 5:
                        print(f"  Data point {data_points_found}: {pv_value} Wh")

                except (ValueError, IndexError) as e:
                    if data_points_found == 0:  # Only show errors for first few failures
                        print(f"  Warning: Could not parse value at line {line_num}, column {p_column_index}: '{values[p_column_index] if len(values) > p_column_index else 'N/A'}'")
                    continue

        print(f"Total data points extracted: {len(hourly_data)}")

        if len(hourly_data) == 0:
            raise Exception("No valid PV production data found in response")

        return hourly_data

    def calculate_pv_from_radiation(self, radiation_data, peak_power, angle):
        """Calculate PV production from radiation data (fallback method)"""
        # Simple PV calculation: Power = Irradiance * Efficiency * Peak Power
        # Efficiency factors for crystalline silicon panels
        efficiency = 0.15  # 15% module efficiency
        system_efficiency = 0.85  # 85% system efficiency (includes losses)

        pv_data = []
        for irradiance in radiation_data:  # irradiance in Wh/m²
            # Convert irradiance to power production in Wh
            # Formula: PV_power = Irradiance * Area * Efficiency * System_Efficiency
            # Area is implicit in the peak_power scaling
            pv_power = irradiance * efficiency * system_efficiency * (peak_power / 1000)  # peak_power in kW
            pv_data.append(pv_power)

        print(f"Calculated PV production from radiation data using {len(pv_data)} data points")
        return pv_data

    def interpolate_hourly_to_15min(self, hourly_data):
        """Interpolate hourly data to 15-minute resolution"""
        interpolated = []
        points_per_hour = 4  # 15 minutes = 4 points per hour
        total_points = 365 * 24 * points_per_hour  # 35040 points

        # Interpolate between consecutive hours
        for hour in range(len(hourly_data) - 1):
            current_value = hourly_data[hour]
            next_value = hourly_data[hour + 1]

            # Linear interpolation between current and next hour
            for quarter in range(points_per_hour):
                fraction = quarter / points_per_hour
                interpolated_value = current_value + (next_value - current_value) * fraction
                interpolated.append(interpolated_value)

        # Handle the last hour (repeat the last value)
        last_value = hourly_data[-1]
        for quarter in range(points_per_hour):
            interpolated.append(last_value)

        # Ensure we have exactly 35040 points
        while len(interpolated) < total_points:
            interpolated.append(last_value)

        return interpolated[:total_points]

    def generate_csv_data(self, interpolated_data, lat, lon):
        """Generate CSV data with timestamps and PV production"""
        csv_output = io.StringIO()
        writer = csv.writer(csv_output)

        # Write header
        writer.writerow(['Timestamp', 'PV_Production_Wh'])

        # Generate timestamps for 2019
        from datetime import datetime, timedelta
        start_date = datetime(2019, 1, 1)

        for i, pv_value in enumerate(interpolated_data):
            # Calculate timestamp for each 15-minute interval
            current_time = start_date + timedelta(minutes=15 * i)
            timestamp = current_time.strftime('%Y-%m-%d %H:%M')
            writer.writerow([timestamp, f"{pv_value:.2f}"])

        return csv_output.getvalue()

    def do_POST(self):
        """Handle POST requests for API calls"""
        if self.path == '/api/generate-solar-profile':
            try:
                # Read POST data
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length).decode('utf-8')

                # Parse JSON data
                params = json.loads(post_data)
                lat = float(params['lat'])
                lon = float(params['lon'])
                peak_power = float(params['peakPower'])
                angle = float(params['angle'])
                aspect = float(params['aspect'])

                # Fetch data from PVGIS
                print(f"Fetching PVGIS data for {lat}, {lon}...")
                csv_text = self.fetch_pvgis_data(lat, lon, peak_power, angle, aspect)

                # Parse and interpolate data
                print("Parsing and interpolating data...")
                try:
                    hourly_data = self.parse_pvgis_csv(csv_text)
                    print(f"Successfully parsed {len(hourly_data)} hours of PV production data")
                except Exception as parse_error:
                    print(f"Failed to parse PV production data: {parse_error}")
                    print("Attempting to calculate PV from radiation data...")

                    # Try to parse as radiation data and calculate PV production
                    try:
                        # Re-parse looking for radiation columns
                        lines = csv_text.strip().split('\n')
                        headers = lines[0].split(',')
                        radiation_data = []

                        # Look for GHI (Global Horizontal Irradiance) column
                        ghi_index = None
                        for i, header in enumerate(headers):
                            if 'G' in header.strip() or 'global' in header.strip().lower():
                                ghi_index = i
                                print(f"Found radiation column: '{header.strip()}' at index {i}")
                                break

                        if ghi_index is None:
                            # Try first numeric column
                            sample_values = lines[1].split(',') if len(lines) > 1 else []
                            for i, value in enumerate(sample_values):
                                try:
                                    float(value.strip())
                                    ghi_index = i
                                    print(f"Using numeric column {i}: '{headers[i].strip()}'")
                                    break
                                except ValueError:
                                    continue

                        if ghi_index is not None:
                            for line in lines[1:]:
                                if not line.strip():
                                    continue
                                values = line.split(',')
                                if len(values) > ghi_index:
                                    try:
                                        radiation_value = float(values[ghi_index])
                                        radiation_data.append(radiation_value)
                                    except (ValueError, IndexError):
                                        continue

                            print(f"Extracted {len(radiation_data)} radiation data points")
                            hourly_data = self.calculate_pv_from_radiation(radiation_data, peak_power, angle)
                        else:
                            raise Exception("Could not find radiation data column")

                    except Exception as calc_error:
                        raise Exception(f"Failed to parse data: {parse_error}. Also failed radiation calculation: {calc_error}")

                interpolated_data = self.interpolate_hourly_to_15min(hourly_data)

                # Generate CSV
                print("Generating CSV...")
                csv_content = self.generate_csv_data(interpolated_data, lat, lon)

                # Send response
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()

                filename = f"solar_profile_2019_{lat}_{lon}.csv"
                response_data = {
                    'success': True,
                    'filename': filename,
                    'data': csv_content,
                    'datapoints': len(interpolated_data)
                }

                self.wfile.write(json.dumps(response_data).encode('utf-8'))

            except Exception as e:
                print(f"Error: {str(e)}")
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({
                    'success': False,
                    'error': str(e)
                }).encode('utf-8'))
        else:
            self.send_error(404, "Endpoint not found")

    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        # Decode URL path
        path = unquote(self.path)

        # Default to index.html if root is requested
        if path == '/':
            path = '/index.html'

        # Build full file path
        filepath = os.path.join(os.getcwd(), path.lstrip('/'))

        # Check if file exists
        if os.path.exists(filepath) and os.path.isfile(filepath):
            # Get MIME type
            content_type, _ = mimetypes.guess_type(filepath)
            if content_type is None:
                content_type = 'application/octet-stream'

            # Read and serve file
            try:
                with open(filepath, 'rb') as f:
                    content = f.read()

                self.send_response(200)
                self.send_header('Content-type', content_type)
                self.send_header('Content-length', len(content))
                self.end_headers()
                self.wfile.write(content)

            except Exception as e:
                self.send_error(500, f"Server error: {str(e)}")
        else:
            self.send_error(404, "File not found")

    def log_message(self, format, *args):
        # Suppress log messages for cleaner output
        return

def main():
    port = 8000

    with socketserver.TCPServer(("", port), CustomHTTPRequestHandler) as httpd:
        print("=" * 60)
        print("PVGIS Solar Profile Generator Server")
        print("=" * 60)
        print(f"Server running at: http://localhost:{port}")
        print("Open this URL in your web browser")
        print("Press Ctrl+C to stop the server")
        print("=" * 60)

        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")
            httpd.shutdown()

if __name__ == "__main__":
    main()
