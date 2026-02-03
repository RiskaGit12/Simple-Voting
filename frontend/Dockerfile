FROM node:18-alpine

WORKDIR /app

# Copy package files first
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy application code
COPY app.js .
COPY views ./views

EXPOSE 3000

CMD ["node", "app.js"]