FROM node:18-alpine
WORKDIR /app
COPY server ./server
COPY data ./data
EXPOSE 8080
CMD [\node\, \server/server.js\]
