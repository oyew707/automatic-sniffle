FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173

# 1. Define the ARG
ARG VITE_API_BASE_URL

ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]