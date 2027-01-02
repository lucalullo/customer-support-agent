FROM node:24-bookworm-slim
WORKDIR /workspace
COPY package*.json ./
RUN npm ci --ignore-scripts --registry=https://registry.npmjs.org/ --no-audit --no-fund
COPY index.html tsconfig.json ./
COPY src src
COPY demo/type.css demo/type.css
COPY demo/fonts demo/fonts
RUN npm run build
CMD ["sh","-ec","cp -r dist/. /web/"]
