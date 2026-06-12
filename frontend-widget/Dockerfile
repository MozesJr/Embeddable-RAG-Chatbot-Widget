# --- Stage 1: Build ---
FROM node:20-alpine AS build

WORKDIR /app

ARG VITE_API_BASE_URL=http://localhost:8000
ARG VITE_TENANT_ID=toko-maju-jaya

COPY package.json package-lock.json* ./
RUN npm install

COPY . .
RUN npm run build

# --- Stage 2: Serve ---
FROM nginx:alpine

# widget.js + demo embed page
COPY --from=build /app/dist /usr/share/nginx/html
COPY public/demo.html /usr/share/nginx/html/demo.html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
