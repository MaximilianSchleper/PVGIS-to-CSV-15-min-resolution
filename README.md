# PVGIS Solar Profile Generator

A minimal web tool to generate solar production profiles in 15-minute resolution using PVGIS data.

## Features

- **Simple web interface** - Run locally in your browser
- **15-minute resolution** - Generates exactly 35,040 data points per year (365 days × 24 hours × 4 quarters)
- **Fixed year 2019** - Uses PVGIS data for the year 2019
- **PV production calculation** - Includes system losses and array specifications
- **CSV export** - Downloads solar profile as CSV file

## How to Use

### 1. Start the Server

```bash
python3 server.py
```

Or if you have Python 2:

```bash
python server.py
```

### 2. Open in Browser

Navigate to: http://localhost:8000

### 3. Enter Parameters

- **Latitude/Longitude**: Location coordinates (decimal degrees)
- **Array Size**: PV system size in kW
- **Tilt Angle**: Panel inclination in degrees (0 = horizontal, 90 = vertical)
- **Azimuth**: Panel orientation in degrees (0 = South, 90 = West, -90 = East)

### 4. Generate CSV

Click "Generate Solar Profile CSV" to:
1. Send request to server (avoids CORS issues)
2. Server fetches hourly data from PVGIS API
3. Server interpolates to 15-minute resolution
4. Download CSV file with timestamps and PV production values

### 5. Testing (Optional)

To test the server API directly:

```bash
python3 test_api.py
```

This will test the API endpoint with sample data for Berlin and verify everything works.

## CSV Output Format

The generated CSV contains two columns:
- **Timestamp**: ISO format datetime (YYYY-MM-DD HH:MM)
- **PV_Production_Wh**: Solar production in watt-hours for each 15-minute interval

## Technical Details

- Uses PVGIS API v5.3 for data retrieval
- Linear interpolation from hourly to 15-minute resolution
- Includes standard system losses (14%)
- Fixed mounting system (no tracking)
- Crystalline silicon PV technology

## Requirements

- Python 3 (or Python 2)
- Internet connection for PVGIS API calls
- Modern web browser

## Troubleshooting

- **CORS errors**: ✅ **FIXED** - Server proxies all PVGIS API calls
- **"P column not found"**: ✅ **FIXED** - Parser now handles PVGIS response format correctly
- **API limits**: PVGIS allows 30 calls per second per IP
- **Large files**: CSV contains ~35,000 rows - ensure sufficient disk space
- **Server not starting**: Make sure Python 3 is available and all dependencies are installed
- **Network errors**: Check your internet connection for PVGIS API access
- **Empty CSV**: Verify your location coordinates are valid and within PVGIS coverage area

## Example Usage

For a 10kW system in Berlin (52.52°N, 13.41°E) with 35° tilt and south-facing:

1. Latitude: 52.5200
2. Longitude: 13.4050
3. Array Size: 10.0
4. Tilt Angle: 35.0
5. Azimuth: 0

This will generate a CSV file with solar production data for the entire year 2019.
