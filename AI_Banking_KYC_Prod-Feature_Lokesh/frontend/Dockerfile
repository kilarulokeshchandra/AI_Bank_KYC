FROM node:18-bullseye

WORKDIR /app

# Copy package files first for caching
COPY package.json package-lock.json* ./

# Install ca-certificates before npm install
RUN apt-get update && apt-get install -y ca-certificates

# Optionally disable strict SSL (for proxy environments)
RUN npm config set strict-ssl false

# Install dependencies with legacy peer deps
RUN npm install --legacy-peer-deps

# Copy source code
COPY . .

# Expose port
EXPOSE 3000

# Start dev server
CMD ["npm", "start", "--", "--host", "0.0.0.0"]
