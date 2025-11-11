"""Setup script for the ReAct Agent Framework."""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="react-agent-framework",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A production-ready AI agent framework implementing the ReAct pattern",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/react-agent-framework",
    packages=find_packages(exclude=["tests", "tests.*", "examples", "docs"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Typing :: Typed",
    ],
    python_requires=">=3.11",
    install_requires=[
        "anthropic>=0.34.0",
        "python-dotenv>=1.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "mypy>=1.5.0",
            "ruff>=0.1.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "react-agent=src.cli:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
