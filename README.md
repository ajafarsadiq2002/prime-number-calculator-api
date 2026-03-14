# Prime Number Calculator API -- VCC Assignment 3

**Student:** Jafar Sadiq A (M25AI2113)
**Course:** Virtual and Cloud Computing
**Assignment:** 3 -- Auto-Scaling Cloud Application

---

## Description

The Prime Number Calculator API is a high-performance REST API built with FastAPI that computes prime numbers up to a given value N using the Sieve of Eratosthenes algorithm. The system includes real-time resource monitoring and automatic cloud-based horizontal scaling through AWS EC2. When computational load exceeds predefined thresholds, the system automatically launches additional cloud instances to handle the demand, and terminates them when load normalizes.

## Features

- **Prime Computation Endpoint:** Compute all primes up to N (max 100,000,000) via a simple GET request.
- **Sieve of Eratosthenes:** Efficient algorithm implementation for prime number generation.
- **Health Check Endpoint:** Root endpoint for verifying API availability.
- **Resource Monitoring:** Continuous CPU, RAM, and Disk monitoring using psutil with configurable thresholds.
- **Auto-Scaling:** Automatic EC2 instance provisioning via Boto3 when resources are strained.
- **Stress Testing:** Concurrent load testing with configurable worker counts and input values.
- **Cloud Deployment:** User data script for automated EC2 instance bootstrapping.

## Project Structure

```
prime_number_calculator_api/
|-- app/
|   |-- main.py                 # FastAPI application with compute endpoint
|-- monitor/
|   |-- monitor.py              # Resource monitoring with scaling triggers
|-- scaling/
|   |-- auto_scale.py           # AWS EC2 auto-scaling (launch/terminate)
|-- deployment/
|   |-- user_data.sh            # EC2 startup bootstrap script
|-- stress_test/
|   |-- run_stress.py           # Concurrent stress testing script
|-- docs/
|   |-- step_by_step_guide.md   # Full setup and usage walkthrough
|   |-- report.md               # Academic report
|   |-- architecture.md         # System architecture documentation
|   |-- video_script.md         # Demonstration video script
|-- requirements.txt            # Python dependencies
|-- README.md                   # This file
```

## Setup

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- AWS account with EC2 access (for auto-scaling features)
- AWS CLI configured with valid credentials (for auto-scaling features)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/jafar-sadiq/prime-number-calculator-api.git
   cd prime-number-calculator-api
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the FastAPI application:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. Verify the server is running by visiting:
   ```
   http://localhost:8000/
   ```

## API Documentation

### Health Check

```
GET /
```

**Response:**
```json
{
    "status": "healthy",
    "service": "Prime Number Calculator API",
    "version": "1.0.0",
    "student": "Jafar Sadiq A (M25AI2113)",
    "assignment": "VCC Assignment 3"
}
```

### Compute Primes

```
GET /compute/{n}
```

**Parameters:**
- `n` (integer, path): The upper bound for prime computation. Must be between 2 and 100,000,000.

**Response:**
```json
{
    "input_n": 1000000,
    "total_count": 78498,
    "computation_time_seconds": 0.085432,
    "display_cap": 1000,
    "is_truncated": true,
    "primes": [2, 3, 5, 7, 11, "..."]
}
```

**Error Response (invalid input):**
```json
{
    "detail": "Input value n must be >= 2. Received: 1"
}
```

### Interactive Docs

FastAPI provides automatic interactive API documentation:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## How to Run Monitoring

Start the resource monitor in a separate terminal:

```bash
python monitor/monitor.py
```

The monitor will:
- Poll CPU, RAM, and Disk usage every 5 seconds.
- Display metrics in the format: `[MONITOR] CPU: 78.5% | RAM: 65.2% | Disk: 45.1%`
- Trigger auto-scaling when any metric exceeds 75%.
- Trigger scale-down when all metrics drop below 50%.

## How to Run Stress Tests

Ensure the FastAPI server is running, then in a separate terminal:

```bash
python stress_test/run_stress.py
```

The stress test will:
- Send concurrent requests for N = 1,000,000 / 5,000,000 / 10,000,000 / 50,000,000.
- Use 10 concurrent worker threads per test.
- Report response times, server computation times, and prime counts.

## AWS Configuration

For the auto-scaling features to work, configure the following:

1. Set up AWS credentials via `aws configure` or environment variables.
2. Update the constants in `scaling/auto_scale.py`:
   - `EC2_AMI_ID`: The AMI ID for your target region.
   - `EC2_KEY_PAIR_NAME`: Your EC2 key pair name.
   - `EC2_SECURITY_GROUP_ID`: A security group allowing inbound traffic on port 8000.
3. Update the git clone URL in `deployment/user_data.sh` to point to your repository.

## License

This project is developed as part of the Virtual and Cloud Computing course assignment. For academic use only.
