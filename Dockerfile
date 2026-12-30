# Serve only the static dashboard. The Python research code runs separately.
FROM nginxinc/nginx-unprivileged:stable-alpine
COPY index.html /usr/share/nginx/html/index.html
EXPOSE 8080
