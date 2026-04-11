# PetrolPrices API

A small Flask API that fetches nearby petrol prices from petrolprices.com and exposes an average petrol price endpoint.

## What it does

- Calls the petrolprices.com geojson endpoint
- Extracts price values from `data.features[].properties.price`
- Returns a JSON average price in pence
- Includes a debug mode at `/petrolprices?debug=1`

## Defaults

The service defaults to the centre of London:

- `PETROL_LAT=51.5074`
- `PETROL_LNG=-0.1278`

## Run locally

1. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

2. Run the app (development):

```bash
python petrolprices.py
```

For production, use gunicorn:

```bash
gunicorn --bind 0.0.0.0:5000 petrolprices:app
```

3. Use the endpoint:

```bash
curl http://127.0.0.1:5000/petrolprices
```

4. Enable debug output:

```bash
curl http://127.0.0.1:5000/petrolprices?debug=1
```

5. Health check:

```bash
curl http://127.0.0.1:5000/health
```

## Docker

Build the container locally:

```bash
docker build -t petrolpricesapi .
```

Run it:

```bash
docker run -p 5000:5000 petrolpricesapi
```

Override the location with environment variables:

```bash
docker run -e PETROL_LAT=51.5074 -e PETROL_LNG=-0.1278 -p 5000:5000 petrolpricesapi
```

## Home Assistant Integration

You can integrate this API with Home Assistant as a REST sensor to monitor petrol prices. The API returns the average price in pence (e.g., 1574 for £15.74). Add the following to your `configuration.yaml`:

```yaml
sensor:
  - platform: rest
    resource: http://your-api-host:5000/petrolprices
    name: Petrol Price Average
    value_template: "£{{ (value_json.average_pence / 1000) | round(3) }}"
    scan_interval: 3600  # Update every hour
```

This displays the price as £1.574 (for 1574 pence). Replace `http://your-api-host:5000` with your actual API endpoint.

For a pence-based sensor:

```yaml
sensor:
  - platform: rest
    resource: http://your-api-host:5000/petrolprices
    name: Petrol Price Average Pence
    value_template: "{{ value_json.average_pence / 10 }}"
    unit_of_measurement: "p"
    scan_interval: 3600
```

This displays as 157.4p.

## GitHub Container Registry

This repository includes a GitHub Actions workflow that automatically builds and publishes a container image to GHCR on push to `main` and on version tags starting with `v`.

The image name is:

```text
ghcr.io/tomatogod/petrolpricesapi:latest
```

## Notes

- Do not commit private coordinates or secrets. This repo now defaults to London coordinates.
- If you want to use a different location, set `PETROL_LAT` and `PETROL_LNG` at runtime.
- For production deployment, use gunicorn as shown in the Docker setup.
- The API includes input validation for latitude (-90 to 90) and longitude (-180 to 180).
- A health check endpoint is available at `/health`.
- Debug mode (`?debug=1`) provides detailed diagnostics but should be disabled in production if not needed.
