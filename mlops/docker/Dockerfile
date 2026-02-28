# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Install Poetry
RUN pip install poetry

# Set the working directory in the container
WORKDIR /app

# Copy the project files into the container
COPY . /app

# Install dependencies
RUN poetry install --no-dev --no-root

# Set environment variables (optional, for defaults)
ENV STORAGE_ACCOUNT_KEY=""

# Command to run your script
CMD ["poetry", "run", "python", "src/create_catalog.py"]