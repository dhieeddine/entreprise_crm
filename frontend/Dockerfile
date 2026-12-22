FROM node:20-alpine AS builder
WORKDIR /app

ARG VITE_AUTH_API_URL=http://localhost:8001
ARG VITE_CUSTOMER_API_URL=http://localhost:8002
ARG VITE_SALES_API_URL=http://localhost:8003
ARG VITE_NOTIFICATION_API_URL=http://localhost:8004

ENV VITE_AUTH_API_URL=$VITE_AUTH_API_URL \
    VITE_CUSTOMER_API_URL=$VITE_CUSTOMER_API_URL \
    VITE_SALES_API_URL=$VITE_SALES_API_URL \
    VITE_NOTIFICATION_API_URL=$VITE_NOTIFICATION_API_URL

COPY package*.json ./
RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
