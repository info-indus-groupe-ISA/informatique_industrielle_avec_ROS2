from setuptools import find_packages, setup

package_name = "five_bars_drawing"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    extras_require={"test": ["pytest"]},
    zip_safe=True,
    maintainer="Abdelhakim Chatibi",
    maintainer_email="abdelhakim.chatibi@insa-strasbourg.fr",
    description="Dessin avec le système 5 barres (simulé ou réel) et tests de dessin en simulation",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "draw = five_bars_drawing.draw_node:main",
        ],
    },
)
