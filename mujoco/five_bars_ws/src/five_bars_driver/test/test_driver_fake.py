"""Tests du pilote simulé, qui joue le rôle des moteurs dans les tests du nœud."""

from five_bars_driver.dxl_driver import FakeDriver


def test_motor_without_torque_does_not_move():
    driver = FakeDriver(initial_ticks=512)
    driver.open()
    driver.write_goals({1: 700}, speed=100)
    assert driver.read_positions([1]) == {1: 512}


def test_motor_with_torque_reaches_goal():
    driver = FakeDriver()
    driver.open()
    driver.enable_torque([1], True)
    driver.write_goals({1: 700}, speed=100)
    assert driver.read_positions([1]) == {1: 700}
    assert driver.last_speed == 100


def test_hardware_limits_block_the_goal():
    """Même si le logiciel se trompait, la butée programmée dans le servo gagne."""
    driver = FakeDriver()
    driver.open()
    driver.set_angle_limits({1: (400, 600)})
    driver.enable_torque([1], True)
    driver.write_goals({1: 900}, speed=100)
    assert driver.read_positions([1]) == {1: 600}


def test_read_failure_is_reported_as_none():
    driver = FakeDriver()
    driver.open()
    driver.fail_reads = True
    assert driver.read_positions([1, 2]) == {1: None, 2: None}


def test_close_closes_the_link():
    driver = FakeDriver()
    driver.open()
    driver.close()
    assert not driver.is_open
