# -------------------------------
# Development Dockerfile for Flask Microservices
# Services: storefront, users, products, orders, metrics
# -------------------------------

# Base image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app source code
COPY . .

# Expose default Flask port
EXPOSE 80

# Default environment variables
ENV PORT=80
ENV DEBUG=True

# Run Flask dev server
CMD ["python", "app.py"]
