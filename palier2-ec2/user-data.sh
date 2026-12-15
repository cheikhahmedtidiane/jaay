#!/bin/bash
# Palier 2 : installe nginx au démarrage de l'instance EC2 (Amazon Linux 2023)
dnf install -y nginx
systemctl enable --now nginx
echo "<h1>Jaay - vitrine (EC2)</h1>" > /usr/share/nginx/html/index.html
