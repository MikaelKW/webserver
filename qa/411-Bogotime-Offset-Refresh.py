from base import *

import conf
import ctypes
import os
import time


def base_library ():
    for name in ("libcherokee-base.dylib", "libcherokee-base.so"):
        path = os.path.join (conf.CHEROKEE_MODS, name)
        if os.path.exists (path):
            return path
    return None


class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name           = "Bogotime refreshes the local offset when the time zone changes"
        self.proxy_suitable = False
        self.private_server = True

    def Precondition (self):
        return base_library () is not None

    def Run (self, host, port):
        lib = ctypes.CDLL (base_library ())
        lib.cherokee_bogotime_init.restype = ctypes.c_int
        lib.cherokee_bogotime_init.argtypes = []
        lib.cherokee_bogotime_update.restype = ctypes.c_int
        lib.cherokee_bogotime_update.argtypes = []
        lib.cherokee_bogotime_free.restype = ctypes.c_int
        lib.cherokee_bogotime_free.argtypes = []
        tzloc = ctypes.c_long.in_dll (lib, "cherokee_bogonow_tzloc")

        saved_tz = os.environ.get ("TZ")
        try:
            os.environ["TZ"] = "IST-5:30"
            time.tzset ()
            if lib.cherokee_bogotime_init () != 0:
                return -1
            if lib.cherokee_bogotime_update () != 0:
                return -1
            if tzloc.value != 330:
                return -1

            os.environ["TZ"] = "NST3:30"
            time.tzset ()
            second = int (time.time ())
            while int (time.time ()) == second:
                time.sleep (0.05)
            if lib.cherokee_bogotime_update () != 0:
                return -1
            if tzloc.value != -210:
                return -1
        finally:
            lib.cherokee_bogotime_free ()
            if saved_tz is None:
                os.environ.pop ("TZ", None)
            else:
                os.environ["TZ"] = saved_tz
            time.tzset ()

        return 0
