"""Tilt and compass maths for a phone lying flat."""
import math


def tilt(x, y, z):
    """(left-right, front-back) angle in degrees from the accelerometer."""
    return math.degrees(math.atan2(x, math.hypot(y, z))), math.degrees(math.atan2(y, math.hypot(x, z)))


def heading(x, y):
    """Magnetic heading of the top edge of a flat phone (Android axes): 0 north, 90 east."""
    return math.degrees(math.atan2(-x, y)) % 360


def direction(angle):
    names = ("شمال", "شمال شرقی", "شرق", "جنوب شرقی", "جنوب", "جنوب غربی", "غرب", "شمال غربی")
    return names[int((angle + 22.5) // 45) % 8]
