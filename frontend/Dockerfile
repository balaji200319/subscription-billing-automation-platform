FROM node:18-alpine
WORKDIR /app
COPY package.json /app/package.json
RUN npm install --silent
COPY . /app
EXPOSE 3000
CMD ["sh", "-c", "npm run dev -- --host 0.0.0.0 --port 3000"]
