#!/usr/bin/env bash
# ==============================================================================
# Prioritize.ai -- Google Cloud Run Deployment Script
# ==============================================================================
#
# This script builds the Docker container and deploys it directly to Google
# Cloud Run using the Google Cloud CLI (gcloud).
#
# ------------------------------------------------------------------------------
# PREREQUISITES & HOW TO RUN:
# ------------------------------------------------------------------------------
# 1. Install the Google Cloud SDK (gcloud CLI):
#    https://cloud.google.com/sdk/docs/install
#
# 2. Authenticate your Google Cloud account:
#    gcloud auth login
#
# 3. Set your active GCP Project ID (replace YOUR_PROJECT_ID):
#    gcloud config set project YOUR_PROJECT_ID
#
# 4. Make this script executable (Linux/macOS/Git Bash):
#    chmod +x deploy.sh
#
# 5. Run the script:
#    ./deploy.sh
#
# ------------------------------------------------------------------------------
# CUSTOMIZING ENVIRONMENT VARIABLES:
# ------------------------------------------------------------------------------
# By default, this script deploys in "mock" mode so you can test immediately
# without API keys or Firebase setup.
#
# To deploy with REAL Gemini AI & Firestore, edit the --set-env-vars flag below
# or export the variables before running:
#
#   export GEMINI_API_KEY="AIzaSyYourRealGeminiKeyHere"
#   export FIREBASE_PROJECT_ID="your-real-firebase-project"
#   export FIREBASE_CREDENTIALS_PATH="mock"  # Or use Secret Manager in GCP
#
# ==============================================================================

set -e  # Exit immediately if any command exits with a non-zero status

# --- Configuration ---
SERVICE_NAME="prioritize-ai"
REGION="us-central1"
PLATFORM="managed"

# Use exported environment variables if set, otherwise default to "mock"
GEMINI_KEY="${GEMINI_API_KEY:-mock}"
FB_PROJECT="${FIREBASE_PROJECT_ID:-prioritize-ai-mock}"
FB_CREDS="${FIREBASE_CREDENTIALS_PATH:-mock}"

echo "=============================================================================="
echo "  🚀 Starting Deployment of Prioritize.ai to Google Cloud Run"
echo "=============================================================================="
echo "  Service Name : ${SERVICE_NAME}"
echo "  Region       : ${REGION}"
echo "  Mode         : $( [ "${GEMINI_KEY}" = "mock" ] && echo "MOCK (Demo Mode)" || echo "PRODUCTION" )"
echo "=============================================================================="

# Check if gcloud is installed and in PATH
if ! command -v gcloud &> /dev/null; then
    echo "❌ Error: 'gcloud' command not found."
    echo "Please install the Google Cloud SDK: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if a GCP project is set in gcloud config
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
if [ -z "${PROJECT_ID}" ] || [ "${PROJECT_ID}" = "(unset)" ]; then
    echo "❌ Error: No Google Cloud project is set in your gcloud config."
    echo "Please run: gcloud config set project YOUR_PROJECT_ID"
    exit 1
fi

echo "📌 Using Google Cloud Project: ${PROJECT_ID}"
echo "🔧 Enabling required Google Cloud APIs (Cloud Run & Cloud Build)..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com --quiet

echo "📦 Building container image and deploying to Cloud Run..."
echo "   (This uses Cloud Build to build from your Dockerfile automatically)"
echo ""

# --- Deploy Command ---
# --source .             : Uses Cloud Build to build the Dockerfile in the current directory
# --allow-unauthenticated: Makes the web app publicly accessible over HTTPS without IAM login
# --set-env-vars         : Passes runtime configuration to the container
gcloud run deploy "${SERVICE_NAME}" \
    --source . \
    --region "${REGION}" \
    --platform "${PLATFORM}" \
    --allow-unauthenticated \
    --set-env-vars="GEMINI_API_KEY=${GEMINI_KEY},FIREBASE_PROJECT_ID=${FB_PROJECT},FIREBASE_CREDENTIALS_PATH=${FB_CREDS},MAX_AUDIO_SIZE_MB=10" \
    --quiet

echo ""
echo "=============================================================================="
echo "  ✅ Deployment Complete!"
echo "=============================================================================="
echo "  Your civic tech platform is now live."
echo "  Run the command below to get your public service URL:"
echo "     gcloud run services describe ${SERVICE_NAME} --region ${REGION} --format='value(status.url)'"
echo "=============================================================================="
