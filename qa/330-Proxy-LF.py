from base import *

FRONT  = "/proxy_lf_front"
BACK   = "/proxy_lf_back"
MAGIC  = "Bare LF line endings reach the backend"
source = get_next_source()

CONF = """
vserver!1!rule!3301!match = directory
vserver!1!rule!3301!match!directory = %(BACK)s
vserver!1!rule!3301!handler = cgi

vserver!1!rule!3300!match = directory
vserver!1!rule!3300!match!directory = %(FRONT)s
vserver!1!rule!3300!handler = proxy
vserver!1!rule!3300!handler!balancer = round_robin
vserver!1!rule!3300!handler!balancer!source!1 = %(source)d
vserver!1!rule!3300!handler!in_rewrite_request!1!regex = ^/(.*)$
vserver!1!rule!3300!handler!in_rewrite_request!1!substring = %(BACK)s/$1

source!%(source)d!type = host
source!%(source)d!host = 127.0.0.1:%(PORT)d
"""

CGI_CODE = """#!/bin/sh

echo "Content-Type: text/plain"
echo

echo "X-QA-Proxy ->${HTTP_X_QA_PROXY}<-"
"""

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Proxy: request with LF line endings"

        # The request and header lines end with a bare LF. The
        # test framework terminates the header with CRLF.
        self.request           = "GET %s/test HTTP/1.0\n" % (FRONT) + \
                                 "X-QA-Proxy: %s\n" % (MAGIC)
        self.expected_error    = 200
        self.expected_content  = "X-QA-Proxy ->%s<-" % (MAGIC)
        self.conf              = CONF % (globals())
        self.proxy_suitable    = False

    def Prepare (self, www):
        d = self.Mkdir (www, BACK[1:], 0o777)
        self.WriteFile (d, "test", 0o555, CGI_CODE)
