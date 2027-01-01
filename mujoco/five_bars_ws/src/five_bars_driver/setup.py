from setuptools import find_packages, setup

package_name = 'five_bars_driver'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/driver.launch.py']),
        ('share/' + package_name + '/config', ['config/motors.yaml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='A COMPLETER',
    maintainer_email='a.completer@example.com',
    description='Pilotage des servomoteurs Dynamixel du mecanisme 5 barres',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'motor_node = five_bars_driver.motor_node:main',
        ],
    },
)
