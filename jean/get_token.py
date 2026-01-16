#!/usr/bin/env python3
"""
Matrix Access Token Generator for Jean Bot
Automatically generates and saves access token to .env
"""
import asyncio
import sys
import os
import getpass
from pathlib import Path

try:
    from nio import AsyncClient, LoginResponse
except ImportError:
    print("❌ matrix-nio not installed. Run: pip install matrix-nio")
    sys.exit(1)


async def get_token(homeserver: str, user_id: str, password: str, device_name: str = "Jean Bot"):
    """Login and get access token."""
    client = AsyncClient(homeserver, user_id)
    
    try:
        response = await client.login(password, device_name=device_name)
        
        if isinstance(response, LoginResponse):
            return {
                "access_token": response.access_token,
                "device_id": response.device_id,
                "user_id": response.user_id
            }
        else:
            print(f"❌ Login failed: {response}")
            return None
    finally:
        await client.close()


def update_env_file(token_data: dict):
    """Update .env file with token data."""
    env_path = Path(".env")
    
    if not env_path.exists():
        if Path(".env.example").exists():
            import shutil
            shutil.copy(".env.example", ".env")
        else:
            print("❌ No .env or .env.example found")
            return False
    
    # Read current content
    with open(env_path, "r") as f:
        content = f.read()
    
    # Update values
    replacements = {
        "MATRIX_ACCESS_TOKEN": token_data["access_token"],
        "MATRIX_DEVICE_ID": token_data["device_id"],
    }
    
    for key, value in replacements.items():
        if f"{key}=" in content:
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if line.startswith(f"{key}="):
                    lines[i] = f"{key}={value}"
            content = "\n".join(lines)
        else:
            content += f"\n{key}={value}"
    
    # Write back
    with open(env_path, "w") as f:
        f.write(content)
    
    return True


async def main():
    print("🔐 Matrix Access Token Generator")
    print("=" * 40)
    print("")
    
    # Get parameters
    if len(sys.argv) >= 4:
        homeserver = sys.argv[1]
        user_id = sys.argv[2]
        password = sys.argv[3]
    else:
        homeserver = input("Homeserver URL (e.g., https://matrix.example.com): ").strip()
        user_id = input("User ID (e.g., @jean:matrix.example.com): ").strip()
        password = getpass.getpass("Password: ")
    
    device_name = os.environ.get("DEVICE_NAME", "Jean Matrix Bot")
    
    print("")
    print("🔄 Logging in...")
    
    token_data = await get_token(homeserver, user_id, password, device_name)
    
    if token_data:
        print("")
        print("✅ Login successful!")
        print("")
        print(f"   User ID:      {token_data['user_id']}")
        print(f"   Device ID:    {token_data['device_id']}")
        print(f"   Access Token: {token_data['access_token'][:20]}...")
        print("")
        
        if update_env_file(token_data):
            print("✅ Token saved to .env")
        else:
            print("")
            print("⚠️  Could not update .env automatically.")
            print("   Please add manually:")
            print(f"   MATRIX_ACCESS_TOKEN={token_data['access_token']}")
            print(f"   MATRIX_DEVICE_ID={token_data['device_id']}")
    else:
        print("❌ Failed to get token")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
