# deploy

五套部署方式：

- `docker/` — Dockerfile + docker-compose.yml
- `k8s/` — Deployment + Service
- `helm/` — Helm Chart（replicaCount / image / profile 可配）
- `systemd/` — systemd service
- `nginx/` — 反向代理配置

所有方式都暴露 `GET /healthz` 与 `POST /v1/sift`。
镜像内会先建好 `data/index.json`（从 `data/docs/` 构建）。
