# Octoide Solutions — Cloud Billing & Access Dashboard

Centralized **Django + React** billing verification server that receives monthly subscription checks from white-labeled gym installations and lets you approve or pause access in real time.

---

## Folder Structure

```text
cloud-billing/
├── backend/                # Django API + SQLite database + SPA serving
│   ├── billing/            # Models, views, and API URLs
│   ├── billing_server/     # Django project settings & root URLs
│   ├── manage.py
│   └── requirements.txt
├── frontend/               # React + Vite admin dashboard
│   ├── public/octoide-banner.jpg
│   └── src/App.jsx
├── start_cloud_billing.sh  # Local launcher (macOS & Linux)
└── README.md
```

---

## 1. Run Locally (macOS / Linux)

```bash
./cloud-billing/start_cloud_billing.sh
```

This automatically:
1. Creates `backend/.venv` and installs `requirements.txt` (if missing).
2. Runs `manage.py migrate`.
3. Installs `frontend/node_modules` (if missing).
4. Starts **Django Backend** on `http://127.0.0.1:8000` and **React Frontend** on `http://localhost:5174`.

---

## 2. Deploy on AWS EC2 (Production)

### Step A — Open Ports in EC2 Security Group
In **AWS Console → EC2 → Security Groups → Inbound Rules**, allow:
- **SSH (`22`)** — Your IP
- **HTTP (`80`)** — `0.0.0.0/0`
- **HTTPS (`443`)** — `0.0.0.0/0` *(if using a domain + SSL)*

### Step B — Build Frontend & Setup Django
Django automatically serves `frontend/dist/` at `/`, so only one backend process is needed in production:

```bash
cd Gym-Automation/cloud-billing

# 1. Build React dashboard
cd frontend
npm install
npm run build

# 2. Setup Python virtual environment, Gunicorn & database
cd ../backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt gunicorn
.venv/bin/python manage.py migrate
```

*(Recommended for production: set `DEBUG = False` in `backend/billing_server/settings.py`.)*

### Step C — Run 24/7 with Systemd & Gunicorn
Create `/etc/systemd/system/octoide-billing.service`:

```ini
[Unit]
Description=Octoide Cloud Billing Django Server
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/Gym-Automation/cloud-billing/backend
ExecStart=/home/ubuntu/Gym-Automation/cloud-billing/backend/.venv/bin/gunicorn billing_server.wsgi:application --bind 127.0.0.1:8000 --workers 2
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now octoide-billing
```

### Step D — Setup Nginx Reverse Proxy
Create `/etc/nginx/sites-available/octoide-billing`:

```nginx
server {
    listen 80;
    server_name _;  # Or your domain, e.g. billing.octoide.in

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Enable and reload Nginx:

```bash
sudo ln -s /etc/nginx/sites-available/octoide-billing /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

*(Optional SSL with a domain: `sudo certbot --nginx -d billing.octoide.in`)*

---

## 3. Connect White-Labeled Gym Apps

In the main project's `brand/brand.json`, configure each client before building their package:

```json
{
  "customerId": "golden-fitness-vja-001",
  "monthlyPrice": 999,
  "billingCheckUrl": "http://<YOUR_EC2_PUBLIC_IP>/api/billing/verify"
}
```

Then apply branding and rebuild:

```bash
npm run rebrand
npm run build:all
```

---

## 4. How Real-Time Sync Works

1. On startup, at the start of every calendar month (`YYYY-MM`), every 6 hours, and every 60 seconds while locked, the gym app sends a `POST` request to `/api/billing/verify` with its `customerId`, `gymName`, `location`, `price`, and `billingMonth`.
2. New monthly requests appear in the dashboard with status **Pending**, and the gym's Desktop & Mobile apps remain **locked**.
3. When you click **Approve** in the dashboard (`http://<YOUR_EC2_PUBLIC_IP>/`), the gym app unlocks automatically within 60 seconds (or immediately when the user clicks **Check Payment Status**).
4. Clicking **Pause** locks the gym app on its next check.

---

## 5. API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/api/billing/verify` | Called by gym apps to check/register monthly payment status |
| `GET` | `/api/admin/requests` | Lists requests with `month`, `status`, `search`, and revenue summary |
| `POST` | `/api/admin/requests/<id>/approve` | Approves a monthly request (unlocks client app) |
| `POST` | `/api/admin/requests/<id>/reject` | Pauses/rejects a request (locks client app) |
| `PATCH` | `/api/admin/clients/<customer_id>` | Updates client `gymName`, `location`, or `price` |
