# Use an official Python runtime as a parent image
FROM python:3.11-slim


# Install system dependencies required by Playwright
RUN apt-get update && apt-get install -y \
    wget \
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libxcomposite1 \
    libxrandr2 \
    libxdamage1 \
    libxkbcommon0 \
    libgbm1 \
    libpango-1.0-0 \
    libasound2 \
    libgtk-3-0 \
    libxshmfence1 \
    && apt-get clean

# Install Poetry
RUN pip install poetry

# Set the working directory in the container
WORKDIR /app

# Copy the project files into the container
COPY . /app

# Install dependencies
RUN poetry install --only main --no-root

# Install Playwright browsers
RUN poetry run playwright install --with-deps

# Set environment variables (optional, for defaults)
ENV AZURE_SA_KEY=""

# Command to run your script
CMD ["poetry", "run", "python", "src/create_catalog.py"]