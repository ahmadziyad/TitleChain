"""Verify project structure setup"""

import os
import sys
from pathlib import Path

def check_directory_structure():
    """Verify all required directories exist"""
    required_dirs = [
        "src",
        "src/agents",
        "src/api",
        "src/config",
        "src/infrastructure",
        "src/models",
        "src/repositories",
        "src/services",
        "src/utils",
        "tests",
        "scripts",
    ]
    
    missing_dirs = []
    for dir_path in required_dirs:
        if not os.path.isdir(dir_path):
            missing_dirs.append(dir_path)
    
    return missing_dirs


def check_required_files():
    """Verify all required files exist"""
    required_files = [
        "requirements.txt",
        "docker-compose.yml",
        ".env.example",
        ".gitignore",
        "README.md",
        "Makefile",
        "src/__init__.py",
        "src/main.py",
        "src/config/__init__.py",
        "src/config/settings.py",
        "scripts/init-db.sql",
        "tests/__init__.py",
        "tests/conftest.py",
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.isfile(file_path):
            missing_files.append(file_path)
    
    return missing_files


def verify_configuration_file():
    """Verify configuration file has required settings"""
    config_file = Path("src/config/settings.py")
    if not config_file.exists():
        return False, "Configuration file not found"
    
    content = config_file.read_text()
    required_settings = [
        "rabbitmq_host",
        "postgres_host",
        "neo4j_uri",
        "minio_endpoint",
        "max_workers",
        "small_file_threshold",
        "large_file_threshold",
    ]
    
    missing_settings = []
    for setting in required_settings:
        if setting not in content:
            missing_settings.append(setting)
    
    if missing_settings:
        return False, f"Missing settings: {', '.join(missing_settings)}"
    
    return True, "All required settings present"


def main():
    """Run all verification checks"""
    print("=" * 60)
    print("Title Chain Automation System - Setup Verification")
    print("=" * 60)
    print()
    
    # Check directories
    print("Checking directory structure...")
    missing_dirs = check_directory_structure()
    if missing_dirs:
        print(f"❌ Missing directories: {', '.join(missing_dirs)}")
        return False
    else:
        print("✓ All required directories present")
    
    # Check files
    print("\nChecking required files...")
    missing_files = check_required_files()
    if missing_files:
        print(f"❌ Missing files: {', '.join(missing_files)}")
        return False
    else:
        print("✓ All required files present")
    
    # Check configuration
    print("\nChecking configuration...")
    config_ok, config_msg = verify_configuration_file()
    if not config_ok:
        print(f"❌ {config_msg}")
        return False
    else:
        print(f"✓ {config_msg}")
    
    # Check Docker Compose
    print("\nChecking Docker Compose configuration...")
    docker_compose = Path("docker-compose.yml")
    content = docker_compose.read_text()
    required_services = ["rabbitmq", "postgres", "neo4j", "minio"]
    missing_services = []
    for service in required_services:
        if service not in content:
            missing_services.append(service)
    
    if missing_services:
        print(f"❌ Missing services: {', '.join(missing_services)}")
        return False
    else:
        print("✓ All required services configured")
    
    print("\n" + "=" * 60)
    print("✓ Project structure setup complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Copy .env.example to .env and configure")
    print("2. Run 'docker-compose up -d' to start services")
    print("3. Install dependencies: pip install -r requirements.txt")
    print("4. Run the application: python -m src.main")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
