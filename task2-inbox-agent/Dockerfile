FROM node:22-slim
WORKDIR /app
COPY package*.json tsconfig.json ./
RUN npm install
COPY src ./src
RUN npm run build
EXPOSE 8002
CMD ["node", "dist/server.js"]
