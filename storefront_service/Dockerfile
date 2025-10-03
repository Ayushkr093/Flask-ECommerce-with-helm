
# -------------------------------
# Dockerfile for Flask Microservices
# Services: storefront, users, products, orders, metrics
# -------------------------------

# Base image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Gunicorn for production
RUN pip install gunicorn

# Copy app source code
COPY . .

# Expose internal Flask port
EXPOSE 80

# Default environment variables
ENV PORT=80
ENV DEBUG=False

# Run Gunicorn in production; fallback to Flask dev server if DEBUG=True
CMD ["sh", "-c", "if [ \"$DEBUG\" = 'True' ]; then python app.py; else gunicorn -w 3 -b 0.0.0.0:$PORT app:app; fi"]
