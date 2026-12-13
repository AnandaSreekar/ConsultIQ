FROM node:22-slim AS build
WORKDIR /app
COPY package*.json tsconfig.json vite.config.ts index.html ./
RUN npm ci
COPY src ./src
COPY public ./public
RUN npm run build

FROM node:22-slim
WORKDIR /app
RUN npm install --global serve@14.2.4
COPY --from=build /app/dist ./dist
EXPOSE 5173
CMD ["sh", "-c", "sed -i \"s|__KNOWLEDGE_URL__|${VITE_KNOWLEDGE_URL:-http://localhost:8001}|g; s|__INBOX_URL__|${VITE_INBOX_URL:-http://localhost:8002}|g; s|__MEETING_URL__|${VITE_MEETING_URL:-http://localhost:8003}|g\" dist/runtime-config.js && serve -s dist -l ${PORT:-5173}"]
