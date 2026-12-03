from setuptools import setup, find_packages

setup(
    name="seqall",
    version="1.0.0",
    description="Cross-platform, robust NCBI genome/SRA/metadata downloader with multi-channel failover and resume.",
    long_description=open("README.md", encoding="utf-8").read() if __import__("os").path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    url="https://github.com/zhangwencdc/Seqall",
    packages=find_packages(),
    python_requires=">=3.7",
    entry_points={"console_scripts": ["seqall=seqall.cli:main"]},
    classifiers=[
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
        "Topic :: Scientific/Engineering :: Bio-Informatics",
    ],
)