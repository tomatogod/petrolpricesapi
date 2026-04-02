# petrolpricesapi
A container that scrapes petrolprices.com using a postcode to find average cost of petrol in your area

## Usage

Build the Docker image:
```bash
docker build -t petrolpricesapi .
```

Run the container:
```bash
docker run -p 5000:5000 petrolpricesapi
```

Query for average price:
```
GET http://localhost:5000/price/<postcode>
```

Example: http://localhost:5000/price/SW1A1AA

Response: {"average_price": 1.45}

## Notes
- The scraping uses Selenium with headless Chrome.
- Selectors for HTML elements may need updating if the website changes.
- Ensure compliance with the website's terms of service.
