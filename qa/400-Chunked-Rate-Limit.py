from base import *

DIR   = "chunked_rate_limit_1"
RATE  = 200
MAGIC = letters_random (RATE + RATE//2)

CONF = """
vserver!1!rule!4000!match = directory
vserver!1!rule!4000!match!directory = /%s
vserver!1!rule!4000!handler = cgi
vserver!1!rule!4000!handler!allow_chunked = 1
vserver!1!rule!4000!rate = %d
""" % (DIR, RATE)

CGI_CODE = """#!/bin/sh

echo "Content-Type: text/plain"
echo

# echo adds a new line at the end, -n from bash
%s -c "import sys; sys.stdout.write('%s')"
""" % (look_for_python(), MAGIC)

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Chunked encoding with traffic shaping"

        self.request           = "GET /%s/test HTTP/1.1\r\n" % (DIR) + \
                                 "Host: localhost\r\n"               + \
                                 "Connection: Keep-Alive\r\n\r\n"    + \
                                 "OPTIONS / HTTP/1.0\r\n"
                                 # Added another one to close the connection

        self.expected_error    = 200
        self.expected_content  = ["Transfer-Encoding: chunked"]
        self.conf              = CONF

    def CustomTest (self):
        # Decode the chunked body. Every chunk must be well formed,
        # and together they must carry the complete content.
        body = self.reply.decode ("latin-1").split ("\r\n\r\n", 1)[1]
        data = ""
        while True:
            line, sep, body = body.partition ("\r\n")
            if not sep:
                return -1
            try:
                size = int (line, 16)
            except ValueError:
                return -1
            if size == 0:
                break
            if body[size:size+2] != "\r\n":
                return -1
            data += body[:size]
            body  = body[size+2:]

        if data != MAGIC:
            return -1

    def Prepare (self, www):
        d = self.Mkdir (www, DIR, 0o777)
        self.WriteFile (d, "test", 0o555, CGI_CODE)
