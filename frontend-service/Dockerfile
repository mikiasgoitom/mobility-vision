FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install --include=dev

COPY . /app

EXPOSE 3000

CMD ["npm", "run", "dev"]
