# PetrolPrices API
import os, re, math, json, logging
from flask import Flask, jsonify, Response, request
import requests
from typing import Any, List
import signal
import sys
import collections

app = Flask(__name__)

BASE = "https://www.petrolprices.com"
GEOJSON_PATH = "/app/geojson/2/0/0/0/price/5"
STATION_PRICE_HTML_RE = re.compile(
    r'<div\s+class=["\']station-price["\']\s*>\s*([\d]{2,3}(?:[.,]\d+)?)\s*p\s*</div>',
    re.IGNORECASE,
)
STATION_NAME_KEYS = ("name", "station_name", "stationName", "title")

def env(name: str, default: str) -> str:
    return os.getenv(name, default)

def build_url(lat: str, lng: str) -> str:
    return f"{BASE}{GEOJSON_PATH}?lat={lat}&lng={lng}"

def fetch_geojson(url: str, timeout: int = 10) -> Any:
    headers = {
        "Accept": "*/*",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.petrolprices.com/app/map",
        "User-Agent": "Mozilla/5.0 (compatible)",
        "X-Requested-With": "XMLHttpRequest",
    }
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()

def parse_price_value(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        price = float(value)
    elif isinstance(value, str):
        try:
            price = float(value.replace(",", ".").strip())
        except ValueError:
            return None
    else:
        return None

    if 30 <= price < 10000:
        return price
    return None


def extract_station_prices_from_geojson(obj: Any) -> List[tuple[float, str | None]]:
    station_prices: List[tuple[float, str | None]] = []
    if not isinstance(obj, dict):
        return station_prices

    data = obj.get("data")
    if not isinstance(data, dict):
        return station_prices

    features = data.get("features")
    if not isinstance(features, list):
        return station_prices

    for feature in features:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties")
        if not isinstance(props, dict):
            continue

        if "price" in props:
            price = parse_price_value(props["price"])
            if price is not None:
                station_name = next(
                    (props[key].strip() for key in STATION_NAME_KEYS
                     if isinstance(props.get(key), str) and props[key].strip()),
                    None,
                )
                station_prices.append((price, station_name))

    return station_prices


def extract_prices_from_geojson(obj: Any) -> List[float]:
    return [price for price, _ in extract_station_prices_from_geojson(obj)]


def extract_station_price_html_strings(obj: Any) -> List[str]:
    found_html = []
    def walk(v: Any):
        if v is None:
            return
        if isinstance(v, dict):
            for val in v.values():
                walk(val)
        elif isinstance(v, (list, tuple)):
            for it in v:
                walk(it)
        elif isinstance(v, str):
            if "station-price" in v:
                for m in STATION_PRICE_HTML_RE.finditer(v):
                    found_html.append(m.group(0))
    walk(obj)
    return found_html


def parse_prices_from_station_price_html(html_snippets: List[str]) -> List[float]:
    prices = []
    for snip in html_snippets:
        m = STATION_PRICE_HTML_RE.search(snip)
        if m:
            try:
                val = float(m.group(1).replace(",", "."))
                if 30 <= val <= 500:
                    prices.append(val)
            except Exception:
                continue
    return prices

@app.route("/petrolprices")
def petrolprices():
    lat_str = env("PETROL_LAT", "51.5074")
    lng_str = env("PETROL_LNG", "-0.1278")
    try:
        lat = float(lat_str)
        lng = float(lng_str)
        if not (-90 <= lat <= 90):
            return jsonify({"error": "invalid_lat", "lat": lat_str}), 400
        if not (-180 <= lng <= 180):
            return jsonify({"error": "invalid_lng", "lng": lng_str}), 400
    except ValueError:
        return jsonify({"error": "invalid_lat_lng", "lat": lat_str, "lng": lng_str}), 400
    url = build_url(str(lat), str(lng))

    try:
        obj = fetch_geojson(url)
    except Exception as e:
        return jsonify({"error": "fetch_failed", "details": str(e), "url": url}), 502

    station_prices = extract_station_prices_from_geojson(obj)
    json_prices = [price for price, _ in station_prices]
    html_snippets = extract_station_price_html_strings(obj)
    html_prices = parse_prices_from_station_price_html(html_snippets)
    prices = json_prices if json_prices else html_prices

    if request.args.get("debug") == "1":
        # diagnostics: feature count, sample feature property keys & values, search serialized JSON
        diagnostics = {}
        diagnostics["geojson_url"] = url
        diagnostics["top_level_keys"] = list(obj.keys()) if isinstance(obj, dict) else []

        features = None
        if isinstance(obj, dict):
            data = obj.get("data")
            if isinstance(data, dict):
                features = data.get("features")

        diagnostics["features_count"] = len(features) if isinstance(features, list) else None
        diagnostics["prices_from_json_properties"] = len(json_prices)
        diagnostics["prices_from_html"] = len(html_prices)
        diagnostics["price_source"] = "json" if json_prices else ("html" if html_prices else None)
        diagnostics["total_snippets_found"] = len(html_snippets)
        diagnostics["snippets"] = html_snippets[:50]  # limit size
        diagnostics["parsed_prices"] = prices

        # sample first 10 features: keys and short sample values
        diagnostics["feature_samples"] = []
        if isinstance(features, list):
            for f in features[:10]:
                props = f.get("properties") if isinstance(f, dict) else None
                if isinstance(props, dict):
                    sample = {"keys": list(props.keys())}
                    # include up to 5 sample key->value (shortened)
                    sample_vals = {}
                    for k in list(props.keys())[:5]:
                        v = props.get(k)
                        s = json.dumps(v, ensure_ascii=False) if v is not None else "null"
                        if len(s) > 300:
                            s = s[:300] + "…"
                        sample_vals[k] = s
                    sample["sample_values"] = sample_vals
                    diagnostics["feature_samples"].append(sample)
        # serialized search for "station-price"
        all_text = json.dumps(obj)
        diagnostics["station-price_in_serialized_json"] = "station-price" in all_text
        # count of literal occurrences in serialized JSON
        diagnostics["station-price_occurrences"] = all_text.count("station-price")
        return jsonify(diagnostics)

    if not prices:
        return jsonify({"error": "no_prices_found", "hint": "use ?debug=1 to inspect feature samples and field names"}), 404

    # Find the most frequent price (mode)
    price_counts = collections.Counter(prices)
    most_common = price_counts.most_common()
    max_freq = most_common[0][1]
    tied_prices = [price for price, freq in most_common if freq == max_freq]
    most_common_price = min(tied_prices)  # Pick the lowest price among ties
    avg_rounded = int(math.floor(most_common_price + 0.5))
    cheapest_price, cheapest_station = min(
        station_prices, key=lambda item: item[0]
    ) if station_prices else (min(prices), None)
    
    # include breakdown header when not debug for clarity (plain text)
    breakdown = {
        "count": len(prices), 
        "unique_prices": len(price_counts), 
        "most_frequent_price": most_common_price, 
        "frequency": max_freq,
        "tied_prices": sorted(tied_prices),
        "avg_rounded": avg_rounded
    }
    return jsonify({
        "average_pence": avg_rounded,
        "cheapest_pence": cheapest_price,
        "cheapest_station": cheapest_station,
        "breakdown": breakdown,
    })

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

def signal_handler(signum, frame):
    print(f"Received signal {signum}, shutting down gracefully...")
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    app.run(host="0.0.0.0", port=5000)
