#!/usr/bin/env python3
"""
Setup script for initializing the Meeting Intelligence RAG system.
"""

import os
import sys
import subprocess

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


def check_requirements():
    """Check if required tools are installed."""
    print("🔍 Checking requirements...")

    tools = ['docker', 'docker-compose']
    missing = []

    for tool in tools:
        try:
            subprocess.run([tool, '--version'], capture_output=True, check=True)
            print(f"  ✅ {tool} found")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"  ❌ {tool} not found")
            missing.append(tool)

    if missing:
        print(f"\n❌ Missing tools: {', '.join(missing)}")
        print("Please install them before continuing.")
        return False

    return True


def check_env_file():
    """Check if .env file exists and has required variables."""
    print("\n🔍 Checking environment configuration...")

    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    example_path = os.path.join(os.path.dirname(__file__), '..', '.env.example')

    if not os.path.exists(env_path):
        print("  ⚠️  .env file not found")
        print("  📝 Creating .env from .env.example...")

        if os.path.exists(example_path):
            with open(example_path, 'r') as f:
                content = f.read()
            with open(env_path, 'w') as f:
                f.write(content)
            print("  ✅ .env file created")
            print("  ⚠️  Please edit .env and add your API keys!")
            return False
        else:
            print("  ❌ .env.example not found!")
            return False

    # Check required variables
    required_vars = [
        'NOTION_API_KEY',
        'OPENAI_API_KEY',
        'ANTHROPIC_API_KEY',
    ]

    with open(env_path, 'r') as f:
        content = f.read()

    missing_vars = []
    for var in required_vars:
        if f'{var}=' not in content or f'{var}=\n' in content or f'{var}=secret_' in content:
            missing_vars.append(var)

    if missing_vars:
        print(f"  ⚠️  Missing or placeholder values for: {', '.join(missing_vars)}")
        print("  Please update your .env file with real API keys.")
        return False

    print("  ✅ Environment configured")
    return True


def start_services():
    """Start Docker services."""
    print("\n🚀 Starting services...")

    project_dir = os.path.join(os.path.dirname(__file__), '..')

    try:
        subprocess.run(
            ['docker-compose', 'up', '-d'],
            cwd=project_dir,
            check=True
        )
        print("  ✅ Services started")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ❌ Failed to start services: {e}")
        return False


def run_migrations():
    """Run database migrations."""
    print("\n📦 Running database migrations...")

    try:
        # Wait for postgres to be ready
        import time
        time.sleep(5)

        project_dir = os.path.join(os.path.dirname(__file__), '..')
        subprocess.run(
            ['docker-compose', 'exec', 'api', 'alembic', 'upgrade', 'head'],
            cwd=project_dir,
            check=True
        )
        print("  ✅ Migrations completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ⚠️  Migrations may have failed: {e}")
        return True  # Continue anyway


def print_success():
    """Print success message with URLs."""
    print("\n" + "="*50)
    print("🎉 Setup complete!")
    print("="*50)
    print("\n📍 Access points:")
    print("  • Frontend (Streamlit): http://localhost:8501")
    print("  • API (FastAPI):        http://localhost:8000")
    print("  • API Docs:             http://localhost:8000/docs")
    print("  • Qdrant Dashboard:     http://localhost:6333/dashboard")
    print("\n📝 Next steps:")
    print("  1. Configure your Notion database")
    print("  2. Access the frontend and login")
    print("  3. Trigger a sync from Admin page")
    print("\n💡 Useful commands:")
    print("  • View logs:    docker-compose logs -f")
    print("  • Stop:         docker-compose down")
    print("  • Restart:      docker-compose restart")


def main():
    """Main setup function."""
    print("="*50)
    print("🎬 Meeting Intelligence RAG - Setup")
    print("="*50)

    if not check_requirements():
        sys.exit(1)

    env_ok = check_env_file()
    if not env_ok:
        print("\n⚠️  Please configure your .env file and run this script again.")
        sys.exit(1)

    if not start_services():
        sys.exit(1)

    run_migrations()

    print_success()


if __name__ == '__main__':
    main()
