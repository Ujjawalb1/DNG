from setuptools import setup,find_packages

setup(
    name="Dolce and Gabbana Invoice Package",
    version="0.1.2",
    author="Ujjawal Bhatia",
    author_email="ujjawalb@engineosol.com",
    description = "package for einvoices",
    packages = find_packages(where="src"),
    package_dir={"": "src"},  # Maps package location
    install_requires=[  # Dependencies from `requirements.txt`
        line.strip() for line in open("requirements.txt") if line.strip() and not line.startswith("#")
    ],
    python_requires=">=3.12",
)