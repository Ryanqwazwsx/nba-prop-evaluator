# Deploy Your Website Online - Simple Guide 🌐

## ✅ Your app is ready to deploy!

All deployment files are created:
- ✅ `railway.json` - Railway.app config
- ✅ `render.yaml` - Render.com config  
- ✅ `Procfile` - Heroku/Render config
- ✅ `Dockerfile` - Docker deployment
- ✅ `.dockerignore` - Optimized builds

---

## 🚀 Quickest Way: Railway.app (5 minutes)

### 1. Push to GitHub
```bash
cd /path/to/nba-prop-evaluator
git init  # if needed
git add .
git commit -m "Ready for deployment"
# Create repo on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

### 2. Deploy on Railway
1. Go to **https://railway.app**
2. Sign up with **GitHub**
3. Click **"New Project"** → **"Deploy from GitHub repo"**
4. Select your repository
5. Railway **auto-detects FastAPI** and deploys!

### 3. Add Environment Variables
In Railway dashboard → **Variables** tab:
```
API_SPORTS_KEY=your_key_here
ODDS_API_KEY=your_key_here
OPENBLAS_NUM_THREADS=1
OMP_NUM_THREADS=1
SCIPY_THREADING=0
```

### 4. Get Your URL
Railway gives you: **`your-app-name.railway.app`**

**Done!** Your website is live! 🎉

---

## 🌍 Your Website Will Be Available At:

- **Railway**: `your-app.railway.app`
- **Render**: `your-app.onrender.com`
- **Fly.io**: `your-app.fly.dev`

**Or connect your own domain** (e.g., `nba-props.com`)

---

## 💰 Cost

- **Free tier**: Available on Railway, Render, Fly.io
- **Paid (always-on)**: $5-20/month
- **Custom domain**: $8-15/year (optional)

---

## 📋 What You Need

1. **GitHub account** (free)
2. **API keys** (API-Sports + The Odds API)
3. **5 minutes** to deploy

---

## 🎯 Recommended: Railway.app

**Why:**
- ✅ Easiest setup
- ✅ Auto-detects FastAPI
- ✅ Free tier available
- ✅ Automatic HTTPS
- ✅ Custom domain support

**Steps:**
1. Push code to GitHub
2. Go to railway.app
3. Connect repo
4. Add environment variables
5. Deploy!

---

*Your website will run 24/7 in the cloud - no need for your computer!*

