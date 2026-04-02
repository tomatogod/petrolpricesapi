# Use Python 3.9 slim image
FROM python:3.9-slim

# Install Chromium
RUN apt-get update && apt-get install -y \
    chromium-browser \
    chromium-chromedriver \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the app
COPY app.py .

# Expose port
EXPOSE 5000

# Run the app
CMD ["python", "app.py"]