# PVGIS API Quick Reference

This document summarizes the essentials for using the PVGIS API to simulate hourly solar production data.

---

## 1. Solar Radiation Databases

| Database        | Type        | Years      | Resolution           | Notes                                                                 |
|-----------------|-------------|------------|----------------------|-----------------------------------------------------------------------|
| PVGIS-SARAH3    | Satellite   | 2005-2023  | 0.05° x 0.05° (~5km) | Default for Europe, Central Asia, Africa, S. America (PVGIS 5.3)      |
| PVGIS-SARAH2    | Satellite   | 2005-2020  | 0.05° x 0.05° (~5km) | Default for Europe, Asia, Africa, S. America <20°S (PVGIS 5.2)        |
| PVGIS-NSRDB     | Satellite   | 2005-2015  | 0.038° x 0.038° (~4km)| Default for Americas >20°S (PVGIS 5.2)                                |
| PVGIS-ERA5      | Reanalysis  | 2005-2023  | 0.25° x 0.25° (~25km)| Default for areas not covered by satellite DBs                        |
| PVGIS-SARAH     | Satellite   | 2005-2016  | 0.05° x 0.05° (~5km) | Deprecated, use SARAH3                                                |

**API Rate Limit:** 30 calls/second per IP. Exceeding this returns HTTP 429.

---

## 2. API Endpoints

- **PVGIS 5.3:**  
  `https://re.jrc.ec.europa.eu/api/v5_3/tool_name?param1=value1&param2=value2...`
- **PVGIS 5.2:**  
  `https://re.jrc.ec.europa.eu/api/v5_2/tool_name?param1=value1&param2=value2...`
- **Legacy (until ~Sep 2024):**  
  `https://re.jrc.ec.europa.eu/api/tool_name?param1=value1&param2=value2...` (serves 5.2)

**tool_name options:**  
`PVcalc`, `SHScalc`, `MRcalc`, `DRcalc`, `seriescalc`, `tmy`, `printhorizon`

**Note:**  
- Only the HTTP GET method is supported.  
- HEAD returns 204 (No Content) for existence check.  
- Other methods return 405.

**CORS:**  
- No AJAX/browser direct access.  
- Use server-side requests only.

---

## 3. Hourly Radiation API (`seriescalc`)

### Required Parameters

| Name           | Type | Required | Default         | Description                                                                                  |
|----------------|------|----------|-----------------|----------------------------------------------------------------------------------------------|
| lat            | F    | Yes      | -               | Latitude (decimal degrees, south negative)                                                   |
| lon            | F    | Yes      | -               | Longitude (decimal degrees, west negative)                                                   |

### Optional Parameters

| Name               | Type | Default         | Description                                                                                  |
|--------------------|------|-----------------|----------------------------------------------------------------------------------------------|
| usehorizon         | I    | 1               | 1 = consider horizon shadows                                                                 |
| userhorizon        | L    | -               | List of horizon heights (deg), e.g. `0,10,20,30,40,15,25,5` (N, NE, E, SE, S, SW, W, NW)    |
| raddatabase        | T    | default DB      | Radiation DB: `PVGIS-SARAH`, `PVGIS-NSRDB`, `PVGIS-ERA5`, etc.                              |
| startyear          | I    | DB min year     | First year of output                                                                         |
| endyear            | I    | DB max year     | Last year of output                                                                          |
| pvcalculation      | I    | 0               | 1 = include PV production estimation                                                         |
| peakpower          | F    | -               | PV system power (kW), required if `pvcalculation=1`                                          |
| pvtechchoice       | T    | "crystSi"       | PV tech: `crystSi`, `CIS`, `CdTe`, `Unknown`                                                 |
| mountingplace      | T    | "free"          | Mounting: `free` or `building`                                                               |
| loss               | F    | -               | System losses (%), required if `pvcalculation=1`                                             |
| trackingtype       | I    | 0               | 0=fixed, 1=1-axis N-S, 2=2-axis, 3=vertical, 4=1-axis E-W, 5=inclined N-S                   |
| angle              | F    | 0               | Inclination (deg), not for 2-axis                                                            |
| aspect             | F    | 0               | Azimuth (deg): 0=south, 90=west, -90=east, not for tracking                                  |
| optimalinclination | I    | 0               | 1=calculate optimal inclination, not for 2-axis                                              |
| optimalangles      | I    | 0               | 1=calculate optimal inclination & azimuth, not for tracking                                  |
| components         | I    | 0               | 1=output beam, diffuse, reflected; 0=global only                                             |
| outputformat       | T    | "csv"           | "csv", "basic" (data only), or "json"                                                        |
| browser            | I    | 0               | 1=for browser download                                                                       |

**Type Legend:**  
F = float, I = integer, L = list, T = text

---

### Example: Minimal API Call