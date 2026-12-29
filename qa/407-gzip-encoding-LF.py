from base import *
from util import *

from io import BytesIO
from gzip import GzipFile


MAGIC  = "Random text follows: " + str_random (10 * 1024)

CONF = """
vserver!1!rule!4070!match = directory
vserver!1!rule!4070!match!directory = /gzip_lf
vserver!1!rule!4070!handler = file
vserver!1!rule!4070!encoder!gzip = 1
"""


class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "GZip encoding, LF line endings"

        # The request and header lines end with a bare LF. The
        # test framework terminates the header with CRLF.
        self.request           = "GET /gzip_lf/file.txt HTTP/1.0\n" +\
                                 "Accept-Encoding: gzip\n" +\
                                 "X-QA-Next: deflate, identity\n"
        self.conf              = CONF
        self.expected_error    = 200
        self.forbidden_content = "Random text follows"

    def Precondition (self):
        return HAVE_ZLIB

    def CustomTest (self):
        body_gz = self.reply[self.reply.find(b"\r\n\r\n")+4:]
        try:
            body = GzipFile(fileobj=BytesIO(body_gz), mode="r").read()
        except Exception:
            return -1

        if body != MAGIC.encode("utf-8"):
            return -1
        return 0

    def Prepare (self, www):
        self.Mkdir (www, "gzip_lf")
        self.WriteFile (www, "gzip_lf/file.txt", 0o444, MAGIC)
