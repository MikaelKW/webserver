import re
import calendar
from base import *

# The local time of an access log entry, with its offset
NUM    = "336"
LOGGER = "combined"
UTC    = 0

CONF = """
vserver!%(num)s0!nick = logtime%(num)s
vserver!%(num)s0!document_root = %(root)s
vserver!%(num)s0!match = wildcard
vserver!%(num)s0!match!domain!1 = logtime%(num)s.test
vserver!%(num)s0!logger = %(logger)s
vserver!%(num)s0!logger!utc_time = %(utc)d
vserver!%(num)s0!logger!access_template = ${now}
vserver!%(num)s0!logger!access!type = file
vserver!%(num)s0!logger!access!filename = %(log)s
vserver!%(num)s0!logger!access!bufsize = 0
vserver!%(num)s0!rule!1!match = default
vserver!%(num)s0!rule!1!handler = file
"""

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def local_offset():
    if time.daylight and time.localtime().tm_isdst:
        secs = -time.altzone
    else:
        secs = -time.timezone
    sign = "-" if secs < 0 else "+"
    secs = abs(secs)
    return "%s%02d%02d" % (sign, secs // 3600, (secs % 3600) // 60)

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Logger %s: %s time" % (LOGGER, ("local", "UTC")[UTC])
        self.request        = "GET /file HTTP/1.0\r\n" + \
                              "Host: logtime%s.test\r\n" % (NUM)
        self.expected_error = 200

    def Prepare (self, www):
        d = self.Mkdir (www, "logtime%s" % (NUM))
        self.WriteFile (d, "file", 0o444, "logtime")
        self.log = os.path.join (www, "logtime%s.log" % (NUM))

        self.conf = CONF % ({'num': NUM, 'root': d, 'logger': LOGGER,
                             'utc': UTC, 'log': self.log})

    def CustomTest (self):
        # The entry is written once the request has been served
        line = ""
        for n in range(50):
            if os.path.exists (self.log):
                line = open (self.log).read()
                if line:
                    break
            time.sleep (0.1)

        m = re.search (r"(\d\d)/(\w\w\w)/(\d{4}):(\d\d):(\d\d):(\d\d) ([+-]\d{4})", line)
        if not m:
            return -1

        if UTC:
            expected = "+0000"
        else:
            expected = local_offset()
        if m.group(7) != expected:
            return -1

        tm = (int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(m.group(1)),
              int(m.group(4)), int(m.group(5)), int(m.group(6)), 0, 0, -1)
        if UTC:
            logged = calendar.timegm (tm)
        else:
            logged = time.mktime (tm)
        if abs (logged - time.time()) > 120:
            return -1

        return 0
