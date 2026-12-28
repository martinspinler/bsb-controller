import ctypes
import os


_STA_UNSYNC = 0x0040


class _Timex(ctypes.Structure):
    """ Beginning of struct timex, see man adjtimex(2) """
    _fields_ = [
        ("modes", ctypes.c_uint),
        ("offset", ctypes.c_long),
        ("freq", ctypes.c_long),
        ("maxerror", ctypes.c_long),
        ("esterror", ctypes.c_long),
        ("status", ctypes.c_int),
        ("_rest", ctypes.c_byte * 256),
    ]


def is_clock_synchronized() -> bool:
    """
    Ask the Linux kernel if the system clock is synchronized. This only reads the state (modes = 0).

    The flag is maintained by the NTP client (systemd-timesyncd, ntpd, chrony with rtcsync option). The kernel
    drops it by itself when the client doesn't update the clock for some hours.
    """
    timex = _Timex()
    try:
        adjtimex = ctypes.CDLL(None, use_errno=True).adjtimex
    except (AttributeError, OSError, TypeError) as e:
        raise OSError("adjtimex is not available") from e

    if adjtimex(ctypes.byref(timex)) == -1:
        errno = ctypes.get_errno()
        raise OSError(errno, os.strerror(errno))
    return not timex.status & _STA_UNSYNC
