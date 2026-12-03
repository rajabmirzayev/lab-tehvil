#!/usr/bin/env bash
# EC2 (Ubuntu 24.04) üzərində lab-tehvil xidmətinin quraşdırılması
set -euo pipefail
sudo apt update && sudo apt -y upgrade
sudo apt -y install python3-venv nginx git ufw

sudo mkdir -p /opt/lab-tehvil /var/lib/lab-tehvil
sudo chown ubuntu:ubuntu /opt/lab-tehvil /var/lib/lab-tehvil
git clone https://github.com/<istifadəçi>/lab-tehvil.git /opt/lab-tehvil
python3 -m venv /opt/lab-tehvil/venv
/opt/lab-tehvil/venv/bin/pip install -r /opt/lab-tehvil/requirements.txt

sudo tee /etc/systemd/system/lab-tehvil.service >/dev/null <<'UNIT'
[Unit]
Description=Lab tehvil (gunicorn)
After=network.target
[Service]
User=ubuntu
WorkingDirectory=/opt/lab-tehvil
Environment=PLATFORM=aws-ec2-iaas
Environment=DB_PATH=/var/lib/lab-tehvil/submissions.db
ExecStart=/opt/lab-tehvil/venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app:app
Restart=always
[Install]
WantedBy=multi-user.target
UNIT

sudo tee /etc/nginx/sites-available/lab-tehvil >/dev/null <<'NGX'
server {
    listen 80 default_server;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
NGX
sudo ln -sf /etc/nginx/sites-available/lab-tehvil /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo systemctl daemon-reload && sudo systemctl enable --now lab-tehvil
sudo ufw allow OpenSSH && sudo ufw allow 'Nginx HTTP' && sudo ufw --force enable
curl -s http://127.0.0.1/api/health
