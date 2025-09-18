#!/usr/bin/env python3
"""
Test the CSV parser with actual PVGIS response data.
"""

import urllib.request
import urllib.parse

def test_parser():
    """Test the parsing logic with real PVGIS data"""

    # Get the actual response from PVGIS
    params = {
        'lat': '51.0',
        'lon': '12.0',
        'usehorizon': '1',
        'startyear': '2019',
        'endyear': '2019',
        'pvcalculation': '1',
        'peakpower': '10.0',
        'pvtechchoice': 'crystSi',
        'mountingplace': 'free',
        'loss': '14',
        'trackingtype': '0',
        'angle': '35.0',
        'aspect': '0.0',
        'outputformat': 'csv',
        'components': '0'
    }

    base_url = 'https://re.jrc.ec.europa.eu/api/v5_3/seriescalc'
    url = f"{base_url}?{urllib.parse.urlencode(params)}"

    print("Fetching data from PVGIS...")
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            csv_text = response.read().decode('utf-8')

        print("Testing parser with real data...")

        # Now test our parsing logic
        lines = csv_text.strip().split('\n')
        print(f"Total lines: {len(lines)}")

        # Find the CSV header
        header_line_index = 0
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            if line.startswith('time,'):
                header_line_index = i
                print(f"Found CSV header at line {i}: {line}")
                break

        if header_line_index > 0:
            headers = lines[header_line_index].split(',')
            print(f"Headers: {[h.strip() for h in headers]}")

            # Look for P column
            p_column_index = None
            for i, header in enumerate(headers):
                if header.strip() == 'P':
                    p_column_index = i
                    print(f"Found P column at index {i}")
                    break

            if p_column_index is not None:
                # Try to parse some data
                data_start_index = header_line_index + 1
                print("First few data lines:")
                for i in range(min(5, len(lines) - data_start_index)):
                    line = lines[data_start_index + i]
                    values = line.split(',')
                    if len(values) > p_column_index:
                        try:
                            pv_value = float(values[p_column_index])
                            print(f"  Line {i+1}: P = {pv_value}")
                        except ValueError as e:
                            print(f"  Line {i+1}: Error parsing '{values[p_column_index]}': {e}")
            else:
                print("P column not found!")
        else:
            print("CSV header not found!")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_parser()
