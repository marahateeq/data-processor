# Data Processor Service

A Python systemd service for processing data files in the background.

## Overview

This service continuously monitors an input directory for text files, processes them, and outputs the results. It runs as a systemd service on Linux servers.

## Features

- **Continuous Processing**: Monitors input directory at configurable intervals
- **Batch Processing**: Processes multiple files per iteration
- **Automatic Archival**: Archives processed files
- **Graceful Shutdown**: Handles SIGTERM and SIGINT signals
- **Logging**: Rotating file logs with configurable levels
- **Configuration**: YAML-based configuration
- **Resource Limits**: Configurable memory and CPU limits
- **Auto-restart**: systemd handles automatic restart on failure

## How It Works

1. **Monitor**: Checks input directory for `.txt` files
2. **Process**: Reads file content and transforms it
3. **Output**: Writes processed data to output directory as JSON
4. **Archive**: Moves original file to archive directory
5. **Repeat**: Waits for configured interval and repeats

## Processing Example

Input file (`/var/data/processor/input/sample.txt`):
```
hello world
this is a test
```

Output file (`/var/data/processor/output/sample_processed.json`):
```json
{
  "original_file": "sample.txt",
  "processed_at": "2025-11-09T12:00:00",
  "content": "HELLO WORLD\nTHIS IS A TEST",
  "lines": 2,
  "size_bytes": 28
}
```

## Directory Structure

```
data-processor/
├── processor.py          # Main service script
├── config.yaml           # Configuration file
├── requirements.txt      # Python dependencies
├── Jenkinsfile           # Build pipeline
└── README.md             # This file
```

## Installation

### Prerequisites
- Python 3.8+
- systemd (Linux)
- pip

### Manual Installation

1. **Create service user**:
   ```bash
   sudo useradd -r -s /bin/false serviceuser
   ```

2. **Install service**:
   ```bash
   # Create directories
   sudo mkdir -p /opt/services/data-processor
   sudo mkdir -p /var/data/processor/{input,output,archive}

   # Copy files
   sudo cp processor.py /opt/services/data-processor/
   sudo cp config.yaml /opt/services/data-processor/

   # Install Python dependencies
   cd /opt/services/data-processor
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt

   # Set permissions
   sudo chown -R serviceuser:serviceuser /opt/services/data-processor
   sudo chown -R serviceuser:serviceuser /var/data/processor
   sudo chmod +x /opt/services/data-processor/processor.py
   ```

3. **Install systemd service**:
   ```bash
   # Copy service file from deployment-config
   sudo cp ../deployment-config/system-services/data-processor/data-processor.service /etc/systemd/system/

   # Reload systemd
   sudo systemctl daemon-reload

   # Enable and start service
   sudo systemctl enable data-processor
   sudo systemctl start data-processor
   ```

### Automated Installation with Ansible

```bash
cd ../pipeline-deployment
ansible-playbook deploy-system-service.yml \
  -i ../deployment-config/inventory.ini \
  -e "env=prod service_name=data-processor"
```

## Configuration

### config.yaml

```yaml
service:
  name: data-processor
  version: 1.0.0
  environment: production

processing:
  interval_seconds: 60      # Time between processing cycles
  batch_size: 100           # Max files per batch
  max_workers: 4            # Concurrent processing threads
  timeout_seconds: 300      # Processing timeout

paths:
  input: /var/data/processor/input
  output: /var/data/processor/output
  archive: /var/data/processor/archive
  logs: /opt/services/data-processor/logs

logging:
  level: INFO              # DEBUG, INFO, WARNING, ERROR, CRITICAL
  file: /opt/services/data-processor/logs/processor.log
  max_bytes: 10485760      # 10MB
  backup_count: 5          # Keep 5 old log files
```

### Environment Variables

Can override config values:
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `PROCESSING_INTERVAL`: Processing interval in seconds
- `CONFIG_PATH`: Path to config file
- `DATA_PATH`: Base path for data directories

## Usage

### Start Service

```bash
sudo systemctl start data-processor
```

### Stop Service

```bash
sudo systemctl stop data-processor
```

### Restart Service

```bash
sudo systemctl restart data-processor
```

### Check Status

```bash
sudo systemctl status data-processor
```

### View Logs

```bash
# Real-time logs
sudo journalctl -u data-processor -f

# Last 50 lines
sudo journalctl -u data-processor -n 50

# Logs since boot
sudo journalctl -u data-processor -b

# Service log file
tail -f /opt/services/data-processor/logs/processor.log
```

### Enable Auto-start

```bash
sudo systemctl enable data-processor
```

### Disable Auto-start

```bash
sudo systemctl disable data-processor
```

## Testing

### Add Test Files

```bash
# Create test file
echo "test data" | sudo tee /var/data/processor/input/test001.txt

# Watch for processing
watch "ls -lh /var/data/processor/{input,output,archive}"
```

### Manual Run

```bash
cd /opt/services/data-processor
source venv/bin/activate
python processor.py
```

