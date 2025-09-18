#!/usr/bin/env python3
"""
Debug script to test PVGIS API directly and see what response format we get.
"""

import urllib.request
import urllib.parse

def test_pvgis_direct():
    """Test PVGIS API directly to see response format"""

    # Same parameters that are failing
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

    print(f"Testing PVGIS API directly:")
    print(f"URL: {url}")
    print()

    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            print(f"Response status: {response.status}")
            print(f"Response headers: {dict(response.headers)}")
            print()

            response_text = response.read().decode('utf-8')
            print(f"Response length: {len(response_text)} characters")
            print()

            # Show first 1000 characters
            print("First 1000 characters of response:")
            print("=" * 50)
            print(response_text[:1000])
            print("=" * 50)
            print()

            # Show all lines
            lines = response_text.strip().split('\n')
            print(f"Total lines: {len(lines)}")
            print()

            if lines:
                print("Header line:")
                print(lines[0])
                print()

                if len(lines) > 1:
                    print("First data line:")
                    print(lines[1])
                    print()

                    # Check for PV production indicators
                    header = lines[0]
                    if 'P' in header:
                        print("✅ Found 'P' in header - PV production column exists")
                    else:
                        print("❌ No 'P' in header - PV production column missing")

                    if 'power' in header.lower():
                        print("✅ Found 'power' in header")
                    else:
                        print("❌ No 'power' in header")

                    # Check data line for numeric values
                    data_line = lines[1]
                    values = data_line.split(',')
                    numeric_count = 0
                    for i, value in enumerate(values):
                        try:
                            float(value.strip())
                            numeric_count += 1
                            if numeric_count <= 3:  # Show first 3 numeric values
                                print(f"  Numeric value at column {i}: {value.strip()}")
                        except ValueError:
                            continue

                    print(f"Total numeric columns: {numeric_count}")

    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_pvgis_direct()
