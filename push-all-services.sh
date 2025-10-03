#!/bin/bash

# Docker Hub username
DOCKERHUB_USER=ayushkr08

# List of services
SERVICES=("storefront_service" "users_service" "products_service" "orders_service" "metrics_service")

# Loop through each service
for SERVICE in "${SERVICES[@]}"
do
    echo "----------------------------------------"
    echo "Building $SERVICE image..."
    docker build -t $DOCKERHUB_USER/$SERVICE:latest ./$SERVICE

    echo "Pushing $SERVICE to Docker Hub..."
    docker push $DOCKERHUB_USER/$SERVICE:latest

    echo "$SERVICE pushed successfully!"
done

echo "----------------------------------------"
echo "All services built and pushed to Docker Hub!"
