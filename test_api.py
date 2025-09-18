#!/usr/bin/env python3
"""
Test script to verify the PVGIS API integration works correctly.
Run this to test the server-side functionality.
"""

import json
import urllib.request
import urllib.error

def test_server_api():
    """Test the server API endpoint"""

    # Test data - using the same coordinates that failed (51.0, 12.0)
    test_data = {
        'lat': 51.0,
        'lon': 12.0,
        'peakPower': 10.0,
        'angle': 35.0,
        'aspect': 0.0
    }

    try:
        print("Testing server API endpoint...")

        # Create request
        url = 'http://localhost:8001/api/generate-solar-profile'
        data = json.dumps(test_data).encode('utf-8')

        req = urllib.request.Request(
            url,
            data=data,
            headers={'Content-Type': 'application/json'}
        )

        print("Sending request to server...")
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read().decode('utf-8'))

            if result['success']:
                print("✅ API call successful!")
                print(f"   Filename: {result['filename']}")
                print(f"   Data points: {result['datapoints']}")

                # Check if we have CSV data
                csv_lines = result['data'].strip().split('\n')
                print(f"   CSV lines: {len(csv_lines)}")
                print(f"   First few lines:")
                for i, line in enumerate(csv_lines[:5]):
                    print(f"     {line}")

                if len(csv_lines) > 1:
                    print("✅ CSV data looks good!")
                else:
                    print("❌ CSV data appears empty")

            else:
                print(f"❌ API call failed: {result.get('error', 'Unknown error')}")

    except urllib.error.HTTPError as e:
        print(f"❌ HTTP Error: {e.code} {e.reason}")
        try:
            error_data = json.loads(e.read().decode('utf-8'))
            print(f"   Error details: {error_data.get('error', 'No details')}")
        except:
            print("   Could not parse error response")

    except urllib.error.URLError as e:
        print(f"❌ Network Error: {e.reason}")
        print("Make sure the server is running on http://localhost:8001")

    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")

if __name__ == "__main__":
    test_server_api()
