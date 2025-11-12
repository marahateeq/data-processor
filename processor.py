#!/usr/bin/env python3
"""
Data Processor Service
A systemd service for processing data files from input directory to output directory
"""

import os
import sys
import time
import logging
import yaml
import signal
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

# Service state
is_running = True

def load_config(config_path: str = 'config.yaml') -> Dict[str, Any]:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        logging.warning(f"Config file {config_path} not found, using defaults")
        return get_default_config()
    except Exception as e:
        logging.error(f"Error loading config: {e}")
        return get_default_config()

def get_default_config() -> Dict[str, Any]:
    """Get default configuration"""
    return {
        'service': {
            'name': 'data-processor',
            'version': '1.0.0',
            'environment': 'production'
        },
        'processing': {
            'interval_seconds': 60,
            'batch_size': 100,
            'max_workers': 4,
            'timeout_seconds': 300
        },
        'paths': {
            'input': '/var/data/processor/input',
            'output': '/var/data/processor/output',
            'archive': '/var/data/processor/archive',
            'logs': '/opt/services/data-processor/logs'
        },
        'logging': {
            'level': 'INFO',
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'file': '/opt/services/data-processor/logs/processor.log',
            'max_bytes': 10485760,
            'backup_count': 5
        }
    }

def setup_logging(config: Dict[str, Any]):
    """Setup logging configuration"""
    from logging.handlers import RotatingFileHandler

    log_config = config.get('logging', {})
    log_level = os.getenv('LOG_LEVEL', log_config.get('level', 'INFO'))
    log_format = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    log_file = log_config.get('file', '/opt/services/data-processor/logs/processor.log')

    # Create log directory if it doesn't exist
    log_dir = os.path.dirname(log_file)
    os.makedirs(log_dir, exist_ok=True)

    # Setup handlers
    handlers = [
        logging.StreamHandler(sys.stdout),
        RotatingFileHandler(
            log_file,
            maxBytes=log_config.get('max_bytes', 10485760),
            backupCount=log_config.get('backup_count', 5)
        )
    ]

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=handlers
    )

def ensure_directories(config: Dict[str, Any]):
    """Ensure all required directories exist"""
    paths = config.get('paths', {})

    for path_name, path_value in paths.items():
        path = Path(path_value)
        if not path.exists():
            logging.info(f"Creating directory: {path}")
            path.mkdir(parents=True, exist_ok=True)

def process_file(file_path: Path, output_dir: Path, archive_dir: Path) -> bool:
    """
    Process a single file

    Args:
        file_path: Path to input file
        output_dir: Directory for processed files
        archive_dir: Directory to archive original files

    Returns:
        True if processing successful, False otherwise
    """
    try:
        logging.info(f"Processing file: {file_path.name}")

        # Read file content
        with open(file_path, 'r') as f:
            content = f.read()

        # Process content (example: convert to uppercase, add timestamp)
        processed_content = {
            'original_file': file_path.name,
            'processed_at': datetime.utcnow().isoformat(),
            'content': content.upper(),
            'lines': len(content.splitlines()),
            'size_bytes': len(content)
        }

        # Write processed file
        output_file = output_dir / f"{file_path.stem}_processed.json"
        with open(output_file, 'w') as f:
            json.dump(processed_content, f, indent=2)

        logging.info(f"Created processed file: {output_file.name}")

        # Archive original file
        archive_file = archive_dir / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file_path.name}"
        file_path.rename(archive_file)

        logging.info(f"Archived original file to: {archive_file.name}")

        return True

    except Exception as e:
        logging.error(f"Error processing file {file_path.name}: {e}")
        return False

def process_batch(config: Dict[str, Any]) -> Dict[str, int]:
    """
    Process a batch of files from input directory

    Returns:
        Dictionary with processing statistics
    """
    paths = config.get('paths', {})
    processing = config.get('processing', {})

    input_dir = Path(paths.get('input', '/var/data/processor/input'))
    output_dir = Path(paths.get('output', '/var/data/processor/output'))
    archive_dir = Path(paths.get('archive', '/var/data/processor/archive'))

    batch_size = processing.get('batch_size', 100)

    # Find files to process
    files = list(input_dir.glob('*.txt'))[:batch_size]

    if not files:
        logging.debug("No files to process")
        return {'processed': 0, 'failed': 0, 'total': 0}

    logging.info(f"Found {len(files)} files to process")

    stats = {'processed': 0, 'failed': 0, 'total': len(files)}

    for file_path in files:
        if process_file(file_path, output_dir, archive_dir):
            stats['processed'] += 1
        else:
            stats['failed'] += 1

    logging.info(f"Batch complete: {stats['processed']} processed, {stats['failed']} failed")

    return stats

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global is_running

    signal_name = signal.Signals(signum).name
    logging.info(f"Received signal {signal_name}, shutting down gracefully...")
    is_running = False

def main():
    """Main service loop"""
    global is_running

    logging.info("=" * 60)
    logging.info("Data Processor Service Starting")
    logging.info("=" * 60)

    # Load configuration
    config_path = os.getenv('CONFIG_PATH', 'config.yaml')
    config = load_config(config_path)

    service_info = config.get('service', {})
    logging.info(f"Service: {service_info.get('name', 'data-processor')}")
    logging.info(f"Version: {service_info.get('version', '1.0.0')}")
    logging.info(f"Environment: {service_info.get('environment', 'production')}")

    # Setup signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    # Ensure directories exist
    ensure_directories(config)

    # Get processing interval
    processing = config.get('processing', {})
    interval = int(os.getenv('PROCESSING_INTERVAL', processing.get('interval_seconds', 60)))

    logging.info(f"Processing interval: {interval} seconds")
    logging.info("Service started successfully")
    logging.info("=" * 60)

    # Main processing loop
    iteration = 0
    total_stats = {'processed': 0, 'failed': 0, 'total': 0}

    while is_running:
        try:
            iteration += 1
            logging.info(f"Starting iteration #{iteration}")

            # Process batch of files
            batch_stats = process_batch(config)

            # Update totals
            total_stats['processed'] += batch_stats['processed']
            total_stats['failed'] += batch_stats['failed']
            total_stats['total'] += batch_stats['total']

            # Log statistics
            if iteration % 10 == 0:
                logging.info(f"Total statistics: {total_stats}")

            # Wait for next iteration
            if is_running:
                logging.debug(f"Waiting {interval} seconds until next iteration...")
                time.sleep(interval)

        except Exception as e:
            logging.error(f"Error in main loop: {e}", exc_info=True)
            if is_running:
                time.sleep(interval)

    # Shutdown
    logging.info("=" * 60)
    logging.info("Data Processor Service Stopping")
    logging.info(f"Final statistics: {total_stats}")
    logging.info("=" * 60)
    logging.info("Service stopped successfully")

if __name__ == '__main__':
    # Load config for logging setup
    config = load_config()
    setup_logging(config)

    try:
        main()
    except KeyboardInterrupt:
        logging.info("Service interrupted by user")
        sys.exit(0)
    except Exception as e:
        logging.critical(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
