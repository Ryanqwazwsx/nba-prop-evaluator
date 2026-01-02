# 🐳 Installing Docker for PostgreSQL

## macOS Installation

### Option 1: Docker Desktop (Recommended)
1. Download Docker Desktop for Mac: https://www.docker.com/products/docker-desktop
2. Open the downloaded `.dmg` file
3. Drag Docker to Applications folder
4. Open Docker from Applications
5. Follow the setup wizard
6. Wait for Docker to start (whale icon in menu bar should be steady)

### Option 2: Homebrew (Faster)
```bash
brew install --cask docker
```

Then open Docker Desktop from Applications.

## Verify Installation

After installing, verify Docker is working:

```bash
# Check Docker version
docker --version

# Check Docker is running
docker info

# If you see connection errors, make sure Docker Desktop is running
```

## Next Steps

Once Docker is installed and running:

```bash
# Run the setup script again
./setup_docker_db.sh

# This will:
# 1. Start PostgreSQL container
# 2. Create .env file
# 3. Run database migrations
# 4. Verify connection
```

## Troubleshooting

### "Cannot connect to Docker daemon"
- Make sure Docker Desktop is running
- Check the whale icon in your menu bar
- Restart Docker Desktop if needed

### "Permission denied"
- Docker Desktop should handle permissions automatically
- If issues persist, you may need to add your user to the docker group (usually not needed on macOS)

