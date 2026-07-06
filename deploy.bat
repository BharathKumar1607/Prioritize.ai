@echo off
setlocal

:: ==============================================================================
:: Prioritize.ai -- Google Cloud Run Deployment Script (Windows CMD / Batch)
:: ==============================================================================
::
:: This script builds the Docker container and deploys it directly to Google
:: Cloud Run using the Google Cloud CLI (gcloud).
::
:: ------------------------------------------------------------------------------
:: PREREQUISITES & HOW TO RUN:
:: ------------------------------------------------------------------------------
:: 1. Install the Google Cloud SDK for Windows:
::    https://cloud.google.com/sdk/docs/install#windows
::
:: 2. Open Command Prompt (cmd.exe) or PowerShell and authenticate:
::    gcloud auth login
::
:: 3. Set your active GCP Project ID (replace YOUR_PROJECT_ID):
::    gcloud config set project YOUR_PROJECT_ID
::
:: 4. Run this script from your project directory:
::    deploy.bat
::
:: ------------------------------------------------------------------------------
:: CUSTOMIZING ENVIRONMENT VARIABLES:
:: ------------------------------------------------------------------------------
:: By default, this script deploys in "mock" mode so you can test immediately
:: without API keys or Firebase setup.
::
:: To deploy with REAL Gemini AI & Firestore, set environment variables before
:: running the script in Command Prompt:
::
::   set GEMINI_API_KEY=AIzaSyYourRealGeminiKeyHere
::   set FIREBASE_PROJECT_ID=your-real-firebase-project
::   set FIREBASE_CREDENTIALS_PATH=mock
::   deploy.bat
::
:: ==============================================================================

:: --- Configuration ---
set "SERVICE_NAME=prioritize-ai"
set "REGION=us-central1"
set "PLATFORM=managed"

:: Use environment variables if set, otherwise default to "mock"
if not defined GEMINI_API_KEY (set "GEMINI_KEY=mock") else (set "GEMINI_KEY=%GEMINI_API_KEY%")
if not defined FIREBASE_PROJECT_ID (set "FB_PROJECT=prioritize-ai-mock") else (set "FB_PROJECT=%FIREBASE_PROJECT_ID%")
if not defined FIREBASE_CREDENTIALS_PATH (set "FB_CREDS=mock") else (set "FB_CREDS=%FIREBASE_CREDENTIALS_PATH%")

echo ==============================================================================
echo   Starting Deployment of Prioritize.ai to Google Cloud Run
echo ==============================================================================
echo   Service Name : %SERVICE_NAME%
echo   Region       : %REGION%
if "%GEMINI_KEY%"=="mock" (echo   Mode         : MOCK [Demo Mode]) else (echo   Mode         : PRODUCTION)
echo ==============================================================================

:: Check if gcloud is installed and in PATH
where gcloud >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] 'gcloud' command not found.
    echo Please install the Google Cloud SDK for Windows: https://cloud.google.com/sdk/docs/install#windows
    exit /b 1
)

:: Check if a GCP project is set in gcloud config
set "PROJECT_ID="
for /f "tokens=*" %%i in ('gcloud config get-value project 2^>nul') do set "PROJECT_ID=%%i"

if "%PROJECT_ID%"=="" (
    echo [ERROR] No Google Cloud project is set in your gcloud config.
    echo Please run: gcloud config set project YOUR_PROJECT_ID
    exit /b 1
)
if "%PROJECT_ID%"=="(unset)" (
    echo [ERROR] No Google Cloud project is set in your gcloud config.
    echo Please run: gcloud config set project YOUR_PROJECT_ID
    exit /b 1
)

echo [*] Using Google Cloud Project: %PROJECT_ID%
echo [*] Enabling required Google Cloud APIs (Cloud Run ^& Cloud Build)...
call gcloud services enable run.googleapis.com cloudbuild.googleapis.com --quiet
if %errorlevel% neq 0 (
    echo [ERROR] Failed to enable Google Cloud APIs.
    exit /b %errorlevel%
)

echo.
echo [*] Building container image and deploying to Cloud Run...
echo     (This uses Cloud Build to build from your Dockerfile automatically)
echo.

:: --- Deploy Command ---
:: --source .             : Uses Cloud Build to build the Dockerfile in the current directory
:: --allow-unauthenticated: Makes the web app publicly accessible over HTTPS without IAM login
:: --set-env-vars         : Passes runtime configuration to the container
:: Note: 'call' is required in Windows batch scripts when invoking .cmd/.bat wrappers like gcloud
call gcloud run deploy "%SERVICE_NAME%" ^
    --source . ^
    --region "%REGION%" ^
    --platform "%PLATFORM%" ^
    --allow-unauthenticated ^
    --set-env-vars="GEMINI_API_KEY=%GEMINI_KEY%,FIREBASE_PROJECT_ID=%FB_PROJECT%,FIREBASE_CREDENTIALS_PATH=%FB_CREDS%,MAX_AUDIO_SIZE_MB=10" ^
    --quiet

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Deployment failed!
    exit /b %errorlevel%
)

echo.
echo ==============================================================================
echo   Deployment Complete!
echo ==============================================================================
echo   Your civic tech platform is now live.
echo   Run the command below to get your public service URL:
echo      gcloud run services describe %SERVICE_NAME% --region %REGION% --format="value(status.url)"
echo ==============================================================================

endlocal
