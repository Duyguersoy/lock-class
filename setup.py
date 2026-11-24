from setuptools import setup

setup(
    name="novavision-lock-class",
    version="0.1.0",
    description="Stabilize tracked object classes using temporal voting",
    packages=[
        "novavision.package",
        "novavision.package.executors",
        "novavision.package.models",
        "novavision.package.utils",
    ],
    package_dir={"novavision.package": "src"},
    install_requires=["pydantic>=2.10,<3"],
    python_requires=">=3.9",
    zip_safe=False,
)