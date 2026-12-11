import os
from base import *

DIR = "conditional_requests_322"
CONTENT = "Empty list elements in If-None-Match.\n"
MTIME = 0x6ace4e1a
ETAG = '6ace4e1a=%x' % len(CONTENT)

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "If-None-Match accepts empty list elements"
        self.request = "GET /%(DIR)s/file HTTP/1.1\r\n" % globals() + \
                       "Host: localhost\r\n" + \
                       "If-None-Match: , \"different\", , \"%(ETAG)s\",\r\n" % globals()
        self.expected_error = 304
        self.forbidden_content = CONTENT

    def Prepare (self, www):
        d = self.Mkdir (www, DIR)
        f = self.WriteFile (d, "file", 0o444, CONTENT)
        os.utime (f, (MTIME, MTIME))
