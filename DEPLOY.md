# Deploy guide (Ubuntu + Docker)

## 1) Install Docker
```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

## 2) Clone repository
```bash
git clone https://github.com/Legenda2024/sms.git
cd sms
git checkout chore/dockerize-deploy
```

## 3) Configure env
```bash
cp .env.example .env
nano .env
```
Set strong values for:
- `SECRET_KEY`
- `POSTGRES_PASSWORD`
- `DATABASE_URL` (keep host as `db`)

## 4) Start services
```bash
docker compose up -d --build
```

## 5) Check logs
```bash
docker compose logs -f backend
docker compose logs -f db
```

## 6) Optional: Nginx reverse proxy
Copy `deploy/nginx.conf` to `/etc/nginx/sites-available/sms.conf`, enable site and reload nginx.

```bash
sudo apt-get install -y nginx
sudo cp deploy/nginx.conf /etc/nginx/sites-available/sms.conf
sudo ln -s /etc/nginx/sites-available/sms.conf /etc/nginx/sites-enabled/sms.conf
sudo nginx -t
sudo systemctl reload nginx
```

## 7) Useful commands
```bash
# restart

docker compose restart backend

# update app
git pull
docker compose up -d --build

# stop
docker compose down
```
