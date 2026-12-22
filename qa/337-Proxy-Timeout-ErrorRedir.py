from base import *

DOMAIN      = "test337"
FRONT       = "/proxy_timeout_front"
BACK        = "/proxy_timeout_back"
CONTENT_504 = "Custom page for a gateway timeout"
TIMEOUT     = 2
source      = get_next_source()

CONF = """
vserver!1!rule!3370!match = directory
vserver!1!rule!3370!match!directory = %(BACK)s
vserver!1!rule!3370!handler = cgi

vserver!337!nick = %(DOMAIN)s
vserver!337!document_root = %(droot)s

vserver!337!rule!1!match = default
vserver!337!rule!1!handler = file

vserver!337!rule!3!match = directory
vserver!337!rule!3!match!directory = %(BACK)s
vserver!337!rule!3!handler = cgi

vserver!337!rule!2!match = directory
vserver!337!rule!2!match!directory = %(FRONT)s
vserver!337!rule!2!timeout = %(TIMEOUT)d
vserver!337!rule!2!handler = proxy
vserver!337!rule!2!handler!balancer = round_robin
vserver!337!rule!2!handler!balancer!source!1 = %(source)d
vserver!337!rule!2!handler!in_rewrite_request!1!regex = ^/(.*)$
vserver!337!rule!2!handler!in_rewrite_request!1!substring = %(BACK)s/$1

vserver!337!error_handler = error_redir
vserver!337!error_handler!504!show = 0
vserver!337!error_handler!504!url = /504.txt

source!%(source)d!type = host
source!%(source)d!host = 127.0.0.1:%(PORT)d
"""

# The back-end replies only after the proxy has given up
CGI_CODE = """#!/bin/sh
sleep %d
echo "Content-Type: text/plain"
echo
echo "Too late"
""" % (TIMEOUT * 3)

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Proxy: gateway timeout uses the error handler"

        self.request           = "GET %s/test HTTP/1.0\r\n" % (FRONT) + \
                                 "Host: %s\r\n" % (DOMAIN)
        self.expected_error    = 504
        self.expected_content  = CONTENT_504
        self.proxy_suitable    = False

    def Prepare (self, www):
        droot = self.Mkdir (www, DOMAIN)
        self.WriteFile (droot, "504.txt", 0o644, CONTENT_504)

        d = self.Mkdir (www, BACK[1:], 0o777)
        self.WriteFile (d, "test", 0o555, CGI_CODE)

        d = self.Mkdir (droot, BACK[1:], 0o777)
        self.WriteFile (d, "test", 0o555, CGI_CODE)

        self.conf = CONF % (dict(globals(), droot=droot))
