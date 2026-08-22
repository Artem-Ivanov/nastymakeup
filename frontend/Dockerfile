FROM node:24-alpine@sha256:d32cdf619f63fe0471182d08996dd516c6275bb5fd31ae06e55a570bd9e1ad43 AS dependencies
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM dependencies AS development
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

FROM dependencies AS build
COPY . .
RUN npm run build

FROM nginx:1.29-alpine@sha256:5616878291a2eed594aee8db4dade5878cf7edcb475e59193904b198d9b830de AS runtime
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx/http.conf.template /etc/nastymakeup/http.conf.template
COPY nginx/https.conf.template /etc/nastymakeup/https.conf.template
COPY --chmod=755 nginx/entrypoint.sh /entrypoint.sh

EXPOSE 8080 8443
ENTRYPOINT ["/entrypoint.sh"]
