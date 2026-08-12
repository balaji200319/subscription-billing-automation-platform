# Run migrations and tests (PowerShell)
# Usage: Open PowerShell in the repository root and run:
#   .\backend\run_migrations_and_tests.ps1

Write-Host "Running migrations and tests helper script"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $scriptDir

# Ensure .env exists
if (-not (Test-Path "..\.env")) {
    if (Test-Path "..\.env.example") {
        Copy-Item "..\.env.example" "..\ .env" -ErrorAction SilentlyContinue
        Write-Host "Copied .env.example to .env. Please edit ..\.env to configure DB credentials and SECRET_KEY before proceeding."
        Read-Host "Press Enter after editing ..\.env to continue (or Ctrl+C to abort)"
    } else {
        Write-Error "No .env or .env.example found at repo root. Create a .env file with database and SECRET_KEY settings."
        exit 1
    }
}

# Start docker-compose
Write-Host "Starting services with docker compose..."
cd ..
$dcCmd = "docker compose up -d --build"
Invoke-Expression $dcCmd
if ($LASTEXITCODE -ne 0) {
    Write-Error "docker compose up failed. Ensure Docker is running and docker compose is available."
    exit 1
}

# Wait for Postgres inside the 'db' container to be ready (tries for ~2 minutes)
Write-Host "Waiting for Postgres to accept connections..."
$maxAttempts = 60
$attempt = 0
$ready = $false
while ($attempt -lt $maxAttempts -and -not $ready) {
    docker compose exec db bash -lc 'until psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\q"; do echo "Waiting for Postgres..."; sleep 2; done' > $null 2>&1
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
    $attempt += 1
}
if (-not $ready) {
    Write-Error "Postgres did not become ready in time. Check container logs with: docker compose logs db"
    exit 1
}

# Create pgcrypto extension if not present (required by some migrations)
Write-Host "Enabling pgcrypto extension in Postgres (if not present)"
docker compose exec db bash -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;"' || Write-Warning "pgcrypto creation may have failed or already exists."

# Install backend dependencies inside backend container
Write-Host "Installing backend Python dependencies inside container..."
docker compose exec backend bash -lc 'pip install -r requirements.txt' || { Write-Error "pip install failed inside backend container"; exit 1 }

# Run alembic migrations
Write-Host "Applying Alembic migrations..."
docker compose exec backend bash -lc 'alembic -c alembic/alembic.ini upgrade head'
if ($LASTEXITCODE -ne 0) {
    Write-Error "Alembic migration failed. Inspect backend container logs or run alembic manually."
    exit 1
}

# Run tests
Write-Host "Running backend tests (pytest)..."
docker compose exec backend bash -lc 'pytest -q'
if ($LASTEXITCODE -ne 0) {
    Write-Error "Some tests failed. Review test output above and fix failures."
    exit 1
}

Write-Host "Migrations applied and tests passed successfully."
exit 0
