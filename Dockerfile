FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY petrolprices.py .

EXPOSE 5000

ENV PETROL_LAT=51.5074
ENV PETROL_LNG=-0.1278

CMD ["python", "petrolprices.py"]
