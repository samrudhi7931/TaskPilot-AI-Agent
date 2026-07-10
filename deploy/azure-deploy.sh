#!/usr/bin/env bash
# Provisions an Azure Database for PostgreSQL, builds the Docker image in
# Azure Container Registry, and deploys it to Azure Container Apps.
# Run from the project root: bash deploy/azure-deploy.sh
set -e

RESOURCE_GROUP="taskpilot-rg"
LOCATION="eastus"
ACR_NAME="taskpilotacr$RANDOM"
CONTAINERAPP_ENV="taskpilot-env"
APP_NAME="taskpilot-api"
IMAGE_NAME="taskpilot"
PG_SERVER_NAME="taskpilotpg$RANDOM"
PG_ADMIN_USER="pgadmin"
PG_DB_NAME="taskpilot"

if [ -z "$GROQ_API_KEY" ]; then
  echo "GROQ_API_KEY is not set. Run: export GROQ_API_KEY=your_key_here"
  exit 1
fi

# Generates a random admin password — change it afterwards if you plan to keep this running.
PG_ADMIN_PASSWORD="Pg$(openssl rand -hex 8)!A1"

az login

az group create --name "$RESOURCE_GROUP" --location "$LOCATION"

# Managed PostgreSQL (Flexible Server)
az postgres flexible-server create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$PG_SERVER_NAME" \
  --location "$LOCATION" \
  --admin-user "$PG_ADMIN_USER" \
  --admin-password "$PG_ADMIN_PASSWORD" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --database-name "$PG_DB_NAME" \
  --public-access 0.0.0.0-255.255.255.255 \
  --yes

DATABASE_URL="postgresql://${PG_ADMIN_USER}:${PG_ADMIN_PASSWORD}@${PG_SERVER_NAME}.postgres.database.azure.com:5432/${PG_DB_NAME}?sslmode=require"

# Container registry — builds the image in the cloud, no local Docker needed
az acr create --resource-group "$RESOURCE_GROUP" --name "$ACR_NAME" --sku Basic --admin-enabled true
az acr build --registry "$ACR_NAME" --image "$IMAGE_NAME:latest" .

# Container Apps environment
az extension add --name containerapp --upgrade
az provider register --namespace Microsoft.App --wait

az containerapp env create \
  --name "$CONTAINERAPP_ENV" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION"

ACR_SERVER=$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)
ACR_USERNAME=$(az acr credential show --name "$ACR_NAME" --query username -o tsv)
ACR_PASSWORD=$(az acr credential show --name "$ACR_NAME" --query "passwords[0].value" -o tsv)

az containerapp create \
  --name "$APP_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --environment "$CONTAINERAPP_ENV" \
  --image "$ACR_SERVER/$IMAGE_NAME:latest" \
  --registry-server "$ACR_SERVER" \
  --registry-username "$ACR_USERNAME" \
  --registry-password "$ACR_PASSWORD" \
  --target-port 8000 \
  --ingress external \
  --cpu 0.5 --memory 1.0Gi \
  --env-vars GROQ_API_KEY="$GROQ_API_KEY" GROQ_MODEL=llama-3.3-70b-versatile DATABASE_URL="$DATABASE_URL"

echo "Postgres admin password (save this): $PG_ADMIN_PASSWORD"
echo "Deployed. Fetching public URL..."
az containerapp show --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" \
  --query properties.configuration.ingress.fqdn -o tsv