### Check Processed Files

```bash
# View processed output
cat /var/data/processor/output/test001_processed.json

# Check archive
ls -lh /var/data/processor/archive/
```

## Monitoring

### Service Health

```bash
# Check if running
systemctl is-active data-processor

# Check if enabled
systemctl is-enabled data-processor

# Full status
systemctl status data-processor
```

### Resource Usage

```bash
# Memory usage
systemctl status data-processor | grep Memory

# CPU usage
top -p $(pgrep -f processor.py)

# Disk usage
du -sh /var/data/processor/*
```

### Log Analysis

```bash
# Count processed files
grep "Processing file:" /opt/services/data-processor/logs/processor.log | wc -l

# Find errors
grep ERROR /opt/services/data-processor/logs/processor.log

# Processing statistics
grep "Total statistics:" /opt/services/data-processor/logs/processor.log | tail -1
```

## Troubleshooting

### Service Won't Start

1. **Check logs**:
   ```bash
   sudo journalctl -u data-processor -n 50
   ```

2. **Verify permissions**:
   ```bash
   ls -l /opt/services/data-processor/
   ls -l /var/data/processor/
   ```

3. **Test manually**:
   ```bash
   cd /opt/services/data-processor
   sudo -u serviceuser ./venv/bin/python processor.py
   ```

### Files Not Processing

1. **Check input directory**:
   ```bash
   ls -lh /var/data/processor/input/
   ```

2. **Verify file format** (must be `.txt`)

3. **Check service status**:
   ```bash
   systemctl status data-processor
   ```

### High Resource Usage

1. **Reduce batch size** in `config.yaml`:
   ```yaml
   processing:
     batch_size: 50
   ```

2. **Increase interval**:
   ```yaml
   processing:
     interval_seconds: 120
   ```

3. **Set resource limits** in systemd service file

### Logs Growing Too Large

1. **Reduce log level**:
   ```yaml
   logging:
     level: WARNING
   ```

2. **Decrease retention**:
   ```yaml
   logging:
     max_bytes: 5242880  # 5MB
     backup_count: 3
   ```

## Development

### Local Development

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run locally
python processor.py
```

### Modify Processing Logic

Edit `process_file()` function in `processor.py`:

```python
def process_file(file_path: Path, output_dir: Path, archive_dir: Path) -> bool:
    # Your custom processing logic here
    pass
```

### Add New Configuration

1. Add to `config.yaml`
2. Update `get_default_config()` in `processor.py`
3. Use in processing logic

## Jenkins Build

### Build Pipeline

The Jenkinsfile defines:
1. **Init**: Determine version
2. **Setup**: Create Python virtual environment
3. **Test**: Validate syntax and config
4. **Package**: Create tarball with all files
5. **Publish**: Archive artifacts (on tag builds)

### Trigger Build

**Manual**:
- Jenkins → data-processor job → Build Now

**Automated**:
- Push to main: Builds package
- Push tag: Builds and publishes release

### Build Output

Creates `data-processor-{version}.tar.gz` containing:
- processor.py
- config.yaml
- requirements.txt
- venv/ (virtual environment)
- install.sh (installation script)

## Deployment

### Using Jenkins Package

```bash
# Download from Jenkins artifacts
wget http://jenkins/job/data-processor/lastSuccessfulBuild/artifact/data-processor-1.0.0.tar.gz

# Extract
tar -xzf data-processor-1.0.0.tar.gz

# Install
cd data-processor
sudo bash install.sh
```

### Using Ansible

```bash
cd ../pipeline-deployment
ansible-playbook deploy-system-service.yml \
  -i ../deployment-config/inventory.ini \
  -e "env=prod service_name=data-processor"
```

## Security

### Service User

Service runs as `serviceuser` (non-root):
- No login shell
- Limited permissions
- Cannot escalate privileges

### Resource Limits

systemd service file includes:
- Memory limit (default: 512MB)
- CPU quota (default: 50%)
- Private /tmp directory
- Read-only system directories

### File Permissions

```bash
# Service files: owned by serviceuser
/opt/services/data-processor/   drwxr-xr-x serviceuser:serviceuser

# Data files: owned by serviceuser
/var/data/processor/           drwxr-xr-x serviceuser:serviceuser
```

## Performance

### Benchmarks

- Processes ~100 small files per minute
- Memory usage: 50-100MB
- CPU usage: <10% on average

### Optimization Tips

1. **Increase batch size** for more throughput
2. **Add parallel processing** with multiprocessing
3. **Use binary mode** for large files
4. **Implement caching** for repeated operations
5. **Add database** for tracking processed files

## Future Enhancements

- [ ] Add database integration for state tracking
- [ ] Implement webhook notifications
- [ ] Add prometheus metrics endpoint
- [ ] Support for multiple file types
- [ ] Parallel processing with multiprocessing
- [ ] Automatic error recovery and retry logic
- [ ] Configuration hot-reload
- [ ] API endpoint for status/control

## License

Internal use only - proprietary
