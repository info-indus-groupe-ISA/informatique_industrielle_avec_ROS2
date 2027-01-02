"""Tests de la logique de conversion et de sécurité (sans ROS, sans matériel)."""

import math

import pytest

from five_bars_driver.conversion import (
    RAD_PER_TICK,
    JointConfig,
    angle_to_ticks,
    clamp,
    offset_from_reference,
    safe_goal_ticks,
    ticks_limits,
    ticks_to_angle,
    validate_command,
)


def make_cfg(**overrides):
    params = dict(
        name='joint_1', dxl_id=1, offset_ticks=512, direction=1, q_min=-0.5, q_max=0.5
    )
    params.update(overrides)
    return JointConfig(**params)


# --- conversion angle <-> ticks -------------------------------------------

def test_zero_angle_gives_offset():
    assert angle_to_ticks(0.0, offset_ticks=400) == 400


def test_round_trip_within_one_tick():
    for q in (-0.7, -0.1, 0.0, 0.4, 0.9):
        ticks = angle_to_ticks(q, 512)
        assert ticks_to_angle(ticks, 512) == pytest.approx(q, abs=RAD_PER_TICK)


def test_direction_minus_one_inverts_sign():
    assert angle_to_ticks(0.3, 512, direction=1) > 512
    assert angle_to_ticks(0.3, 512, direction=-1) < 512


def test_out_of_range_is_refused():
    with pytest.raises(ValueError):
        angle_to_ticks(math.pi, 512)  # 180 degres : sort de la plage de 300 degres


@pytest.mark.parametrize('bad', [math.nan, math.inf, -math.inf])
def test_non_finite_angle_is_refused(bad):
    with pytest.raises(ValueError):
        angle_to_ticks(bad, 512)


def test_full_range_is_300_degrees():
    span = ticks_to_angle(1023, 0) - ticks_to_angle(0, 0)
    assert math.degrees(span) == pytest.approx(300.0)


def test_clamp():
    assert clamp(2.0, -1.0, 1.0) == 1.0
    assert clamp(-2.0, -1.0, 1.0) == -1.0
    assert clamp(0.3, -1.0, 1.0) == 0.3


# --- limites et consignes sûres -------------------------------------------

def test_in_range_command_is_not_clamped():
    ticks, q_applied, clamped = safe_goal_ticks(0.2, make_cfg())
    assert not clamped
    assert q_applied == 0.2
    assert ticks == angle_to_ticks(0.2, 512)


def test_command_beyond_limit_is_clamped():
    cfg = make_cfg()
    ticks, q_applied, clamped = safe_goal_ticks(2.0, cfg)
    assert clamped
    assert q_applied == cfg.q_max
    assert ticks == angle_to_ticks(cfg.q_max, 512)


def test_safe_goal_never_leaves_declared_limits():
    """Quelle que soit la consigne, la cible reste dans les limites du servo."""
    for direction in (1, -1):
        cfg = make_cfg(direction=direction)
        low, high = ticks_limits(cfg)
        for i in range(-400, 401):
            ticks, _, _ = safe_goal_ticks(i / 100.0, cfg)
            assert low <= ticks <= high


def test_safe_goal_refuses_nan():
    with pytest.raises(ValueError):
        safe_goal_ticks(math.nan, make_cfg())


def test_ticks_limits_are_sorted_when_direction_is_reversed():
    low, high = ticks_limits(make_cfg(direction=-1))
    assert low < high


def test_config_rejects_bad_direction():
    with pytest.raises(ValueError):
        make_cfg(direction=0)


def test_config_rejects_inverted_limits():
    with pytest.raises(ValueError):
        make_cfg(q_min=0.5, q_max=-0.5)


def test_config_rejects_limits_outside_servo_range():
    with pytest.raises(ValueError):
        make_cfg(q_max=3.0)  # 512 + 586 ticks > 1023


# --- calibration sur une pose de référence ----------------------------------

@pytest.mark.parametrize('direction', [1, -1])
def test_offset_from_reference_reproduces_the_reference_reading(direction):
    """Le moteur lu à 640 dans la pose q = 1,95 rad doit être reconverti en 640."""
    offset = offset_from_reference(640, 1.95, direction)
    assert ticks_to_angle(640, offset, direction) == pytest.approx(1.95, abs=RAD_PER_TICK)


def test_offset_can_lie_outside_servo_range():
    """q = 0 peut ne pas être atteignable : l'offset sort alors de 0..1023."""
    offset = offset_from_reference(300, 2.5, 1)
    assert offset < 0
    cfg = JointConfig('q1', 1, offset, 1, q_min=1.6, q_max=2.6)
    low, high = ticks_limits(cfg)
    assert 0 <= low < high <= 1023


def test_reference_pose_is_inside_limits_after_calibration():
    offset = offset_from_reference(640, 1.95, -1)
    cfg = JointConfig('q4', 2, offset, -1, q_min=1.0, q_max=2.2)
    ticks, q_applied, clamped = safe_goal_ticks(1.95, cfg)
    assert not clamped
    assert ticks == pytest.approx(640, abs=1)


# --- validation des consignes [q1, q4] ----------------------------------------

def test_validate_command_accepts_the_right_size():
    assert validate_command([0.1, -0.2], 2) == [0.1, -0.2]


def test_validate_command_refuses_wrong_size():
    with pytest.raises(ValueError):
        validate_command([0.1], 2)
    with pytest.raises(ValueError):
        validate_command([0.1, 0.2, 0.3], 2)


def test_validate_command_refuses_empty_command():
    with pytest.raises(ValueError):
        validate_command([], 2)
