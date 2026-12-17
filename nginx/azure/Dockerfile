FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY default.conf.template /etc/nginx/templates/default.conf.template

USER nginx
EXPOSE 8080 8443

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --no-check-certificate -qO- https://127.0.0.1:8443/gateway-health || exit 1
