from base import *

DOMAIN  = "test328"
REALM   = "Test328 realm"
MAGIC   = "Custom 401 page for test 328"

CONF = """
vserver!328!nick = %(DOMAIN)s
vserver!328!document_root = %(droot)s

vserver!328!rule!1!match = default
vserver!328!rule!1!handler = file

vserver!328!rule!2!match = directory
vserver!328!rule!2!match!directory = /protected
vserver!328!rule!2!match!final = 0
vserver!328!rule!2!auth = plain
vserver!328!rule!2!auth!methods = basic
vserver!328!rule!2!auth!realm = %(REALM)s
vserver!328!rule!2!auth!passwdfile = %(passwd)s

vserver!328!error_handler = error_redir
vserver!328!error_handler!401!show = 0
vserver!328!error_handler!401!url = /401.html
"""

class Test (TestBase):
    def __init__ (self):
        TestBase.__init__ (self, __file__)
        self.name = "Auth challenge with internal error redirection"

        self.request          = "GET /protected/ HTTP/1.0\r\n" + \
                                "Host: %s\r\n" % (DOMAIN)
        self.expected_error   = 401
        self.expected_content = ['WWW-Authenticate: Basic realm="%s"' % (REALM),
                                 MAGIC]

    def Prepare (self, www):
        droot = self.Mkdir (www, DOMAIN)
        d     = self.Mkdir (droot, "protected")
        self.WriteFile (droot, "401.html", 0o444, MAGIC)
        self.WriteFile (d, "passwd", 0o444, 'user:cherokee')

        vars = globals()
        vars['droot']  = droot
        vars['passwd'] = d + "/passwd"

        self.conf = CONF % (vars)
