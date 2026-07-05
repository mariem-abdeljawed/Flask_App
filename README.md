# Flask Forecast Project

Projet Flask avec interface web et API pour comparer:
- `dbo.Forecast_RF_Monthly`
- `dbo.Forecast_Prophet_Monthly`
- `dbo.Forecast_Prophet_Events`
- `dbo.FactSales2` (agrégée mensuellement)

## 1) Installation

```powershell
py -m venv .venv
.\.venv\Scripts\activate
py -m pip install -r requirements.txt
```

## 2) Configuration

1. Copier `.env.example` en `.env`
2. Renseigner les paramètres SQL Server:
   - `DB_HOST`
   - `DB_PORT`
   - `DB_NAME`
   - `DB_USER`
   - `DB_PASSWORD`

## 3) Lancement

```powershell
py run.py
```

## 4) Routes principales

- Interface:
  - `/`
  - `/dashboard`
- API:
  - `/api/health`
  - `/api/forecasts/comparison?produit_key=101&year=2025`

## 5) Deploiement public (Render)

> Note: Streamlit Cloud ne deploie pas une application Flask classique avec routes API.
> Pour votre cas (login, API, variables d'environnement), Render est adapte.

1. Pousser le projet sur GitHub
2. Creer un compte sur [Render](https://render.com)
3. New + > Blueprint puis selectionner le repo (utilise `render.yaml`)
4. Ajouter les variables d'environnement dans Render:
   - toutes les variables de `.env` (DB, SMTP, auth, PowerBI)
   - `APP_BASE_URL=https://votre-app.onrender.com`
5. Deployer

Commande de demarrage utilisee:
- `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2`
