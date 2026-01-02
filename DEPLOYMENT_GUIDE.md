# Deployment Guide - Host Your Website Online 🌐

## Quick Options (Easiest to Hardest)

### 🥇 **Option 1: Railway.app** (Easiest - Recommended)
- **Cost**: Free tier available, $5-20/month for production
- **Setup**: 5 minutes
- **Domain**: Free `.railway.app` subdomain, or connect your own domain
- **Best for**: Quick deployment, automatic HTTPS

**Steps:**
1. Go to https://railway.app
2. Sign up with GitHub
3. Click "New Project" → "Deploy from GitHub repo"
4. Connect your repository
5. Railway auto-detects FastAPI and deploys
6. Add environment variables (API keys) in Railway dashboard
7. Done! Get your `.railway.app` URL

---

### 🥈 **Option 2: Render.com** (Very Easy)
- **Cost**: Free tier (spins down after inactivity), $7/month for always-on
- **Setup**: 5 minutes
- **Domain**: Free `.onrender.com` subdomain, or connect your own domain
- **Best for**: Free hosting with custom domain support

**Steps:**
1. Go to https://render.com
2. Sign up with GitHub
3. Click "New" → "Web Service"
4. Connect your repository
5. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Add environment variables (API keys)
7. Deploy!

---

### 🥉 **Option 3: Fly.io** (Good Free Tier)
- **Cost**: Free tier (generous), pay-as-you-go
- **Setup**: 10 minutes
- **Domain**: Free `.fly.dev` subdomain, or connect your own domain
- **Best for**: Global edge deployment, good performance

**Steps:**
1. Install Fly CLI: `curl -L https://fly.io/install.sh | sh`
2. Sign up: `fly auth signup`
3. In your project: `fly launch`
4. Follow prompts (auto-detects FastAPI)
5. Add secrets: `fly secrets set API_SPORTS_KEY=xxx ODDS_API_KEY=xxx`
6. Deploy: `fly deploy`

---

### 🏆 **Option 4: DigitalOcean App Platform** (Professional)
- **Cost**: $5-12/month
- **Setup**: 10 minutes
- **Domain**: Connect your own domain (free SSL)
- **Best for**: Production apps, reliable hosting

**Steps:**
1. Go to https://cloud.digitalocean.com/apps
2. Create App → GitHub
3. Connect repository
4. Auto-detects FastAPI
5. Add environment variables
6. Deploy

---

### 🌟 **Option 5: Vercel** (Great for Frontend + API)
- **Cost**: Free tier, $20/month for Pro
- **Setup**: 5 minutes
- **Domain**: Free `.vercel.app` subdomain, or connect your own
- **Best for**: Fast deployment, great for Next.js + FastAPI combo

**Steps:**
1. Go to https://vercel.com
2. Sign up with GitHub
3. Import repository
4. Framework: FastAPI (auto-detected)
5. Add environment variables
6. Deploy

---

## What You Need to Deploy

### 1. **Environment Variables**
Set these in your hosting platform:
```
API_SPORTS_KEY=your_key_here
ODDS_API_KEY=your_key_here
DATABASE_URL=postgresql://... (if using database)
```

### 2. **Start Command**
Most platforms auto-detect, but if needed:
```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 3. **Build Command** (if needed)
```bash
pip install -r requirements.txt
```

---

## Recommended: Railway.app

**Why Railway:**
- ✅ Easiest setup (5 minutes)
- ✅ Free tier available
- ✅ Auto-detects FastAPI
- ✅ Automatic HTTPS
- ✅ Environment variables easy to set
- ✅ Can connect custom domain
- ✅ Good documentation

**Quick Start:**
1. Push your code to GitHub
2. Go to railway.app → New Project → GitHub
3. Select your repo
4. Add environment variables
5. Deploy!

---

## Custom Domain Setup

### After Deployment:

1. **Get your deployment URL** (e.g., `your-app.railway.app`)

2. **Buy a domain** (optional):
   - Namecheap: $10-15/year
   - Google Domains: $12/year
   - Cloudflare: $8-10/year (cheapest)

3. **Connect domain**:
   - Go to your hosting platform settings
   - Add custom domain
   - Update DNS records (platform will tell you what to add)

4. **SSL Certificate**: Automatically provided by most platforms

---

## Database Setup (If Needed)

### Option 1: Hosting Platform Database
- Railway: Built-in PostgreSQL
- Render: Built-in PostgreSQL
- Fly.io: Use Supabase or Neon (free PostgreSQL)

### Option 2: External Database
- **Supabase**: Free tier (500MB)
- **Neon**: Free tier (generous)
- **PlanetScale**: Free tier (MySQL)

---

## Cost Comparison

| Platform | Free Tier | Paid (Always-On) | Custom Domain |
|----------|-----------|------------------|---------------|
| Railway | ✅ Limited | $5-20/month | ✅ Yes |
| Render | ✅ (spins down) | $7/month | ✅ Yes |
| Fly.io | ✅ Generous | Pay-as-you-go | ✅ Yes |
| Vercel | ✅ | $20/month | ✅ Yes |
| DigitalOcean | ❌ | $5-12/month | ✅ Yes |

---

## Quick Deploy Checklist

- [ ] Code pushed to GitHub
- [ ] Environment variables ready (API keys)
- [ ] Choose hosting platform
- [ ] Connect GitHub repo
- [ ] Set environment variables
- [ ] Deploy!
- [ ] Test the URL
- [ ] (Optional) Connect custom domain

---

## Example: Railway Deployment

```bash
# 1. Push to GitHub (if not already)
git add .
git commit -m "Ready for deployment"
git push

# 2. Go to railway.app
# 3. New Project → GitHub
# 4. Select repo
# 5. Add environment variables:
#    - API_SPORTS_KEY
#    - ODDS_API_KEY
# 6. Deploy!
# 7. Get your URL: your-app.railway.app
```

---

*Recommended: Start with Railway.app - it's the easiest and works great for FastAPI apps!*

