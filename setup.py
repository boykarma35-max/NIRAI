from setuptools import setup, find_packages

setup(
    name="nirai-backend",
    version="0.1.0",
    description="NIRAI Video Generation Backend API",
    author="NIRAI Team",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "fastapi==0.104.1",
        "uvicorn==0.24.0",
        "python-multipart==0.0.6",
        "pydantic==2.5.0",
        "pydantic-settings==2.1.0",
        "aiofiles==23.2.1",
        "python-dotenv==1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "nirai-api=app.main:app",
        ],
    },
)
